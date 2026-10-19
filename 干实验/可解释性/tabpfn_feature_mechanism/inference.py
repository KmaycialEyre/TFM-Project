"""Resumable matched-perturbation inference on frozen per-query contexts."""

from __future__ import annotations

import gc
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from config import MechanismConfig
from feature_groups import FeatureGroup, group_manifest, load_feature_groups
from perturbation import (
    DonorPlan,
    VariantSpec,
    build_query_variants,
    select_matched_donors,
    variant_specs,
)
from upstream import CellInputs, UpstreamRuntime


def run_lane(
    config_path: str,
    device: str,
    cells: list[str],
    *,
    force: bool = False,
    query_count: int | None = None,
    donor_repeats: int | None = None,
    run_root_override: str | None = None,
) -> None:
    config = MechanismConfig.load(config_path)
    if run_root_override is not None:
        config.values["runtime"]["run_root"] = str(Path(run_root_override).resolve())
    threads = int(config.values["runtime"]["cpu_threads_per_worker"])
    os.environ["OMP_NUM_THREADS"] = str(threads)
    os.environ["MKL_NUM_THREADS"] = str(threads)
    torch.set_num_threads(threads)
    runtime = UpstreamRuntime.load(config)
    model = runtime.new_model(device)
    try:
        for cell in cells:
            try:
                result = run_cell(
                    config,
                    runtime,
                    model,
                    cell=str(cell),
                    device=str(device),
                    force=bool(force),
                    query_count=query_count,
                    donor_repeats=donor_repeats,
                )
                _notify(
                    config,
                    "cell_completed",
                    "TabPFN机制实验完成一个细胞",
                    f"cell={cell}; queries={result['query_rows']}; "
                    f"chunks={result['chunks']}; elapsed={result['elapsed_seconds'] / 60:.1f} min",
                    metadata=result,
                )
            except BaseException as error:
                _notify(
                    config,
                    "cell_failed",
                    "TabPFN机制实验细胞任务失败",
                    f"cell={cell}; device={device}; {type(error).__name__}: {error}",
                )
                raise
    finally:
        model.release()


