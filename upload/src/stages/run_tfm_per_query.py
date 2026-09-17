"""Resumable per-query PolicyContext retrieval and batched TabPFN inference."""

from __future__ import annotations

import gc
import multiprocessing as mp
import time
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, atomic_parquet, read_json, stable_hash
from pipeline.metrics import regression_metrics
from pipeline.notifications import notify
from pipeline.schema import ROW_ID
from pipeline.state import UnitLock, UnitState
from retrieval.neighbor_cache import ExactGpuKnnIndex, atomic_npz
from retrieval.policy_context import PolicyConfig
from retrieval.policy_context_per_query import (
    ALGORITHM_VERSION,
    PolicyContextPerQueryIndex,
)
from tfm.tabpfn3_batch import (
    PAIR_BATCH_ALGORITHM_VERSION,
    PairBatchPrediction,
    TabPFN3ContextBatchRegressor,
)

from .build_retrieval_cache import prepare_tfm_features
from .run_tfm import _valid_chunk


def run_one(
    config: ExperimentConfig,
    data: ExperimentData,
    transformer: SourceFeatureTransformer,
    source_x: np.ndarray,
    *,
    cell: str,
    seed: int,
    force: bool = False,
    device: str | None = None,
    pair_batch_size: int | None = None,
    shared_model: TabPFN3ContextBatchRegressor | None = None,
    shot_count: int | None = None,
) -> dict[str, Any]:
    tfm = config.experiment["tfm"]
    per_query = dict(tfm.get("per_query", {}))
    context_budget = int(per_query.get("context_budget", tfm["context_budget"]))
    method_name = _method_name(context_budget, shot_count=shot_count)
    selected_device = str(device or tfm["device"])
    selected_batch_size = int(
        pair_batch_size or _selected_pair_batch_size(config, per_query)
    )
    checkpoint_rows = max(
        selected_batch_size,
        int(per_query.get("checkpoint_rows", 32)),
    )
    if selected_batch_size < 1:
        raise ValueError("context/query pair batch size must be positive")

    source = data.source()
    source_y = data.labels(source)
    source_ids = source[ROW_ID].astype(str).to_numpy()
    shots = _nested_shots(
        data.target(cell, seed, "adaptation"),
        shot_count=shot_count,
    )
    query = data.target_unlabeled(cell, seed)
    shot_x = transformer.transform(shots)
    shot_y = data.labels(shots)
    shot_ids = shots[ROW_ID].astype(str).to_numpy()
    query_x = transformer.transform(query)
    policy_values = _policy_values(config)
    policy_config = PolicyConfig(
        context_budget=context_budget,
        floor_fraction=float(policy_values["floor_fraction"]),
        query_fraction=float(policy_values["query_fraction"]),
        label_weight=float(policy_values["label_weight"]),
        query_representatives=int(policy_values["query_representatives"]),
        neighbor_oversample=float(policy_values["neighbor_oversample"]),
        source_label_bins=int(policy_values["source_label_bins"]),
        random_state=int(seed),
        device=selected_device,
    )
    context_root = config.run_root / "contexts" / method_name / cell / f"seed_{seed}"
    index = PolicyContextPerQueryIndex.build(
        np.asarray(source_x),
        source_y,
        shot_x,
        shot_y,
        policy_config,
        cache_path=context_root / "static_index.npz",
        force_cache=force,
    )
    output_root = (
        config.run_root
        / "predictions"
        / method_name
        / cell
        / f"seed_{seed}"
    )
    final_path = output_root / "predictions.parquet"
    result_path = output_root / "result.json"
    context_manifest_path = context_root / "manifest.json"
    query_ids = query[ROW_ID].astype(str).tolist()
    source_identity = stable_hash(source_ids.tolist())
    context_run_signature = stable_hash(
        {
            "algorithm": ALGORITHM_VERSION,
            "context_index": index.signature,
            "source_identity": source_identity,
            "shot_ids": shot_ids.tolist(),
            "query_ids": query_ids,
            "checkpoint_rows": checkpoint_rows,
            "context_order": "lexicographic_row_id_stable",
        }
    )
    signature = stable_hash(
        {
            "context_run_signature": context_run_signature,
            "model_path": str(tfm["model_path"]),
            "n_estimators": int(tfm["n_estimators_final"]),
            "model_seed": int(seed),
            "model_seed_scope": "fixed_across_queries",
            "pair_batch_algorithm": PAIR_BATCH_ALGORITHM_VERSION,
            "pair_batch_size": selected_batch_size,
            "checkpoint_rows": checkpoint_rows,
            "device": selected_device,
        }
    )
    state = UnitState(config.run_root, f"tabpfn3/{method_name}/{cell}/{seed}")
    if (
        not force
        and state.is_complete(signature, [final_path, result_path, context_manifest_path])
        and _context_manifest_is_complete(
            context_manifest_path,
            expected_signature=context_run_signature,
        )
    ):
        return read_json(result_path)

    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            chunk_specs = _chunk_specs(
                query_ids,
                checkpoint_rows,
                context_run_signature=context_run_signature,
                prediction_run_signature=signature,
                context_root=context_root,
                prediction_root=output_root / "chunks",
            )
            for spec in chunk_specs:
                spec["context_needed"] = bool(
                    force
                    or not _valid_context_chunk(
                        spec["context_path"],
                        spec["context_signature"],
                        spec["row_ids"],
                        source_rows=index.retrieve_budget,
                        candidate_source_rows=len(source),
                    )
                )
                spec["prediction_needed"] = bool(
                    force
                    or not _valid_chunk(
                        spec["prediction_path"],
                        spec["prediction_signature"],
                        spec["row_ids"],
                    )
                )
            unfinished_predictions = any(
                bool(spec["prediction_needed"]) for spec in chunk_specs
            )
            unfinished_contexts = any(bool(spec["context_needed"]) for spec in chunk_specs)
            model: TabPFN3ContextBatchRegressor | None = shared_model
            owns_model = False
            neighbor_index: ExactGpuKnnIndex | None = None
            executor: ThreadPoolExecutor | None = None
            current_batch_limit = selected_batch_size
            preprocessing_seconds = 0.0
            forward_seconds = 0.0
            context_prepare_seconds = 0.0
            context_selection_or_load_seconds = 0.0
            context_assembly_seconds = 0.0
            context_cache_hits = 0
            model_forward_count = 0
            actual_batch_sizes: list[int] = []
            prefetch_enabled = bool(
                per_query.get("prefetch_context_chunks", True)
            ) and len(chunk_specs) > 1
            try:
                if unfinished_predictions and model is None:
                    model = _new_pair_model(
                        config,
                        device=selected_device,
                        random_state=int(seed),
                        context_budget=context_budget,
                    )
                    owns_model = True
                if unfinished_contexts:
                    neighbor_index = ExactGpuKnnIndex(
                        np.asarray(source_x),
                        device=selected_device,
                    )
                prepare_arguments = {
                    "index": index,
                    "query_x": query_x,
                    "source_x": np.asarray(source_x),
                    "source_y": source_y,
                    "source_ids": source_ids,
                    "shot_x": shot_x,
                    "shot_y": shot_y,
                    "shot_ids": shot_ids,
                    "knn_query_batch_size": int(
                        per_query.get("retrieval_query_batch_size", checkpoint_rows)
                    ),
                    "neighbor_index": neighbor_index,
                    "force": force,
                }
                if prefetch_enabled:
                    executor = ThreadPoolExecutor(
                        max_workers=1,
                        thread_name_prefix="policy-context-prefetch",
                    )
                pending: Future[dict[str, Any]] | None = None
                if executor is not None:
                    pending = executor.submit(
                        _prepare_chunk,
                        chunk_specs[0],
                        **prepare_arguments,
                    )
                for chunk_index, spec in enumerate(chunk_specs):
                    if pending is None:
                        prepared = _prepare_chunk(spec, **prepare_arguments)
                    else:
                        prepared = pending.result()
                    next_index = chunk_index + 1
                    pending = (
                        executor.submit(
                            _prepare_chunk,
                            chunk_specs[next_index],
                            **prepare_arguments,
                        )
                        if executor is not None and next_index < len(chunk_specs)
                        else None
                    )
                    context_prepare_seconds += float(prepared["elapsed_seconds"])
                    context_selection_or_load_seconds += float(
                        prepared["selection_or_load_seconds"]
                    )
                    context_assembly_seconds += float(prepared["assembly_seconds"])
                    context_cache_hits += int(prepared["cache_hit"])
                    if not bool(spec["prediction_needed"]):
                        continue
                    if model is None:
                        raise AssertionError("missing TabPFN model for an unfinished chunk")
                    contexts = prepared["contexts"]
                    labels = prepared["labels"]
                    if contexts is None or labels is None:
                        raise AssertionError("unfinished prediction has no prepared context")
                    prediction, diagnostics, current_batch_limit = (
                        _predict_with_oom_backoff(
                            model,
                            contexts,
                            labels,
                            query_x[spec["start"] : spec["stop"]],
                            model_seed=int(seed),
                            batch_limit=current_batch_limit,
                        )
                    )
                    preprocessing_seconds += diagnostics["preprocessing_seconds"]
                    forward_seconds += diagnostics["forward_seconds"]
                    model_forward_count += diagnostics["model_forward_count"]
                    actual_batch_sizes.extend(diagnostics["actual_batch_sizes"])
                    atomic_parquet(
                        pd.DataFrame(
                            {
                                ROW_ID: spec["row_ids"],
                                "prediction": prediction,
                            }
                        ),
                        spec["prediction_path"],
                    )
                    atomic_json(
                        spec["prediction_path"].with_suffix(".json"),
                        {
                            "signature": spec["prediction_signature"],
                            "context_signature": spec["context_signature"],
                            "start": spec["start"],
                            "stop": spec["stop"],
                            "row_ids": spec["row_ids"],
                            "model_seed": int(seed),
                            "model_seed_scope": "fixed_across_queries",
                            **diagnostics,
                        },
                    )
                    state.heartbeat(
                        chunk=next_index,
                        total_chunks=len(chunk_specs),
                        predicted_rows=spec["stop"],
                        current_pair_batch_limit=current_batch_limit,
                    )
            finally:
                if executor is not None:
                    executor.shutdown(wait=True, cancel_futures=True)
                if neighbor_index is not None:
                    neighbor_index.close()
                if owns_model and model is not None:
                    model.release()

            predictions = pd.concat(
                [pd.read_parquet(spec["prediction_path"]) for spec in chunk_specs],
                ignore_index=True,
            )
            if predictions[ROW_ID].astype(str).tolist() != query_ids:
                raise RuntimeError(
                    "per-query TabPFN chunks are missing, duplicated, or reordered"
                )
            atomic_parquet(predictions, final_path)
            context_manifest = {
                "format": "xudongran.policy_context_per_query.v1",
                "signature": context_run_signature,
                "algorithm": ALGORITHM_VERSION,
                "cell": cell,
                "seed": int(seed),
                "source_index_reference": "ordered HEK293T source split",
                "source_identity": source_identity,
                "shot_ids": shot_ids.tolist(),
                "query_rows": len(query),
                "context_rows_per_query": context_budget,
                "source_rows_per_query": index.retrieve_budget,
                "candidate_source_rows": len(source),
                "context_order": "lexicographic_row_id_stable",
                "static_audit": index.static_audit,
                "policy_parameters": policy_values,
                "policy_parameter_source": (
                    "validation_search"
                    if bool(per_query.get("use_policy_search", False))
                    else "frozen_config"
                ),
                "chunks": [
                    {
                        "path": str(spec["context_path"]),
                        "signature": spec["context_signature"],
                        "start": spec["start"],
                        "stop": spec["stop"],
                        "row_ids": spec["row_ids"],
                    }
                    for spec in chunk_specs
                ],
            }
            atomic_json(context_manifest_path, context_manifest)
            result = {
                "model": "tabpfn3",
                "method": method_name.removeprefix("tabpfn3_"),
                "cell": cell,
                "seed": int(seed),
                "rows": len(predictions),
                "context_rows_per_query": context_budget,
                "source_context_rows_per_query": index.retrieve_budget,
                "shot_context_rows_per_query": len(shots),
                "candidate_source_rows": len(source),
                "context_shared_across_queries": False,
                "pipeline_prefetch_enabled": prefetch_enabled,
                "resident_source_knn_enabled": unfinished_contexts,
                "pair_batch_size_requested": selected_batch_size,
                "pair_batch_size_final_limit": current_batch_limit,
                "checkpoint_rows": checkpoint_rows,
                "actual_batch_sizes": actual_batch_sizes,
                "n_estimators": int(tfm["n_estimators_final"]),
                "model_seed": int(seed),
                "model_seed_scope": "fixed_across_queries",
                "pair_batch_algorithm": PAIR_BATCH_ALGORITHM_VERSION,
                "test_labels_used": False,
                "shot_labels_used": True,
                "policy_parameters": policy_values,
                "policy_parameter_source": (
                    "validation_search"
                    if bool(per_query.get("use_policy_search", False))
                    else "frozen_config"
                ),
                "preprocessing_seconds": preprocessing_seconds,
                "model_forward_seconds": forward_seconds,
                "context_prepare_seconds_sum": context_prepare_seconds,
                "context_selection_or_load_seconds_sum": (
                    context_selection_or_load_seconds
                ),
                "context_assembly_seconds_sum": context_assembly_seconds,
                "context_cache_hits": context_cache_hits,
                "physical_model_forward_count": model_forward_count,
                "logical_context_query_pairs": len(predictions),
                "prediction_path": str(final_path),
                "context_manifest_path": str(context_manifest_path),
                "elapsed_seconds": time.perf_counter() - started,
            }
            atomic_json(result_path, result)
            state.complete(
                outputs={
                    "predictions": str(final_path),
                    "result": str(result_path),
                    "context_manifest": str(context_manifest_path),
                },
                metrics={
                    "rows": len(predictions),
                    "pair_batch_limit": current_batch_limit,
                    "physical_forwards": model_forward_count,
                },
            )
            return result
        except BaseException as error:
            state.fail(error)
            notify(
                config.run_root,
                "task_failed",
                "逐查询PolicyContext任务失败",
                f"method={method_name} cell={cell} seed={seed} "
                f"{type(error).__name__}: {error}; state={state.path}",
            )
            raise


