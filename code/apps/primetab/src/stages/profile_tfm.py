"""Empirically choose the TabPFN query chunk size on the V100."""

from __future__ import annotations

import time
from typing import Any

import pandas as pd
import torch
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.io import atomic_json, read_json, stable_hash
from pipeline.state import UnitLock, UnitState
from retrieval.random_context import select_random_context
from tfm.tabpfn3 import TabPFN3Regressor

from .build_retrieval_cache import prepare_tfm_features


def profile(config: ExperimentConfig, *, force: bool = False) -> dict[str, Any]:
    output = config.run_root / "profiles" / "tabpfn3" / "batch_profile.json"
    tfm = config.experiment["tfm"]
    signature = stable_hash(
        {
            "model_path": tfm["model_path"],
            "candidates": tfm["query_batch_candidates"],
            "context_budget": tfm["context_budget"],
            "device": tfm["device"],
        }
    )
    state = UnitState(config.run_root, "tabpfn3/profile")
    if not force and state.is_complete(signature, [output]):
        return read_json(output)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            data = ExperimentData.load(config)
            transformer, _ = prepare_tfm_features(config, data, force=False)
            source = data.source()
            shots = data.target("A549", 42, "adaptation")
            query = data.target_unlabeled("A549", 42).iloc[:1024].reset_index(drop=True)
            selection = select_random_context(
                source_rows=len(source),
                shot_rows=len(shots),
                context_budget=int(tfm["context_budget"]),
                random_state=117,
            )
            context = pd.concat(
                [source.iloc[selection.source_indices], shots], ignore_index=True
            )
            model = TabPFN3Regressor(
                model_path=config.path(tfm["model_path"]),
                device=str(tfm["device"]),
                n_estimators=int(tfm["n_estimators_final"]),
                random_state=117,
                auto_scale_n_estimators=bool(tfm["auto_scale_n_estimators"]),
                fit_mode=str(tfm["fit_mode"]),
                memory_saving_mode=tfm["memory_saving_mode"],
                inference_precision=tfm["inference_precision"],
            )
            fit_started = time.perf_counter()
            model.fit(transformer.transform(context), data.labels(context))
            fit_elapsed = time.perf_counter() - fit_started
            device = torch.device(str(tfm["device"]))
            capacity = int(torch.cuda.get_device_properties(device).total_memory)
            candidates: list[dict[str, Any]] = []
            try:
                model.predict(transformer.transform(query.iloc[:32]))
                for batch_size in map(int, tfm["query_batch_candidates"]):
                    torch.cuda.reset_peak_memory_stats(device.index)
                    started = time.perf_counter()
                    completed = 0
                    error: str | None = None
                    try:
                        for start in range(0, len(query), batch_size):
                            stop = min(start + batch_size, len(query))
                            model.predict(transformer.transform(query.iloc[start:stop]))
                            completed += stop - start
                        torch.cuda.synchronize(device.index)
                    except torch.cuda.OutOfMemoryError as exc:
                        error = f"OutOfMemoryError: {exc}"
                    elapsed = time.perf_counter() - started
                    candidates.append(
                        {
                            "batch_size": batch_size,
                            "success": error is None,
                            "error": error,
                            "elapsed_seconds": elapsed,
                            "rows_per_second": completed / max(elapsed, 1e-9),
                            "peak_memory_bytes": int(
                                torch.cuda.max_memory_allocated(device.index)
                            ),
                        }
                    )
                    state.heartbeat(batch_size=batch_size, success=error is None)
                    if error is not None:
                        break
            finally:
                model.release()
            successful = [
                value
                for value in candidates
                if value["success"]
                and int(value["peak_memory_bytes"]) <= int(0.85 * capacity)
            ]
            if not successful:
                raise RuntimeError("no TabPFN query batch met the 85% memory limit")
            best_throughput = max(float(value["rows_per_second"]) for value in successful)
            efficient = [
                value
                for value in successful
                if float(value["rows_per_second"]) >= 0.95 * best_throughput
            ]
            selected = int(
                max(efficient, key=lambda value: int(value["batch_size"]))["batch_size"]
            )
            result = {
                "signature": signature,
                "device": str(tfm["device"]),
                "capacity_bytes": capacity,
                "context_rows": len(context),
                "query_rows": len(query),
                "fit_elapsed_seconds": fit_elapsed,
                "candidates": candidates,
                "selected": {"predict": selected},
            }
            atomic_json(output, result)
            state.complete(outputs={"profile": str(output)}, metrics={"predict": selected})
            return result
        except BaseException as error:
            state.fail(error)
            raise