def run_cell(
    config: MechanismConfig,
    runtime: UpstreamRuntime,
    model: Any,
    *,
    cell: str,
    device: str,
    force: bool,
    query_count: int | None,
    donor_repeats: int | None,
) -> dict[str, Any]:
    from tfm.tabpfn3_batch import QUERY_SET_BATCH_ALGORITHM_VERSION

    started = time.perf_counter()
    inputs = runtime.cell_inputs(cell, query_count=query_count)
    groups = load_feature_groups(
        config.group_config,
        contract_name=inputs.feature_contract,
        raw_feature_names=inputs.raw_feature_names,
        encoded_feature_names=inputs.encoded_feature_names,
    )
    repeats = int(
        donor_repeats
        if donor_repeats is not None
        else config.values["perturbation"]["donor_repeats"]
    )
    specs = variant_specs(groups, repeats)
    perturbation = config.values["perturbation"]
    donor_plan = select_matched_donors(
        inputs.pool_x,
        inputs.pool_loci,
        inputs.query_positions,
        groups,
        repeats=repeats,
        nearest_candidates=int(perturbation["nearest_candidates"]),
        choice_window=int(perturbation["choice_window"]),
        clip_scaled_features=float(perturbation["clip_scaled_features"]),
        minimum_group_distance=float(perturbation["minimum_group_distance"]),
        random_seed=_cell_seed(int(config.values["sampling"]["random_seed"]), cell),
        cpu_threads=int(config.values["runtime"]["cpu_threads_per_worker"]),
    )
    variants = build_query_variants(
        inputs.query_x,
        inputs.pool_x,
        groups,
        donor_plan.donor_indices,
        specs,
    )
    output_root = config.run_root / "cells" / cell
    output_root.mkdir(parents=True, exist_ok=True)
    _enrich_and_save_audit(output_root, inputs, donor_plan, groups, specs)

    signature = stable_hash(
        {
            "format": "xudongran.tabpfn_feature_mechanism.v1",
            "experiment_id": config.values["experiment_id"],
            "cell": cell,
            "query_ids": inputs.query_metadata["observation_id"].tolist(),
            "groups": group_manifest(groups),
            "variant_specs": [spec.__dict__ for spec in specs],
            "donors_sha256": hashlib.sha256(
                np.ascontiguousarray(donor_plan.donor_indices).tobytes()
            ).hexdigest(),
            "context_method": config.values["upstream"]["context_method"],
            "context_budget": config.values["model"]["context_budget"],
            "model_seed": config.values["model"]["model_seed"],
            "pair_batch_size": config.values["model"]["pair_batch_size"],
            "pair_batch_algorithm": QUERY_SET_BATCH_ALGORITHM_VERSION,
            "device_invariant": True,
        }
    )
    result_path = output_root / "result.json"
    final_path = output_root / "predictions.parquet"
    if not force and _valid_final(
        result_path, final_path, signature, len(inputs.query_x), len(specs)
    ):
        return json.loads(result_path.read_text(encoding="utf-8"))

    batch_size = int(config.values["model"]["pair_batch_size"])
    model_seed = int(config.values["model"]["model_seed"])
    preprocessing_seconds = 0.0
    forward_seconds = 0.0
    physical_forwards = 0
    chunk_paths: list[Path] = []
    for start in range(0, len(inputs.query_x), batch_size):
        stop = min(start + batch_size, len(inputs.query_x))
        chunk_path = output_root / "chunks" / f"chunk_{start:06d}.parquet"
        chunk_meta = chunk_path.with_suffix(".json")
        chunk_signature = stable_hash(
            {
                "run": signature,
                "start": start,
                "stop": stop,
                "query_ids": inputs.query_metadata.iloc[start:stop]["observation_id"].tolist(),
            }
        )
        chunk_paths.append(chunk_path)
        if not force and _valid_chunk(
            chunk_path,
            chunk_meta,
            chunk_signature,
            expected_rows=(stop - start) * len(specs),
        ):
            continue
        result = model.predict_query_sets(
            inputs.contexts[start:stop],
            inputs.context_labels[start:stop],
            variants[start:stop],
            model_seeds=[model_seed] * (stop - start),
        )
        if result.predictions.shape != (stop - start, len(specs)):
            raise RuntimeError(f"unexpected prediction shape: {result.predictions.shape}")
        frame = _prediction_frame(
            inputs.query_metadata.iloc[start:stop].reset_index(drop=True),
            specs,
            result.predictions,
        )
        atomic_parquet(frame, chunk_path)
        atomic_json(
            chunk_meta,
            {
                "signature": chunk_signature,
                "start": start,
                "stop": stop,
                "rows": len(frame),
                "queries": stop - start,
                "variants_per_query": len(specs),
                "preprocessing_seconds": result.preprocessing_seconds,
                "forward_seconds": result.forward_seconds,
                "physical_model_forwards": result.model_forward_count,
                "queries_per_context": result.queries_per_context,
                "tabpfn_version": result.tabpfn_version,
                "device": device,
            },
        )
        preprocessing_seconds += float(result.preprocessing_seconds)
        forward_seconds += float(result.forward_seconds)
        physical_forwards += int(result.model_forward_count)

    combined = pd.concat([pd.read_parquet(path) for path in chunk_paths], ignore_index=True)
    expected_rows = len(inputs.query_x) * len(specs)
    if len(combined) != expected_rows:
        raise RuntimeError(f"combined prediction rows changed: {len(combined)} != {expected_rows}")
    baseline = combined.loc[combined["kind"].eq("baseline")]
    if baseline["observation_id"].duplicated().any() or len(baseline) != len(inputs.query_x):
        raise RuntimeError("every query must have exactly one baseline prediction")
    expected_ids = inputs.query_metadata["observation_id"].astype(str).tolist()
    if baseline["observation_id"].astype(str).tolist() != expected_ids:
        raise RuntimeError("baseline predictions no longer follow query order")
    drift = np.abs(
        baseline["prediction"].to_numpy(dtype=np.float64)
        - baseline["reference_prediction"].to_numpy(dtype=np.float64)
    )
    maximum_drift = float(drift.max())
    scalar_audit = _audit_against_scalar_inference(
        model,
        inputs,
        baseline.reset_index(drop=True),
        historical_reference_drift=drift,
        evenly_spaced=int(config.values["model"]["scalar_audit_evenly_spaced"]),
        largest_historical_drift=int(
            config.values["model"]["scalar_audit_largest_historical_drift"]
        ),
    )
    scalar_maximum_drift = float(scalar_audit["absolute_drift"].max())
    scalar_mean_drift = float(scalar_audit["absolute_drift"].mean())
    allowed_scalar_drift = float(config.values["model"]["maximum_scalar_drift"])
    atomic_parquet(scalar_audit, output_root / "scalar_audit.parquet")
    if scalar_maximum_drift > allowed_scalar_drift:
        worst = scalar_audit.loc[scalar_audit["absolute_drift"].idxmax()]
        raise RuntimeError(
            "query-set batching differs from official scalar inference: "
            f"{scalar_maximum_drift:.6f} exceeds {allowed_scalar_drift:.6f}; "
            f"position={int(worst['query_position'])}; "
            f"observation_id={worst['observation_id']}"
        )
    atomic_parquet(combined, final_path)
    result_values = {
        "format": "xudongran.tabpfn_feature_mechanism.cell.v1",
        "signature": signature,
        "cell": cell,
        "device": device,
        "query_rows": len(inputs.query_x),
        "unique_target_loci": int(inputs.query_metadata["target_locus_id"].nunique()),
        "feature_groups": len(groups),
        "donor_repeats": repeats,
        "single_perturbations_per_repeat": len(groups),
        "pair_perturbations_per_repeat": len(groups) * (len(groups) - 1) // 2,
        "variants_per_query": len(specs),
        "logical_predictions": expected_rows,
        "chunks": len(chunk_paths),
        "physical_model_forwards_new": physical_forwards,
        "pair_batch_algorithm": QUERY_SET_BATCH_ALGORITHM_VERSION,
        "preprocessing_seconds_new": preprocessing_seconds,
        "forward_seconds_new": forward_seconds,
        "maximum_reference_prediction_drift": maximum_drift,
        "mean_reference_prediction_drift": float(drift.mean()),
        "reference_prediction_status": "historical_unsafe_batching_audit_only",
        "scalar_audit_rows": len(scalar_audit),
        "scalar_audit_fit_mode": "fit_preprocessors_memory_saving",
        "maximum_scalar_prediction_drift": scalar_maximum_drift,
        "mean_scalar_prediction_drift": scalar_mean_drift,
        "maximum_allowed_scalar_prediction_drift": allowed_scalar_drift,
        "scalar_audit_path": str(output_root / "scalar_audit.parquet"),
        "test_labels_used_for_context": False,
        "test_labels_used_for_donor_matching": False,
        "prediction_path": str(final_path),
        "elapsed_seconds": time.perf_counter() - started,
    }
    atomic_json(result_path, result_values)
    return result_values