def run(
    config: ExperimentConfig,
    *,
    force: bool = False,
    seeds: list[int] | None = None,
    devices: list[str] | None = None,
) -> dict[str, Any]:
    data = ExperimentData.load(config, include_sequences=False)
    transformer, source_x = prepare_tfm_features(config, data, force=False)
    cells = list(map(str, config.experiment["data"]["target_cells"]))
    configured_seeds = list(map(int, config.experiment["data"]["split_seeds"]))
    selected_seeds = configured_seeds if seeds is None else list(dict.fromkeys(seeds))
    if not selected_seeds or any(seed not in configured_seeds for seed in selected_seeds):
        raise ValueError(
            f"selected seeds must be a non-empty subset of {configured_seeds}: "
            f"{selected_seeds}"
        )
    tasks = [(cell, seed) for cell in cells for seed in selected_seeds]
    per_query = dict(config.experiment["tfm"].get("per_query", {}))
    selected_devices = list(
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
    if not selected_devices or any(
        not value.startswith("cuda:")
        or int(value.split(":", 1)[1]) not in allowed
        for value in selected_devices
    ):
        raise ValueError(f"invalid per-query worker devices: {selected_devices}")
    if len(selected_devices) == 1:
        context_budget = int(
            per_query.get(
                "context_budget",
                config.experiment["tfm"]["context_budget"],
            )
        )
        model = _new_pair_model(
            config,
            device=selected_devices[0],
            random_state=int(selected_seeds[0]),
            context_budget=context_budget,
        )
        try:
            for cell, seed in tasks:
                run_one(
                    config,
                    data,
                    transformer,
                    source_x,
                    cell=cell,
                    seed=seed,
                    force=force,
                    device=selected_devices[0],
                    shared_model=model,
                )
        finally:
            model.release()
    else:
        # Feature creation is complete before spawning, so workers only read the
        # shared mmap and write disjoint cell/seed checkpoints.
        query_rows = {
            (cell, seed): len(data.target_unlabeled(cell, seed))
            for cell, seed in tasks
        }
        del source_x, transformer, data
        gc.collect()
        assignments = _balanced_device_assignments(
            tasks,
            query_rows=query_rows,
            device_count=len(selected_devices),
        )
        context = mp.get_context("spawn")
        workers = [
            context.Process(
                target=_run_device_lane,
                name=f"tabpfn-per-query-{device.replace(':', '-')}",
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
            raise RuntimeError("per-query GPU lane failed: " + ", ".join(failed))
    summary = _write_scope_summary(config, tasks)
    macro = summary["macro_excluding_hepg2"]
    cell_scores = " | ".join(
        f"{row['cell']}={row['spearman']:.4f}"
        for row in summary["per_cell"]
    )
    notify(
        config.run_root,
        "model_test_completed",
        f"PolicyContext种子{','.join(map(str, selected_seeds))}完成",
        f"tasks={len(tasks)}/{len(tasks)}; devices={','.join(selected_devices)}; "
        f"macro Spearman={macro['spearman']:.4f}, Pearson={macro['pearson']:.4f}, "
        f"MAE={macro['mae']:.4f}, RMSE={macro['rmse']:.4f}; {cell_scores}; "
        f"report={summary['path']}",
        metadata=summary,
    )
    return summary


def _run_device_lane(
    config_dir: str,
    device: str,
    tasks: list[tuple[str, int]],
    force: bool,
) -> None:
    config = ExperimentConfig.load(config_dir)
    data = ExperimentData.load(config, include_sequences=False)
    transformer, source_x = prepare_tfm_features(config, data, force=False)
    tfm = config.experiment["tfm"]
    per_query = dict(tfm.get("per_query", {}))
    context_budget = int(per_query.get("context_budget", tfm["context_budget"]))
    model = _new_pair_model(
        config,
        device=str(device),
        random_state=int(tasks[0][1]) if tasks else 0,
        context_budget=context_budget,
    )
    try:
        for cell, seed in tasks:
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
            )
    finally:
        model.release()


def _new_pair_model(
    config: ExperimentConfig,
    *,
    device: str,
    random_state: int,
    context_budget: int,
) -> TabPFN3ContextBatchRegressor:
    tfm = config.experiment["tfm"]
    return TabPFN3ContextBatchRegressor(
        model_path=config.path(tfm["model_path"]),
        device=str(device),
        n_estimators=int(tfm["n_estimators_final"]),
        random_state=int(random_state),
        context_budget=int(context_budget),
        auto_scale_n_estimators=bool(tfm["auto_scale_n_estimators"]),
        fit_mode=str(tfm["fit_mode"]),
        memory_saving_mode=tfm["memory_saving_mode"],
        inference_precision=tfm["inference_precision"],
    )


def _balanced_device_assignments(
    tasks: list[tuple[str, int]],
    *,
    query_rows: dict[tuple[str, int], int],
    device_count: int,
) -> list[list[tuple[str, int]]]:
    """Deterministically balance predicted query work across GPU lanes."""

    if device_count < 1:
        raise ValueError("device_count must be positive")
    assignments: list[list[tuple[str, int]]] = [[] for _ in range(device_count)]
    loads = [0] * device_count
    for task in sorted(
        tasks,
        key=lambda value: (-int(query_rows[value]), value[0], value[1]),
    ):
        lane = min(range(device_count), key=lambda index: (loads[index], index))
        assignments[lane].append(task)
        loads[lane] += int(query_rows[task])
    return assignments


def _write_scope_summary(
    config: ExperimentConfig,
    tasks: list[tuple[str, int]],
) -> dict[str, Any]:
    """Evaluate one completed seed scope and persist its standalone report."""

    data = ExperimentData.load(config, include_sequences=False)
    per_query = dict(config.experiment["tfm"].get("per_query", {}))
    context_budget = int(
        per_query.get("context_budget", config.experiment["tfm"]["context_budget"])
    )
    method_name = _method_name(context_budget)
    rows: list[dict[str, Any]] = []
    for cell, seed in tasks:
        path = (
            config.run_root
            / "predictions"
            / method_name
            / cell
            / f"seed_{seed}"
            / "predictions.parquet"
        )
        if not path.is_file():
            raise FileNotFoundError(f"completed scope is missing predictions: {path}")
        truth = data.target(cell, seed, "test")
        prediction = pd.read_parquet(path).set_index(ROW_ID)
        expected_ids = truth[ROW_ID].astype(str)
        if set(prediction.index.astype(str)) != set(expected_ids):
            raise RuntimeError(f"prediction IDs differ from frozen test split: {path}")
        values = prediction.loc[expected_ids, "prediction"].to_numpy(dtype=np.float64)
        rows.append(
            {
                "cell": str(cell),
                "seed": int(seed),
                **regression_metrics(data.labels(truth), values),
            }
        )
    frame = pd.DataFrame(rows)
    metric_names = ["spearman", "pearson", "mae", "rmse"]
    per_cell_frame = (
        frame.groupby("cell", as_index=False)[metric_names]
        .mean()
        .sort_values("cell")
    )
    primary = per_cell_frame.loc[~per_cell_frame["cell"].eq("HepG2")]
    macro = {
        key: float(primary[key].mean())
        for key in metric_names
    }
    selected_seeds = sorted({int(seed) for _cell, seed in tasks})
    seed_label = "_".join(map(str, selected_seeds))
    root = config.run_root / "results" / "per_query_scopes"
    output_path = root / f"{method_name}__seeds_{seed_label}.json"
    per_run_path = root / f"{method_name}__seeds_{seed_label}.parquet"
    atomic_parquet(frame.sort_values(["cell", "seed"]), per_run_path)
    summary = {
        "format": "xudongran.policy_context_per_query_scope.v1",
        "method": method_name,
        "seeds": selected_seeds,
        "tasks": len(tasks),
        "query_rows": int(frame["n"].sum()),
        "macro_excluding_hepg2": macro,
        "per_cell": per_cell_frame.to_dict(orient="records"),
        "per_run_path": str(per_run_path),
        "path": str(output_path),
    }
    atomic_json(output_path, summary)
    return summary


def _policy_values(config: ExperimentConfig) -> dict[str, Any]:
    values = dict(config.experiment["tfm"]["policy"])
    per_query = dict(config.experiment["tfm"].get("per_query", {}))
    values.update(dict(per_query.get("policy", {})))
    best_path = config.run_root / "policy_search" / "best.json"
    if bool(per_query.get("use_policy_search", False)) and best_path.is_file():
        values.update(read_json(best_path)["best"]["parameters"])
    return values


def _selected_pair_batch_size(
    config: ExperimentConfig,
    per_query: dict[str, Any],
) -> int:
    context_budget = int(
        per_query.get("context_budget", config.experiment["tfm"]["context_budget"])
    )
    profile_path = (
        config.run_root
        / "profiles"
        / "tabpfn3"
        / f"pair_batch_profile_ctx{context_budget}.json"
    )
    if profile_path.is_file():
        return int(read_json(profile_path)["selected"]["context_query_pairs"])
    return int(per_query.get("pair_batch_size", 1))


def _method_name(context_budget: int, *, shot_count: int | None = None) -> str:
    base = f"tabpfn3_policy_per_query_ctx{int(context_budget)}"
    return base if shot_count is None else f"{base}_shot{int(shot_count)}"


def _nested_shots(
    adaptation: pd.DataFrame,
    *,
    shot_count: int | None,
) -> pd.DataFrame:
    """Use a prefix of the frozen maximum-shot split without changing queries."""

    if shot_count is None:
        return adaptation
    selected = int(shot_count)
    if selected < 1 or selected > len(adaptation):
        raise ValueError(
            f"shot count must lie in [1, {len(adaptation)}], received {selected}"
        )
    return adaptation.iloc[:selected].copy()


def _chunk_specs(
    query_ids: list[str],
    batch_size: int,
    *,
    context_run_signature: str,
    prediction_run_signature: str,
    context_root: Path,
    prediction_root: Path,
) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    for start in range(0, len(query_ids), int(batch_size)):
        stop = min(start + int(batch_size), len(query_ids))
        row_ids = query_ids[start:stop]
        context_signature = stable_hash(
            {
                "run_signature": context_run_signature,
                "kind": "per_query_context_indices",
                "start": start,
                "stop": stop,
                "row_ids": row_ids,
            }
        )
        prediction_signature = stable_hash(
            {
                "run_signature": prediction_run_signature,
                "kind": "batched_pair_predictions",
                "context_signature": context_signature,
                "start": start,
                "stop": stop,
                "row_ids": row_ids,
            }
        )
        specs.append(
            {
                "start": start,
                "stop": stop,
                "row_ids": row_ids,
                "context_path": context_root / "chunks" / f"chunk_{start:06d}.npz",
                "context_signature": context_signature,
                "prediction_path": prediction_root / f"chunk_{start:06d}.parquet",
                "prediction_signature": prediction_signature,
            }
        )
    return specs


def _prepare_chunk(
    spec: dict[str, Any],
    *,
    index: PolicyContextPerQueryIndex,
    query_x: np.ndarray,
    source_x: np.ndarray,
    source_y: np.ndarray,
    source_ids: np.ndarray,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    shot_ids: np.ndarray,
    knn_query_batch_size: int,
    neighbor_index: ExactGpuKnnIndex | None,
    force: bool,
) -> dict[str, Any]:
    started = time.perf_counter()
    cache_hit = bool(not force and not spec["context_needed"])
    if cache_hit and not bool(spec["prediction_needed"]):
        return {
            "contexts": None,
            "labels": None,
            "cache_hit": True,
            "selection_or_load_seconds": 0.0,
            "assembly_seconds": 0.0,
            "elapsed_seconds": time.perf_counter() - started,
        }
    selection_started = time.perf_counter()
    context_batch = _load_or_build_context_chunk(
        spec,
        index=index,
        query_x=query_x[spec["start"] : spec["stop"]],
        knn_query_batch_size=int(knn_query_batch_size),
        neighbor_index=neighbor_index,
        force=force,
    )
    selection_or_load_seconds = time.perf_counter() - selection_started
    contexts: list[np.ndarray] | None = None
    labels: list[np.ndarray] | None = None
    assembly_seconds = 0.0
    if bool(spec["prediction_needed"]):
        assembly_started = time.perf_counter()
        contexts, labels = _assemble_context_arrays(
            source_x,
            source_y,
            source_ids,
            shot_x,
            shot_y,
            shot_ids,
            context_batch,
        )
        assembly_seconds = time.perf_counter() - assembly_started
    return {
        "contexts": contexts,
        "labels": labels,
        "cache_hit": cache_hit,
        "selection_or_load_seconds": selection_or_load_seconds,
        "assembly_seconds": assembly_seconds,
        "elapsed_seconds": time.perf_counter() - started,
    }


def _assemble_context_arrays(
    source_x: np.ndarray,
    source_y: np.ndarray,
    source_ids: np.ndarray,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    shot_ids: np.ndarray,
    source_indices: np.ndarray,
) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Assemble every context with the same stable row-ID ordering as baselines."""

    source_features = np.asarray(source_x, dtype=np.float32)
    source_targets = np.asarray(source_y, dtype=np.float32).reshape(-1)
    source_row_ids = np.asarray(source_ids, dtype=str).reshape(-1)
    shot_features = np.asarray(shot_x, dtype=np.float32)
    shot_targets = np.asarray(shot_y, dtype=np.float32).reshape(-1)
    shot_row_ids = np.asarray(shot_ids, dtype=str).reshape(-1)
    if not (
        len(source_features) == len(source_targets) == len(source_row_ids)
        and len(shot_features) == len(shot_targets) == len(shot_row_ids)
    ):
        raise ValueError("context feature, target, and row-ID arrays are not aligned")
    contexts: list[np.ndarray] = []
    labels: list[np.ndarray] = []
    for indices in np.asarray(source_indices, dtype=np.int64):
        row_ids = np.concatenate([source_row_ids[indices], shot_row_ids])
        if len(np.unique(row_ids)) != len(row_ids):
            raise ValueError("source and adaptation rows overlap inside a context")
        order = np.argsort(row_ids, kind="stable")
        contexts.append(
            np.concatenate([source_features[indices], shot_features], axis=0)[order]
            .astype(np.float32, copy=False)
        )
        labels.append(
            np.concatenate([source_targets[indices], shot_targets], axis=0)[order]
            .astype(np.float32, copy=False)
        )
    return contexts, labels


def _load_or_build_context_chunk(
    spec: dict[str, Any],
    *,
    index: PolicyContextPerQueryIndex,
    query_x: np.ndarray,
    knn_query_batch_size: int,
    neighbor_index: ExactGpuKnnIndex | None,
    force: bool,
) -> np.ndarray:
    path = Path(spec["context_path"])
    if not force and _valid_context_chunk(
        path,
        spec["context_signature"],
        spec["row_ids"],
        source_rows=index.retrieve_budget,
        candidate_source_rows=len(index.source_x),
    ):
        with np.load(path, allow_pickle=False) as value:
            return np.asarray(value["source_indices"], dtype=np.int32)
    selected = index.select(
        query_x,
        knn_query_batch_size=int(knn_query_batch_size),
        neighbor_index=neighbor_index,
    )
    atomic_npz(
        path,
        signature=np.asarray(spec["context_signature"]),
        row_ids=np.asarray(spec["row_ids"], dtype="U"),
        source_indices=selected.source_indices.astype(np.int32, copy=False),
    )
    atomic_json(
        path.with_suffix(".json"),
        {
            "signature": spec["context_signature"],
            "start": spec["start"],
            "stop": spec["stop"],
            "row_ids": spec["row_ids"],
            "selector_audit": selected.audit,
        },
    )
    return selected.source_indices


def _valid_context_chunk(
    path: str | Path,
    signature: str,
    row_ids: list[str],
    *,
    source_rows: int,
    candidate_source_rows: int | None = None,
) -> bool:
    selected = Path(path)
    metadata_path = selected.with_suffix(".json")
    if not selected.is_file() or not metadata_path.is_file():
        return False
    try:
        metadata = read_json(metadata_path)
        if metadata.get("signature") != signature or metadata.get("row_ids") != row_ids:
            return False
        with np.load(selected, allow_pickle=False) as value:
            if str(value["signature"].item()) != signature:
                return False
            saved_ids = list(map(str, value["row_ids"].tolist()))
            indices = np.asarray(value["source_indices"], dtype=np.int64)
        if saved_ids != row_ids or indices.shape != (len(row_ids), int(source_rows)):
            return False
        if candidate_source_rows is not None and (
            np.any(indices < 0) or np.any(indices >= int(candidate_source_rows))
        ):
            return False
        return all(len(np.unique(row)) == int(source_rows) for row in indices)
    except (OSError, KeyError, TypeError, ValueError):
        return False


def _context_manifest_is_complete(
    path: Path,
    *,
    expected_signature: str | None = None,
) -> bool:
    if not path.is_file():
        return False
    try:
        manifest = read_json(path)
        if expected_signature is not None and manifest.get("signature") != expected_signature:
            return False
        source_rows = int(manifest["source_rows_per_query"])
        candidate_source_rows = int(manifest["candidate_source_rows"])
        for chunk in manifest["chunks"]:
            if not _valid_context_chunk(
                chunk["path"],
                chunk["signature"],
                list(map(str, chunk["row_ids"])),
                source_rows=source_rows,
                candidate_source_rows=candidate_source_rows,
            ):
                return False
        return True
    except (KeyError, OSError, TypeError, ValueError):
        return False


def _predict_with_oom_backoff(
    model: TabPFN3ContextBatchRegressor,
    contexts: list[np.ndarray],
    labels: list[np.ndarray],
    queries: np.ndarray,
    *,
    model_seed: int,
    batch_limit: int,
) -> tuple[np.ndarray, dict[str, Any], int]:
    predictions: list[np.ndarray] = []
    preprocessing_seconds = 0.0
    forward_seconds = 0.0
    model_forward_count = 0
    actual_batch_sizes: list[int] = []
    cursor = 0
    current_limit = min(max(1, int(batch_limit)), len(contexts))
    while cursor < len(contexts):
        size = min(current_limit, len(contexts) - cursor)
        try:
            result: PairBatchPrediction = model.predict_pairs(
                contexts[cursor : cursor + size],
                labels[cursor : cursor + size],
                queries[cursor : cursor + size],
                model_seeds=[int(model_seed)] * size,
            )
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            gc.collect()
            if size == 1:
                raise
            current_limit = max(1, size // 2)
            continue
        predictions.append(result.predictions)
        preprocessing_seconds += result.preprocessing_seconds
        forward_seconds += result.forward_seconds
        model_forward_count += result.model_forward_count
        actual_batch_sizes.append(size)
        cursor += size
    return (
        np.concatenate(predictions),
        {
            "preprocessing_seconds": preprocessing_seconds,
            "forward_seconds": forward_seconds,
            "model_forward_count": model_forward_count,
            "actual_batch_sizes": actual_batch_sizes,
            "tabpfn_version": result.tabpfn_version,
        },
        current_limit,
    )
