"""Seed-wise, nested-shot PolicyContext sweep on frozen test queries."""

from __future__ import annotations

import gc
import json
import multiprocessing as mp
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.io import atomic_json, atomic_parquet, read_json
from pipeline.metrics import regression_metrics
from pipeline.notifications import notify
from pipeline.schema import ROW_ID

from .build_retrieval_cache import prepare_tfm_features
from .run_tfm_per_query import _method_name, _new_pair_model, run_one

ShotTask = tuple[str, int, int]


def run(
    config: ExperimentConfig,
    *,
    force: bool = False,
    seeds: list[int] | None = None,
    devices: list[str] | None = None,
) -> dict[str, Any]:
    """Run lower-shot tasks one seed at a time and publish each seed prefix."""

    cells = list(map(str, config.experiment["data"]["target_cells"]))
    configured_seeds = list(map(int, config.experiment["data"]["split_seeds"]))
    selected_seeds = configured_seeds if seeds is None else list(dict.fromkeys(seeds))
    if not selected_seeds or any(seed not in configured_seeds for seed in selected_seeds):
        raise ValueError(
            f"selected seeds must be a non-empty subset of {configured_seeds}: "
            f"{selected_seeds}"
        )
    selected_devices = _selected_devices(config, devices)
    levels = {cell: _shot_levels(config, cell) for cell in cells}
    reuse_maximum = bool(_sweep_spec(config).get("reuse_max_shot_predictions", True))

    data = ExperimentData.load(config, include_sequences=False)
    transformer, source_x = prepare_tfm_features(config, data, force=False)
    _validate_reused_maximums(
        config,
        data,
        cells=cells,
        seeds=selected_seeds,
        reuse_maximum=reuse_maximum,
    )
    query_rows = {
        (cell, seed): len(data.target_unlabeled(cell, seed))
        for cell in cells
        for seed in selected_seeds
    }
    del source_x, transformer, data
    gc.collect()

    runtime_path = config.run_root / "runtime" / "tfm_shot_sweep.json"
    previous = read_json(runtime_path) if runtime_path.is_file() else {}
    runtime = {
        "format": "xudongran.policy_context_shot_sweep_runtime.v1",
        "started_at_unix": float(previous.get("started_at_unix", time.time())),
        "last_launch_at_unix": time.time(),
        "launch_count": int(previous.get("launch_count", 0)) + 1,
        "seeds": selected_seeds,
        "devices": selected_devices,
        "levels_by_cell": levels,
        "reuse_max_shot_predictions": reuse_maximum,
    }
    atomic_json(runtime_path, runtime)
    notify(
        config.run_root,
        "experiment_started",
        "PolicyContext shot梯度实验启动",
        f"seeds={selected_seeds}; devices={selected_devices}; "
        f"levels={levels}; resumed={runtime['launch_count'] > 1}",
    )

    completed_seeds: list[int] = []
    latest_summary: dict[str, Any] | None = None
    for seed in selected_seeds:
        tasks = [
            (cell, int(seed), int(shot_count))
            for cell in cells
            for shot_count in levels[cell]
            if not (reuse_maximum and shot_count == _maximum_shots(config, cell))
        ]
        assignments = _balanced_shot_assignments(
            tasks,
            query_rows=query_rows,
            device_count=len(selected_devices),
        )
        context = mp.get_context("spawn")
        workers = [
            context.Process(
                target=_run_device_lane,
                name=f"tabpfn-shot-sweep-{device.replace(':', '-')}",
                args=(str(config.config_dir), device, assignment, force),
            )
            for device, assignment in zip(selected_devices, assignments, strict=True)
        ]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()
        failed = [
            f"{worker.name}={worker.exitcode}"
            for worker in workers
            if worker.exitcode != 0
        ]
        if failed:
            raise RuntimeError("shot-sweep GPU lane failed: " + ", ".join(failed))

        completed_seeds.append(int(seed))
        latest_summary = _write_sweep_summary(
            config,
            seeds=completed_seeds,
            cells=cells,
            levels=levels,
            reuse_maximum=reuse_maximum,
        )
        macro = latest_summary["macro_excluding_hepg2"]
        notify(
            config.run_root,
            "model_test_completed",
            f"PolicyContext shot梯度完成到种子{seed}",
            f"seeds={completed_seeds}; tasks={latest_summary['available_runs']}/"
            f"{latest_summary['expected_runs']}; macro={macro}; "
            f"report={latest_summary['path']}",
            metadata=latest_summary,
        )

    if latest_summary is None:
        raise AssertionError("shot sweep completed without a summary")
    return latest_summary