def _audit_against_scalar_inference(
    model: Any,
    inputs: CellInputs,
    baseline: pd.DataFrame,
    *,
    historical_reference_drift: np.ndarray,
    evenly_spaced: int,
    largest_historical_drift: int,
) -> pd.DataFrame:
    """Compare fused batching with TabPFN's public no-cache fit/predict path.

    The old upstream predictions were produced by an unsafe preprocessing
    shortcut, so they cannot serve as a correctness oracle.  We instead audit
    positions covering the full query order plus the largest historical
    disagreements against the official scalar, no-cache estimator path.  The
    ordinary ``fit_with_cache`` mode quantizes the context cache and is an
    approximation to the full forward used by this batched implementation.
    """

    positions, reasons = _scalar_audit_positions(
        len(inputs.query_x),
        historical_reference_drift,
        evenly_spaced=evenly_spaced,
        largest_historical_drift=largest_historical_drift,
    )
    rows: list[dict[str, Any]] = []
    estimator = model.estimator
    original_fit_mode = estimator.fit_mode
    original_memory_saving_mode = estimator.memory_saving_mode
    try:
        estimator.fit_mode = "fit_preprocessors"
        estimator.memory_saving_mode = True
        for position in positions:
            model.fit(inputs.contexts[position], inputs.context_labels[position])
            scalar_prediction = float(model.predict(inputs.query_x[position : position + 1])[0])
            selected = baseline.iloc[position]
            batched_prediction = float(selected["prediction"])
            old_reference = float(selected["reference_prediction"])
            rows.append(
                {
                    "cell": inputs.cell,
                    "query_position": int(position),
                    "observation_id": str(selected["observation_id"]),
                    "selection_reason": "+".join(sorted(reasons[position])),
                    "scalar_fit_mode": "fit_preprocessors_memory_saving",
                    "batched_prediction": batched_prediction,
                    "scalar_prediction": scalar_prediction,
                    "absolute_drift": abs(batched_prediction - scalar_prediction),
                    "historical_reference_prediction": old_reference,
                    "historical_reference_absolute_drift": abs(scalar_prediction - old_reference),
                }
            )
    finally:
        estimator.fit_mode = original_fit_mode
        estimator.memory_saving_mode = original_memory_saving_mode
    return pd.DataFrame(rows).sort_values("query_position").reset_index(drop=True)


