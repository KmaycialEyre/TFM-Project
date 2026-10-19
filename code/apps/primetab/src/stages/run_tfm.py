"""Resumable TabPFN inference over cached contexts and query chunks."""

from __future__ import annotations

import time
from typing import Any

import pandas as pd
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer, select_by_ids
from pipeline.io import atomic_json, atomic_parquet, read_json, stable_hash
from pipeline.notifications import notify
from pipeline.schema import ROW_ID
from pipeline.state import UnitLock, UnitState
from tfm.tabpfn3 import TabPFN3Regressor


def run_one(
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    method: str,
    cell: str,
    seed: int,
    force: bool = False,
    n_estimators: int | None = None,
) -> dict[str, Any]:
    context_path = config.run_root / "contexts" / method / cell / f"seed_{seed}.parquet"
    context_audit = read_json(context_path.with_suffix(".json"))
    context_manifest = pd.read_parquet(context_path).sort_values("context_order")
    if len(context_manifest) != 8023:
        raise ValueError(f"cached context size changed: {len(context_manifest)}")
    context = select_by_ids(data.frame, context_manifest[ROW_ID])
    query = data.target_unlabeled(cell, seed)
    transformer = SourceFeatureTransformer.load(config.run_root / "tfm" / "features" / "transformer.npz")
    tfm_config = config.experiment["tfm"]
    estimator_count = int(tfm_config["n_estimators_final"] if n_estimators is None else n_estimators)
    output_root = config.run_root / "predictions" / f"tabpfn3_{method}" / cell / f"seed_{seed}"
    final_path = output_root / "predictions.parquet"
    result_path = output_root / "result.json"
    signature = stable_hash(
        {
            "context_signature": context_audit["signature"],
            "model_path": tfm_config["model_path"],
            "n_estimators": estimator_count,
            "query_ids": query[ROW_ID].astype(str).tolist(),
        }
    )
    state = UnitState(config.run_root, f"tabpfn3/{method}/{cell}/{seed}")
    if not force and state.is_complete(signature, [final_path, result_path]):
        return read_json(result_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            profile_path = config.run_root / "profiles" / "tabpfn3" / "batch_profile.json"
            chunk_size = int(
                read_json(profile_path)["selected"]["predict"]
                if profile_path.is_file()
                else tfm_config["query_batch_size"]
            )
            chunk_paths = [
                output_root / "chunks" / f"chunk_{start:06d}.parquet"
                for start in range(0, len(query), chunk_size)
            ]
            chunk_specs = []
            for start, path in zip(range(0, len(query), chunk_size), chunk_paths):
                stop = min(start + chunk_size, len(query))
                ids = query.iloc[start:stop][ROW_ID].astype(str).tolist()
                chunk_signature = stable_hash(
                    {"run_signature": signature, "start": start, "stop": stop, "ids": ids}
                )
                chunk_specs.append((start, stop, path, chunk_signature, ids))
            missing = [
                path
                for _start, _stop, path, chunk_signature, ids in chunk_specs
                if force or not _valid_chunk(path, chunk_signature, ids)
            ]
            if missing:
                model = TabPFN3Regressor(
                    model_path=config.path(tfm_config["model_path"]),
                    device=str(tfm_config["device"]),
                    n_estimators=estimator_count,
                    random_state=seed,
                    auto_scale_n_estimators=bool(tfm_config["auto_scale_n_estimators"]),
                    fit_mode=str(tfm_config["fit_mode"]),
                    memory_saving_mode=tfm_config["memory_saving_mode"],
                    inference_precision=tfm_config["inference_precision"],
                )
                model.fit(transformer.transform(context), data.labels(context))
                try:
                    for chunk_index, (start, stop, path, chunk_signature, ids) in enumerate(
                        chunk_specs
                    ):
                        if not force and _valid_chunk(path, chunk_signature, ids):
                            continue
                        selected = query.iloc[start:stop]
                        prediction = model.predict(transformer.transform(selected))
                        atomic_parquet(
                            pd.DataFrame(
                                {ROW_ID: selected[ROW_ID].astype(str), "prediction": prediction}
                            ),
                            path,
                        )
                        atomic_json(
                            path.with_suffix(".json"),
                            {
                                "signature": chunk_signature,
                                "start": start,
                                "stop": stop,
                                "row_ids": ids,
                            },
                        )
                        state.heartbeat(
                            chunk=chunk_index + 1,
                            total_chunks=len(chunk_paths),
                            predicted_rows=stop,
                        )
                finally:
                    model.release()
            chunks = [pd.read_parquet(path) for path in chunk_paths]
            predictions = pd.concat(chunks, ignore_index=True)
            if predictions[ROW_ID].tolist() != query[ROW_ID].astype(str).tolist():
                raise RuntimeError("TabPFN prediction chunks are missing, duplicated, or reordered")
            atomic_parquet(predictions, final_path)
            result = {
                "model": "tabpfn3",
                "method": method,
                "cell": cell,
                "seed": seed,
                "rows": len(predictions),
                "context_rows": len(context),
                "source_context_rows": int((context_manifest.origin == "hek293t_retrieved").sum()),
                "shot_context_rows": int((context_manifest.origin == "target_shot").sum()),
                "n_estimators": estimator_count,
                "query_batch_size": chunk_size,
                "prediction_path": str(final_path),
                "elapsed_seconds": time.perf_counter() - started,
            }
            atomic_json(result_path, result)
            state.complete(outputs={"predictions": str(final_path), "result": str(result_path)})
            return result
        except BaseException as error:
            state.fail(error)
            notify(
                config.run_root,
                "task_failed",
                "TabPFN任务失败",
                f"method={method} cell={cell} seed={seed} {type(error).__name__}: {error}; state={state.path}",
            )
            raise


def _valid_chunk(path, signature: str, row_ids: list[str]) -> bool:
    metadata_path = path.with_suffix(".json")
    if not path.is_file() or not metadata_path.is_file():
        return False
    try:
        metadata = read_json(metadata_path)
        if metadata.get("signature") != signature or metadata.get("row_ids") != row_ids:
            return False
        frame = pd.read_parquet(path, columns=[ROW_ID, "prediction"])
    except (OSError, KeyError, ValueError):
        return False
    return (
        frame[ROW_ID].astype(str).tolist() == row_ids
        and len(frame) == len(row_ids)
        and frame["prediction"].notna().all()
    )


def run(
    config: ExperimentConfig,
    *,
    methods: tuple[str, ...] = ("random", "policy"),
    force: bool = False,
) -> None:
    data = ExperimentData.load(config)
    cells = list(map(str, config.experiment["data"]["target_cells"]))
    seeds = list(map(int, config.experiment["data"]["split_seeds"]))
    for method in methods:
        completed = 0
        for cell in cells:
            for seed in seeds:
                run_one(config, data, method=method, cell=cell, seed=seed, force=force)
                completed += 1
        notify(
            config.run_root,
            "model_test_completed",
            f"TabPFN {method}全部目标预测完成",
            f"completed={completed}/{len(cells) * len(seeds)} predictions={config.run_root / 'predictions' / ('tabpfn3_' + method)}",
        )