def _run_device_lane(
    config_dir: str,
    device: str,
    tasks: list[ShotTask],
    force: bool,
) -> None:
    if not tasks:
        return
    config = ExperimentConfig.load(config_dir)
    data = ExperimentData.load(config, include_sequences=False)
    transformer, source_x = prepare_tfm_features(config, data, force=False)
    tfm = config.experiment["tfm"]
    per_query = dict(tfm.get("per_query", {}))
    context_budget = int(per_query.get("context_budget", tfm["context_budget"]))
    model = _new_pair_model(
        config,
        device=str(device),
        random_state=int(tasks[0][1]),
        context_budget=context_budget,
    )
    try:
        for cell, seed, shot_count in tasks:
            run_one(
                config,
                data,
                transformer,
                source_x,
                cell=str(cell),
                seed=int(seed),
                force=bool(force),
                device=str(device),
                shared_model=model,
                shot_count=int(shot_count),
            )
    finally:
        model.release()


def _selected_devices(
    config: ExperimentConfig,
    devices: list[str] | None,
) -> list[str]:
    per_query = dict(config.experiment["tfm"].get("per_query", {}))
    selected = list(
        dict.fromkeys(
            map(str, devices)
            if devices is not None
            else map(
                str,
                per_query.get(
                    "worker_devices",
                    [config.experiment["tfm"]["device"]],
                ),
            )
        )
    )
    allowed = set(map(int, config.experiment["runtime"]["allowed_gpus"]))
    if not selected or any(
        not value.startswith("cuda:")
        or int(value.split(":", 1)[1]) not in allowed
        for value in selected
    ):
        raise ValueError(f"invalid shot-sweep worker devices: {selected}")
    return selected


def _sweep_spec(config: ExperimentConfig) -> dict[str, Any]:
    per_query = dict(config.experiment["tfm"].get("per_query", {}))
    spec = dict(per_query.get("shot_sweep", {}))
    if not bool(spec.get("enabled", False)):
        raise ValueError("tfm.per_query.shot_sweep must be enabled")
    return spec


def _maximum_shots(config: ExperimentConfig, cell: str) -> int:
    data = config.experiment["data"]
    return int(data.get("shots_by_cell", {}).get(cell, data["default_shots"]))


def _shot_levels(config: ExperimentConfig, cell: str) -> list[int]:
    spec = _sweep_spec(config)
    raw = spec.get("levels_by_cell", {}).get(cell, spec.get("default_levels", []))
    levels = list(map(int, raw))
    maximum = _maximum_shots(config, cell)
    if (
        not levels
        or levels != sorted(set(levels))
        or levels[0] < 1
        or levels[-1] != maximum
    ):
        raise ValueError(
            f"shot levels for {cell} must be unique, increasing, positive, "
            f"and end at {maximum}: {levels}"
        )
    return levels


def _balanced_shot_assignments(
    tasks: list[ShotTask],
    *,
    query_rows: dict[tuple[str, int], int],
    device_count: int,
) -> list[list[ShotTask]]:
    """Balance query counts while making one cell's curve available early."""

    if device_count < 1:
        raise ValueError("device_count must be positive")
    assignments: list[list[ShotTask]] = [[] for _ in range(device_count)]
    loads = [0] * device_count
    for task in sorted(
        tasks,
        key=lambda value: (
            -int(query_rows[(value[0], value[1])]),
            value[0],
            value[1],
            value[2],
        ),
    ):
        lane = min(range(device_count), key=lambda index: (loads[index], index))
        assignments[lane].append(task)
        loads[lane] += int(query_rows[(task[0], task[1])])
    return assignments


def _prediction_path(
    config: ExperimentConfig,
    *,
    cell: str,
    seed: int,
    shot_count: int,
    reuse_maximum: bool,
) -> Path:
    per_query = dict(config.experiment["tfm"].get("per_query", {}))
    context_budget = int(
        per_query.get("context_budget", config.experiment["tfm"]["context_budget"])
    )
    use_base = reuse_maximum and shot_count == _maximum_shots(config, cell)
    method = _method_name(
        context_budget,
        shot_count=None if use_base else int(shot_count),
    )
    return (
        config.run_root
        / "predictions"
        / method
        / cell
        / f"seed_{seed}"
        / "predictions.parquet"
    )


def _validate_reused_maximums(
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    cells: list[str],
    seeds: list[int],
    reuse_maximum: bool,
) -> None:
    if not reuse_maximum:
        return
    for cell in cells:
        maximum = _maximum_shots(config, cell)
        for seed in seeds:
            prediction_path = _prediction_path(
                config,
                cell=cell,
                seed=seed,
                shot_count=maximum,
                reuse_maximum=True,
            )
            result_path = prediction_path.with_name("result.json")
            if not prediction_path.is_file() or not result_path.is_file():
                raise FileNotFoundError(
                    f"cannot reuse missing maximum-shot result: {prediction_path}"
                )
            result = read_json(result_path)
            if int(result.get("shot_context_rows_per_query", -1)) != maximum:
                raise RuntimeError(f"maximum-shot metadata mismatch: {result_path}")
            truth_ids = data.target(cell, seed, "test")[ROW_ID].astype(str).tolist()
            prediction_ids = (
                pd.read_parquet(prediction_path, columns=[ROW_ID])[ROW_ID]
                .astype(str)
                .tolist()
            )
            if prediction_ids != truth_ids:
                raise RuntimeError(
                    f"maximum-shot predictions differ from frozen test order: "
                    f"{prediction_path}"
                )