def _scalar_audit_positions(
    query_count: int,
    historical_reference_drift: np.ndarray,
    *,
    evenly_spaced: int,
    largest_historical_drift: int,
) -> tuple[list[int], dict[int, set[str]]]:
    if query_count < 1:
        raise ValueError("scalar audit requires at least one query")
    drift = np.asarray(historical_reference_drift, dtype=np.float64).reshape(-1)
    if len(drift) != query_count or not np.isfinite(drift).all():
        raise ValueError("historical drift must be finite and aligned with queries")
    if evenly_spaced < 1 or largest_historical_drift < 0:
        raise ValueError("scalar audit sample counts are invalid")
    reasons: dict[int, set[str]] = {}
    grid = np.linspace(
        0,
        query_count - 1,
        num=min(int(evenly_spaced), query_count),
        dtype=np.int64,
    )
    for position in grid.tolist():
        reasons.setdefault(int(position), set()).add("evenly_spaced")
    top_count = min(int(largest_historical_drift), query_count)
    if top_count:
        top = np.argsort(drift, kind="stable")[-top_count:]
        for position in top.tolist():
            reasons.setdefault(int(position), set()).add("largest_historical_drift")
    return sorted(reasons), reasons


def _prediction_frame(
    metadata: pd.DataFrame,
    specs: tuple[VariantSpec, ...],
    predictions: np.ndarray,
) -> pd.DataFrame:
    query_count = len(metadata)
    spec_frame = pd.DataFrame(
        [
            {
                "variant_position": spec.position,
                "state": spec.state,
                "kind": spec.kind,
                "repeat": spec.repeat,
                "group_a": spec.group_a,
                "group_b": spec.group_b,
            }
            for spec in specs
        ]
    )
    repeated_metadata = metadata.iloc[np.repeat(np.arange(query_count), len(specs))].reset_index(
        drop=True
    )
    repeated_specs = pd.concat([spec_frame] * query_count, ignore_index=True)
    result = pd.concat([repeated_metadata, repeated_specs], axis=1)
    result["prediction"] = np.asarray(predictions, dtype=np.float32).reshape(-1)
    return result


