"""Choose a safe TabPFN batch size for independent context/query pairs."""

from __future__ import annotations

import time
from typing import Any

import numpy as np
import torch
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.io import atomic_json, read_json, stable_hash
from pipeline.schema import ROW_ID
from pipeline.state import UnitLock, UnitState
from retrieval.neighbor_cache import ExactGpuKnnIndex
from retrieval.policy_context import PolicyConfig
from retrieval.policy_context_per_query import (
    ALGORITHM_VERSION,
    PolicyContextPerQueryIndex,
)
from scipy.stats import spearmanr
from tfm.tabpfn3_batch import (
    PAIR_BATCH_ALGORITHM_VERSION,
    TabPFN3ContextBatchRegressor,
)

from .build_retrieval_cache import prepare_tfm_features
from .run_tfm_per_query import _assemble_context_arrays, _policy_values

MAX_ABS_TOLERANCE = 2e-3
# The official cached path and the fused full forward use different CUDA
# reduction orders under mixed precision.  Keep a strict absolute bound on
# the [0, 1] target while allowing the observed sub-0.1% pointwise drift.
RELATIVE_RMS_TOLERANCE = 5e-3
MINIMUM_SPEARMAN = 0.999


def profile(config: ExperimentConfig, *, force: bool = False) -> dict[str, Any]:
    tfm = config.experiment["tfm"]
    per_query = dict(tfm.get("per_query", {}))
    context_budget = int(per_query.get("context_budget", tfm["context_budget"]))
    output = (
        config.run_root
        / "profiles"
        / "tabpfn3"
        / f"pair_batch_profile_ctx{context_budget}.json"
    )
    candidates = sorted(
        set(map(int, per_query.get("pair_batch_candidates", [1, 2, 4])))
    )
    if not candidates or candidates[0] != 1 or any(value < 1 for value in candidates):
        raise ValueError("per-query pair batch candidates must include positive batch size 1")
    policy_values = _policy_values(config)
    signature = stable_hash(
        {
            "algorithm": ALGORITHM_VERSION,
            "pair_batch_algorithm": PAIR_BATCH_ALGORITHM_VERSION,
            "model_path": tfm["model_path"],
            "n_estimators": tfm["n_estimators_final"],
            "candidates": candidates,
            "context_budget": context_budget,
            "device": tfm["device"],
            "policy": policy_values,
            "max_gpu_memory_fraction": float(
                per_query.get("max_gpu_memory_fraction", 0.85)
            ),
            "equivalence_tolerances": {
                "max_abs": MAX_ABS_TOLERANCE,
                "relative_rms": RELATIVE_RMS_TOLERANCE,
                "minimum_spearman": MINIMUM_SPEARMAN,
            },
        }
    )
    state = UnitState(
        config.run_root,
        f"tabpfn3/profile_per_query_pairs_ctx{context_budget}",
    )
    if not force and state.is_complete(signature, [output]):
        return read_json(output)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            data = ExperimentData.load(config, include_sequences=False)
            transformer, source_x = prepare_tfm_features(config, data, force=False)
            source = data.source()
            source_y = data.labels(source)
            shots = data.target("A549", 42, "adaptation")
            query = data.target_unlabeled("A549", 42).iloc[: max(candidates)]
            shot_x = transformer.transform(shots)
            query_x = transformer.transform(query)
            policy_config = PolicyConfig(
                context_budget=context_budget,
                floor_fraction=float(policy_values["floor_fraction"]),
                query_fraction=float(policy_values["query_fraction"]),
                label_weight=float(policy_values["label_weight"]),
                query_representatives=int(policy_values["query_representatives"]),
                neighbor_oversample=float(policy_values["neighbor_oversample"]),
                source_label_bins=int(policy_values["source_label_bins"]),
                random_state=42,
                device=str(tfm["device"]),
            )
            index_started = time.perf_counter()
            index = PolicyContextPerQueryIndex.build(
                np.asarray(source_x),
                source_y,
                shot_x,
                data.labels(shots),
                policy_config,
                cache_path=(
                    output.parent / f"pair_profile_static_index_ctx{context_budget}.npz"
                ),
                force_cache=force,
            )
            static_index_seconds = time.perf_counter() - index_started
            resident_index = ExactGpuKnnIndex(
                np.asarray(source_x),
                device=str(tfm["device"]),
            )
            selection_started = time.perf_counter()
            selected = index.select(
                query_x,
                knn_query_batch_size=int(
                    per_query.get("retrieval_query_batch_size", max(candidates))
                ),
                neighbor_index=resident_index,
            )
            query_selection_seconds = time.perf_counter() - selection_started
            assembly_started = time.perf_counter()
            shot_y = data.labels(shots)
            contexts, labels = _assemble_context_arrays(
                np.asarray(source_x),
                source_y,
                source[ROW_ID].astype(str).to_numpy(),
                shot_x,
                shot_y,
                shots[ROW_ID].astype(str).to_numpy(),
                selected.source_indices,
            )
            context_assembly_seconds = time.perf_counter() - assembly_started
            device = torch.device(str(tfm["device"]))
            capacity = int(torch.cuda.get_device_properties(device).total_memory)
            model = TabPFN3ContextBatchRegressor(
                model_path=config.path(tfm["model_path"]),
                device=str(tfm["device"]),
                n_estimators=int(tfm["n_estimators_final"]),
                random_state=42,
                context_budget=context_budget,
                auto_scale_n_estimators=bool(tfm["auto_scale_n_estimators"]),
                fit_mode=str(tfm["fit_mode"]),
                memory_saving_mode=tfm["memory_saving_mode"],
                inference_precision=tfm["inference_precision"],
            )
            records: list[dict[str, Any]] = []
            predictions_by_batch: dict[int, np.ndarray] = {}
            reference: np.ndarray | None = None
            official_comparison: dict[str, Any] | None = None
            order_invariance: dict[str, Any] | None = None
            distractor_invariance: dict[str, Any] | None = None
            try:
                model.predict_pairs(
                    contexts[:1],
                    labels[:1],
                    query_x[:1],
                    model_seeds=[42],
                )
                for batch_size in candidates:
                    torch.cuda.empty_cache()
                    torch.cuda.reset_peak_memory_stats(device)
                    started = time.perf_counter()
                    values: list[np.ndarray] = []
                    preprocessing_seconds = 0.0
                    forward_seconds = 0.0
                    physical_forwards = 0
                    error: str | None = None
                    try:
                        for start in range(0, len(contexts), batch_size):
                            stop = min(start + batch_size, len(contexts))
                            result = model.predict_pairs(
                                contexts[start:stop],
                                labels[start:stop],
                                query_x[start:stop],
                                model_seeds=[42] * (stop - start),
                            )
                            values.append(result.predictions)
                            preprocessing_seconds += result.preprocessing_seconds
                            forward_seconds += result.forward_seconds
                            physical_forwards += result.model_forward_count
                        torch.cuda.synchronize(device)
                    except torch.cuda.OutOfMemoryError as exc:
                        error = f"OutOfMemoryError: {exc}"
                        torch.cuda.empty_cache()
                    elapsed = time.perf_counter() - started
                    prediction = np.concatenate(values) if values else np.empty(0)
                    if reference is None and error is None:
                        reference = prediction.copy()
                    if error is None:
                        predictions_by_batch[int(batch_size)] = prediction.copy()
                    comparison = (
                        _comparison(reference, prediction)
                        if reference is not None and len(prediction) == len(reference)
                        else {
                            "finite": False,
                            "max_abs": None,
                            "relative_rms": None,
                            "passed": False,
                        }
                    )
                    record = {
                        "batch_size": batch_size,
                        "success": error is None,
                        "error": error,
                        "elapsed_seconds": elapsed,
                        "pairs_per_second": len(prediction) / max(elapsed, 1e-9),
                        "preprocessing_seconds": preprocessing_seconds,
                        "forward_seconds": forward_seconds,
                        "physical_model_forward_count": physical_forwards,
                        "peak_memory_bytes": int(torch.cuda.max_memory_allocated(device)),
                        "batch1_equivalence": comparison,
                    }
                    records.append(record)
                    state.heartbeat(batch_size=batch_size, success=error is None)
                    if error is not None:
                        break

                if reference is None:
                    raise RuntimeError("batch-size-1 TabPFN pair inference failed")
                invariance_batch = next(
                    (
                        value
                        for value in sorted(predictions_by_batch)
                        if value > 1
                    ),
                    None,
                )
                if invariance_batch is not None:
                    positions = np.arange(invariance_batch - 1, -1, -1)
                    reversed_pair = model.predict_pairs(
                        [contexts[position] for position in positions],
                        [labels[position] for position in positions],
                        query_x[positions],
                        model_seeds=[42] * invariance_batch,
                    ).predictions[positions]
                    order_invariance = _comparison(
                        predictions_by_batch[invariance_batch][:invariance_batch],
                        reversed_pair,
                    )
                    if len(contexts) >= 2 * invariance_batch - 1:
                        distractor_positions = np.concatenate(
                            [
                                np.asarray([0]),
                                np.arange(
                                    invariance_batch,
                                    2 * invariance_batch - 1,
                                ),
                            ]
                        )
                        distractor_pair = model.predict_pairs(
                            [contexts[position] for position in distractor_positions],
                            [labels[position] for position in distractor_positions],
                            query_x[distractor_positions],
                            model_seeds=[42] * invariance_batch,
                        ).predictions
                        distractor_invariance = _comparison(
                            predictions_by_batch[invariance_batch][:1],
                            distractor_pair[:1],
                        )
                    if not order_invariance["passed"] or (
                        distractor_invariance is not None
                        and not distractor_invariance["passed"]
                    ):
                        raise RuntimeError(
                            "TabPFN pair batching changed a prediction when only batch "
                            "order or the neighboring task changed"
                        )
                official_values = []
                official_rows = min(2, len(contexts))
                for position in range(official_rows):
                    model.estimator.random_state = 42
                    model.fit(contexts[position], labels[position])
                    official_values.append(float(model.predict(query_x[position : position + 1])[0]))
                official_comparison = _comparison(
                    np.asarray(official_values, dtype=np.float32),
                    reference[:official_rows],
                )
                if not official_comparison["passed"]:
                    raise RuntimeError(
                        "batched direct TabPFN path is not equivalent to the official scalar API: "
                        f"{official_comparison}"
                    )
            finally:
                model.release()
                resident_index.close()

            successful = [
                value
                for value in records
                if value["success"]
                and value["batch1_equivalence"]["passed"]
                and int(value["peak_memory_bytes"])
                <= int(float(per_query.get("max_gpu_memory_fraction", 0.85)) * capacity)
            ]
            if not successful:
                raise RuntimeError("no per-query TabPFN batch met equivalence and memory limits")
            best_throughput = max(float(value["pairs_per_second"]) for value in successful)
            efficient = [
                value
                for value in successful
                if float(value["pairs_per_second"]) >= 0.95 * best_throughput
            ]
            selected_batch_size = int(
                max(efficient, key=lambda value: int(value["batch_size"]))["batch_size"]
            )
            result = {
                "signature": signature,
                "algorithm": ALGORITHM_VERSION,
                "device": str(tfm["device"]),
                "capacity_bytes": capacity,
                "max_gpu_memory_fraction": float(
                    per_query.get("max_gpu_memory_fraction", 0.85)
                ),
                "context_rows_per_query": context_budget,
                "profile_query_rows": len(contexts),
                "candidate_source_rows": len(source),
                "selector_audit": selected.audit,
                "static_index_seconds": static_index_seconds,
                "query_selection_seconds": query_selection_seconds,
                "context_assembly_seconds": context_assembly_seconds,
                "raw_context_input_bytes_per_pair": int(
                    contexts[0].nbytes + labels[0].nbytes + query_x[0].nbytes
                ),
                "candidates": records,
                "official_scalar_equivalence": official_comparison,
                "batch_order_invariance": order_invariance,
                "batch_distractor_invariance": distractor_invariance,
                "selected": {"context_query_pairs": selected_batch_size},
            }
            atomic_json(output, result)
            state.complete(
                outputs={"profile": str(output)},
                metrics={"context_query_pairs": selected_batch_size},
            )
            return result
        except BaseException as error:
            state.fail(error)
            raise


def _comparison(reference: np.ndarray, candidate: np.ndarray) -> dict[str, Any]:
    reference_values = np.asarray(reference, dtype=np.float64)
    candidate_values = np.asarray(candidate, dtype=np.float64)
    delta = candidate_values - reference_values
    maximum = float(np.max(np.abs(delta))) if len(delta) else 0.0
    relative_rms = float(
        np.sqrt(np.mean(delta**2))
        / max(np.sqrt(np.mean(reference_values**2)), 1e-12)
    )
    finite = bool(np.isfinite(candidate_values).all())
    if len(reference_values) < 2:
        rank_correlation = 1.0
    else:
        rank_correlation = float(spearmanr(reference_values, candidate_values).statistic)
        if not np.isfinite(rank_correlation):
            rank_correlation = 1.0 if np.allclose(reference_values, candidate_values) else 0.0
    return {
        "finite": finite,
        "max_abs": maximum,
        "relative_rms": relative_rms,
        "spearman": rank_correlation,
        "passed": bool(
            finite
            and maximum <= MAX_ABS_TOLERANCE
            and relative_rms <= RELATIVE_RMS_TOLERANCE
            and rank_correlation >= MINIMUM_SPEARMAN
        ),
    }