def _write_sweep_summary(
    config: ExperimentConfig,
    *,
    seeds: list[int],
    cells: list[str],
    levels: dict[str, list[int]],
    reuse_maximum: bool,
) -> dict[str, Any]:
    data = ExperimentData.load(config, include_sequences=False)
    rows: list[dict[str, Any]] = []
    for cell in cells:
        maximum = _maximum_shots(config, cell)
        for seed in seeds:
            truth = data.target(cell, seed, "test")
            expected_ids = truth[ROW_ID].astype(str)
            truth_values = data.labels(truth)
            for shot_count in levels[cell]:
                path = _prediction_path(
                    config,
                    cell=cell,
                    seed=seed,
                    shot_count=shot_count,
                    reuse_maximum=reuse_maximum,
                )
                if not path.is_file():
                    raise FileNotFoundError(f"shot-sweep prediction is missing: {path}")
                prediction = pd.read_parquet(path).set_index(ROW_ID)
                if set(prediction.index.astype(str)) != set(expected_ids):
                    raise RuntimeError(
                        f"prediction IDs differ from frozen test split: {path}"
                    )
                values = prediction.loc[expected_ids, "prediction"].to_numpy(
                    dtype=np.float64
                )
                rows.append(
                    {
                        "cell": cell,
                        "seed": int(seed),
                        "shot_count": int(shot_count),
                        "maximum_shots": int(maximum),
                        "reused_maximum": bool(shot_count == maximum and reuse_maximum),
                        **regression_metrics(truth_values, values),
                    }
                )

    per_run = pd.DataFrame(rows).sort_values(["cell", "seed", "shot_count"])
    metrics = ["spearman", "pearson", "mae", "rmse"]
    grouped = per_run.groupby(["cell", "shot_count"], sort=True)
    per_cell = grouped[metrics].mean()
    per_cell["seed_count"] = grouped.size()
    spread = grouped[metrics].std()
    for metric in metrics:
        per_cell[f"{metric}_std"] = spread[metric]
        per_cell[f"{metric}_ci95"] = (
            1.96 * spread[metric] / np.sqrt(per_cell["seed_count"])
        )
    per_cell = per_cell.reset_index().sort_values(["cell", "shot_count"])

    ordinary = per_run.loc[~per_run["cell"].eq("HepG2")]
    per_seed_macro = (
        ordinary.groupby(["seed", "shot_count"], as_index=False)[metrics].mean()
    )
    macro_grouped = per_seed_macro.groupby("shot_count", sort=True)
    macro = macro_grouped[metrics].mean()
    macro["seed_count"] = macro_grouped.size()
    macro_spread = macro_grouped[metrics].std()
    for metric in metrics:
        macro[f"{metric}_std"] = macro_spread[metric]
        macro[f"{metric}_ci95"] = (
            1.96 * macro_spread[metric] / np.sqrt(macro["seed_count"])
        )
    macro = macro.reset_index().sort_values("shot_count")

    last_seed = int(seeds[-1])
    root = config.run_root / "results" / "shot_sweep" / f"through_seed_{last_seed}"
    per_run_path = root / "metrics_by_cell_seed_shot.parquet"
    per_cell_path = root / "metrics_by_cell_shot.parquet"
    macro_path = root / "macro_curve.parquet"
    summary_path = root / "summary.json"
    atomic_parquet(per_run, per_run_path)
    atomic_parquet(per_cell, per_cell_path)
    atomic_parquet(macro, macro_path)
    summary = {
        "format": "xudongran.policy_context_shot_sweep.v1",
        "seeds": list(map(int, seeds)),
        "levels_by_cell": levels,
        "reuse_max_shot_predictions": bool(reuse_maximum),
        "available_runs": len(per_run),
        "expected_runs": sum(len(levels[cell]) for cell in cells) * len(seeds),
        "query_rows": int(per_run["n"].sum()),
        "macro_excluding_hepg2": _records(macro),
        "per_cell": _records(per_cell),
        "per_run_path": str(per_run_path),
        "per_cell_path": str(per_cell_path),
        "macro_path": str(macro_path),
        "path": str(summary_path),
    }
    atomic_json(summary_path, summary)
    return summary


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Create strict-JSON records, representing unavailable spread as null."""

    return json.loads(frame.to_json(orient="records"))