def _enrich_and_save_audit(
    output_root: Path,
    inputs: CellInputs,
    donor_plan: DonorPlan,
    groups: tuple[FeatureGroup, ...],
    specs: tuple[VariantSpec, ...],
) -> None:
    selection = inputs.query_metadata.copy()
    atomic_parquet(selection, output_root / "query_selection.parquet")
    diagnostics = donor_plan.diagnostics.copy()
    diagnostics["observation_id"] = inputs.query_metadata.iloc[
        diagnostics["query_local_position"].to_numpy(dtype=np.int64)
    ]["observation_id"].to_numpy()
    diagnostics["donor_observation_id"] = inputs.pool_ids[
        diagnostics["donor_pool_position"].to_numpy(dtype=np.int64)
    ]
    diagnostics["cell"] = inputs.cell
    diagnostics["query_edit_type"] = inputs.pool_edit_types[
        diagnostics["query_pool_position"].to_numpy(dtype=np.int64)
    ]
    diagnostics["donor_edit_type"] = inputs.pool_edit_types[
        diagnostics["donor_pool_position"].to_numpy(dtype=np.int64)
    ]
    diagnostics["same_edit_type"] = diagnostics["query_edit_type"].eq(
        diagnostics["donor_edit_type"]
    )
    atomic_parquet(diagnostics, output_root / "matched_donors.parquet")
    atomic_json(
        output_root / "contract.json",
        {
            "feature_contract": inputs.feature_contract,
            "raw_feature_width": len(inputs.raw_feature_names),
            "encoded_feature_width": len(inputs.encoded_feature_names),
            "groups": group_manifest(groups),
            "variants": [spec.__dict__ | {"state": spec.state} for spec in specs],
            "test_labels_used_for_donor_matching": False,
            "context_retrieval_frozen": True,
        },
    )


def _valid_chunk(
    path: Path,
    metadata_path: Path,
    signature: str,
    *,
    expected_rows: int,
) -> bool:
    if not path.is_file() or not metadata_path.is_file():
        return False
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("signature") != signature or int(metadata.get("rows", -1)) != expected_rows:
            return False
        return len(pd.read_parquet(path, columns=["prediction"])) == expected_rows
    except (OSError, ValueError, KeyError, TypeError):
        return False


def _valid_final(
    result_path: Path,
    prediction_path: Path,
    signature: str,
    query_rows: int,
    variants: int,
) -> bool:
    if not result_path.is_file() or not prediction_path.is_file():
        return False
    try:
        result = json.loads(result_path.read_text(encoding="utf-8"))
        return bool(
            result.get("signature") == signature
            and int(result.get("logical_predictions", -1)) == query_rows * variants
            and int(result.get("scalar_audit_rows", 0)) > 0
            and float(result.get("maximum_scalar_prediction_drift", float("inf")))
            <= float(result.get("maximum_allowed_scalar_prediction_drift", -1.0))
            and len(pd.read_parquet(prediction_path, columns=["prediction"]))
            == query_rows * variants
        )
    except (OSError, ValueError, KeyError, TypeError):
        return False


def stable_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def atomic_parquet(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp.parquet")
    frame.to_parquet(temporary, index=False)
    temporary.replace(path)


def _notify(
    config: MechanismConfig,
    event: str,
    title: str,
    body: str,
    *,
    metadata: dict[str, Any] | None = None,
) -> None:
    if not bool(config.values["runtime"].get("bark_enabled", True)):
        return
    try:
        from pipeline.notifications import notify

        notify(config.run_root, event, title, body, metadata=metadata)
    except Exception:  # noqa: BLE001 - notifications must never fail inference
        return


def _cell_seed(base: int, cell: str) -> int:
    return int(hashlib.sha256(f"{base}::{cell}".encode()).hexdigest()[:8], 16)


def release_process_memory() -> None:
    gc.collect()
    torch.cuda.empty_cache()
