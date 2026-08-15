from __future__ import annotations

import gc
import json
import math
import os
import sys
import time
from typing import Any

import numpy as np
import pandas as pd
import torch
from sklearn.neighbors import NearestNeighbors
from utils import EXPERIMENT_DIR, atomic_json, atomic_parquet, stable_hash, stable_seed

REPO_ROOT = EXPERIMENT_DIR.parents[4]
FEATURE_MECHANISM = REPO_ROOT / "workspace/xudongran/experiments/tabpfn_feature_mechanism"
if str(FEATURE_MECHANISM) not in sys.path:
    sys.path.insert(0, str(FEATURE_MECHANISM))

from config import MechanismConfig
from upstream import (
    CellInputs,
    UpstreamRuntime,
    load_frozen_context_indices,
    load_reference_predictions,
)


def _pair_eligible_inputs(
    runtime: UpstreamRuntime,
    cell: str,
    config: MechanismConfig,
) -> CellInputs:
    """Select one query per pair-eligible locus without using measured outcome."""
    row_id = runtime.helpers["ROW_ID"]
    group_id = runtime.helpers["GROUP_ID"]
    label = runtime.helpers["LABEL"]
    split_seed = int(config.values["upstream"]["split_seed"])
    test = runtime.data.target(cell, split_seed, "test").reset_index(drop=True)
    ids = test[row_id].astype(str).to_numpy()
    position_by_id = {value: position for position, value in enumerate(ids)}
    nodes = config.values["perturbation"]["nodes"]
    driver_columns = [f"delta__{spec['focal_feature']}" for spec in nodes.values()]
    pair_columns = [
        "pair_id",
        "cell",
        "target_locus_id",
        "observation_id",
        "donor_observation_id",
        "exact_context",
        *driver_columns,
    ]
    pairs = pd.read_parquet(
        config.resolve(config.values["analysis"]["pair_signals"]),
        columns=pair_columns,
    )
    pairs = pairs.loc[pairs.cell.astype(str).eq(str(cell)) & pairs.exact_context].copy()
    pairs = pairs.loc[
        pairs.observation_id.astype(str).isin(position_by_id)
        & pairs.donor_observation_id.astype(str).isin(position_by_id)
    ].copy()
    pairs["_driver_contrast"] = (
        pairs[driver_columns].abs().replace([np.inf, -np.inf], np.nan).max(axis=1)
    )
    pairs = pairs.dropna(subset=["_driver_contrast"])
    per_locus = (
        pairs.sort_values(
            ["target_locus_id", "_driver_contrast", "pair_id"],
            ascending=[True, False, True],
        )
        .groupby("target_locus_id", sort=False, group_keys=False)
        .head(1)
        .reset_index(drop=True)
    )
    requested = int(config.values["sampling"]["queries_per_cell"])
    selected_count = min(requested, len(per_locus))
    minimum = int(config.values["analysis"]["minimum_real_swap_pairs"])
    if selected_count < minimum:
        raise ValueError(
            f"{cell} has only {selected_count} pair-eligible loci; minimum is {minimum}"
        )
    rng = np.random.default_rng(
        stable_seed(int(config.values["sampling"]["random_seed"]), cell, "pair-eligible")
    )
    chosen = per_locus.iloc[np.sort(rng.choice(len(per_locus), size=selected_count, replace=False))]
    query_ids = []
    for pair in chosen.itertuples(index=False):
        endpoint = (
            stable_seed(int(config.values["sampling"]["random_seed"]), cell, pair.pair_id) % 2
        )
        query_ids.append(
            str(pair.observation_id) if endpoint == 0 else str(pair.donor_observation_id)
        )
    query_positions = np.asarray(sorted(position_by_id[value] for value in query_ids), dtype=int)
    query = test.iloc[query_positions].reset_index(drop=True)
    pool_x = runtime.transformer.transform(test.drop(columns=[label]))
    query_x = runtime.transformer.transform(query.drop(columns=[label]))
    shots = runtime.data.target(cell, split_seed, "adaptation")
    shot_x = runtime.transformer.transform(shots)
    shot_y = runtime.data.labels(shots)
    shot_ids = shots[row_id].astype(str).to_numpy()
    source_indices = load_frozen_context_indices(
        config,
        cell=cell,
        seed=split_seed,
        query_ids=query[row_id].astype(str).tolist(),
        expected_source_rows=int(config.values["model"]["context_budget"]) - len(shots),
    )
    from stages.run_tfm_per_query import _assemble_context_arrays

    contexts, context_labels = _assemble_context_arrays(
        runtime.source_x,
        runtime.source_y,
        runtime.source_ids,
        shot_x,
        shot_y,
        shot_ids,
        source_indices,
    )
    reference = load_reference_predictions(
        config,
        cell=cell,
        seed=split_seed,
        query_ids=query[row_id].astype(str).tolist(),
    )
    metadata = pd.DataFrame(
        {
            "observation_id": query[row_id].astype(str),
            "target_locus_id": query[group_id].astype(str),
            "cell": str(cell),
            "truth": query[label].to_numpy(dtype=np.float32),
            "edit_type": _edit_type(query),
            "pool_position": query_positions,
            "reference_prediction": reference,
            "selection_basis": "exact_context_pair_driver_contrast_no_outcome",
        }
    )
    if metadata.target_locus_id.duplicated().any():
        raise RuntimeError("pair-eligible query selection returned a duplicate locus")
    return CellInputs(
        cell=str(cell),
        query_metadata=metadata,
        query_x=query_x,
        pool_x=pool_x,
        pool_ids=ids,
        pool_loci=test[group_id].astype(str).to_numpy(),
        pool_edit_types=_edit_type(test).to_numpy(),
        query_positions=query_positions,
        contexts=contexts,
        context_labels=context_labels,
        raw_feature_names=tuple(runtime.transformer.feature_names),
        encoded_feature_names=tuple(runtime.transformer.output_feature_names),
        feature_contract=str(runtime.data.contract.name),
    )


def _edit_type(frame: pd.DataFrame) -> pd.Series:
    columns = {
        "edit_type_substitution": "substitution",
        "edit_type_insertion": "insertion",
        "edit_type_deletion": "deletion",
    }
    active = frame[list(columns)].fillna(0).astype(float).gt(0.5)
    if not active.sum(axis=1).eq(1).all():
        raise ValueError("edit type columns are not one-hot")
    return active.idxmax(axis=1).map(columns)


def _encoded_index(names: tuple[str, ...], feature: str) -> int:
    matches = [index for index, name in enumerate(names) if name == feature]
    if len(matches) != 1:
        raise KeyError(f"numeric feature does not map to one encoded column: {feature}")
    return matches[0]


def _module_indices(names: tuple[str, ...], features: list[str]) -> np.ndarray:
    return np.asarray([_encoded_index(names, feature) for feature in features], dtype=np.int64)


def _variant_specs(config: MechanismConfig) -> list[dict[str, Any]]:
    specs = [
        {"kind": "baseline", "intervention": "baseline", "dose": 0.0, "direction": "none"},
        {"kind": "sham", "intervention": "sham", "dose": 0.0, "direction": "none"},
    ]
    nodes = config.values["perturbation"]["nodes"]
    for node in nodes:
        for dose in map(float, config.values["perturbation"]["doses"]):
            specs.append(
                {
                    "kind": "continuous_do",
                    "intervention": node,
                    "dose": dose,
                    "direction": "up" if dose > 0 else "down",
                }
            )
    for kind in ["module_donor", "real_same_locus_swap"]:
        for node in nodes:
            for direction in ["down", "up"]:
                specs.append(
                    {
                        "kind": kind,
                        "intervention": node,
                        "dose": float("nan"),
                        "direction": direction,
                    }
                )
    for position, spec in enumerate(specs):
        spec["variant_position"] = position
    return specs


def _select_module_donors(inputs: Any, config: MechanismConfig) -> tuple[dict, pd.DataFrame]:
    pool = np.asarray(inputs.pool_x, dtype=np.float32)
    loci = np.asarray(inputs.pool_loci, dtype=str)
    query_positions = np.asarray(inputs.query_positions, dtype=int)
    all_indices = np.arange(pool.shape[1], dtype=int)
    maximum = int(config.values["perturbation"]["nearest_candidates"])
    minimum = float(config.values["perturbation"]["minimum_driver_change"])
    clipped = np.clip(
        pool,
        -float(config.values["perturbation"]["clip_scaled_features"]),
        float(config.values["perturbation"]["clip_scaled_features"]),
    )
    result: dict[tuple[str, str], np.ndarray] = {}
    rows = []
    for node, spec in config.values["perturbation"]["nodes"].items():
        group = _module_indices(inputs.encoded_feature_names, list(spec["module_features"]))
        focal = _encoded_index(inputs.encoded_feature_names, str(spec["focal_feature"]))
        complement = np.setdiff1d(all_indices, group, assume_unique=True)
        neighbors = min(maximum + 1, len(pool))
        matcher = NearestNeighbors(
            n_neighbors=neighbors, algorithm="brute", metric="euclidean", n_jobs=12
        ).fit(clipped[:, complement])
        distances, candidates = matcher.kneighbors(clipped[query_positions][:, complement])
        for direction in ["down", "up"]:
            result[(node, direction)] = np.full(len(query_positions), -1, dtype=np.int32)
        orientation = float(spec["orientation"])
        for local, pool_position in enumerate(query_positions):
            acceptable: dict[str, list[tuple[float, int, float, float]]] = {"down": [], "up": []}
            for rank, (candidate, distance) in enumerate(
                zip(candidates[local], distances[local], strict=True)
            ):
                candidate = int(candidate)
                if candidate == pool_position or loci[candidate] == loci[pool_position]:
                    continue
                group_distance = float(
                    np.linalg.norm(pool[candidate, group] - pool[pool_position, group])
                )
                if group_distance <= float(config.values["perturbation"]["minimum_group_distance"]):
                    continue
                change = orientation * float(pool[candidate, focal] - pool[pool_position, focal])
                if change >= minimum:
                    acceptable["up"].append((float(distance), candidate, change, group_distance))
                elif change <= -minimum:
                    acceptable["down"].append((float(distance), candidate, change, group_distance))
            for direction in ["down", "up"]:
                if not acceptable[direction]:
                    continue
                distance, donor, change, group_distance = min(acceptable[direction])
                result[(node, direction)][local] = int(donor)
                rows.append(
                    {
                        "kind": "module_donor",
                        "query_local_position": local,
                        "query_pool_position": int(pool_position),
                        "intervention": node,
                        "direction": direction,
                        "donor_pool_position": int(donor),
                        "driver_change": change,
                        "complement_distance": distance,
                        "module_distance": group_distance,
                    }
                )
    return result, pd.DataFrame(rows)


def _select_real_donors(
    inputs: Any,
    pool_frame: pd.DataFrame,
    config: MechanismConfig,
) -> tuple[dict, pd.DataFrame]:
    frame = pool_frame.copy()
    frame["_edit_type"] = _edit_type(frame)
    observation_ids = frame["observation_id"].astype(str).to_numpy()
    positions_by_id = {value: position for position, value in enumerate(observation_ids)}
    pair_path = config.resolve(config.values["analysis"]["pair_signals"])
    pair_columns = ["cell", "observation_id", "donor_observation_id", "exact_context"]
    pair_frame = pd.read_parquet(pair_path, columns=pair_columns)
    pair_frame = pair_frame.loc[
        pair_frame.cell.astype(str).eq(str(inputs.cell)) & pair_frame.exact_context
    ]
    allowed_partners: dict[int, set[int]] = {}
    for pair in pair_frame.itertuples(index=False):
        first = positions_by_id.get(str(pair.observation_id))
        second = positions_by_id.get(str(pair.donor_observation_id))
        if first is None or second is None:
            continue
        allowed_partners.setdefault(first, set()).add(second)
        allowed_partners.setdefault(second, set()).add(first)
    # The exact-context pair table already enforces condition, dataset, locus,
    # and edit-type equality. The raw target table exposes only the latter two,
    # so those are the local grouping keys and the allowed-pair graph supplies
    # the remaining restrictions.
    grouping = ["target_locus_id", "_edit_type"]
    key_to_positions: dict[tuple[str, ...], np.ndarray] = {}
    for key, subset in frame.groupby(grouping, sort=False, dropna=False):
        key_to_positions[tuple(map(str, key))] = subset.index.to_numpy(dtype=int)
    minimum = float(config.values["perturbation"]["minimum_driver_change"])
    result: dict[tuple[str, str], np.ndarray] = {}
    rows = []
    for node, spec in config.values["perturbation"]["nodes"].items():
        focal = _encoded_index(inputs.encoded_feature_names, str(spec["focal_feature"]))
        orientation = float(spec["orientation"])
        for direction in ["down", "up"]:
            result[(node, direction)] = np.full(len(inputs.query_positions), -1, dtype=np.int32)
        for local, pool_position in enumerate(inputs.query_positions):
            row = frame.iloc[int(pool_position)]
            key = tuple(map(str, [row[column] for column in grouping]))
            candidates = key_to_positions.get(key, np.asarray([], dtype=int))
            candidates = candidates[candidates != int(pool_position)]
            pair_candidates = allowed_partners.get(int(pool_position), set())
            candidates = np.asarray(
                [candidate for candidate in candidates if int(candidate) in pair_candidates],
                dtype=int,
            )
            if not len(candidates):
                continue
            changes = orientation * (
                inputs.pool_x[candidates, focal] - inputs.pool_x[int(pool_position), focal]
            )
            for direction, choose in [("down", np.argmin), ("up", np.argmax)]:
                index = int(choose(changes))
                change = float(changes[index])
                if (direction == "up" and change < minimum) or (
                    direction == "down" and change > -minimum
                ):
                    continue
                donor = int(candidates[index])
                result[(node, direction)][local] = donor
                rows.append(
                    {
                        "kind": "real_same_locus_swap",
                        "query_local_position": local,
                        "query_pool_position": int(pool_position),
                        "intervention": node,
                        "direction": direction,
                        "donor_pool_position": donor,
                        "driver_change": change,
                        "same_locus": True,
                        "same_condition": True,
                        "same_dataset": True,
                        "same_edit_type": True,
                    }
                )
    return result, pd.DataFrame(rows)


def _build_variants(
    inputs: Any,
    pool_frame: pd.DataFrame,
    config: MechanismConfig,
) -> tuple[np.ndarray, list[dict[str, Any]], pd.DataFrame]:
    specs = _variant_specs(config)
    variants = np.repeat(inputs.query_x[:, None, :], len(specs), axis=1).astype(np.float32)
    available = np.ones((len(inputs.query_x), len(specs)), dtype=bool)
    driver_change = np.zeros((len(inputs.query_x), len(specs)), dtype=np.float32)
    donor_position = np.full((len(inputs.query_x), len(specs)), -1, dtype=np.int32)
    module_donors, module_audit = _select_module_donors(inputs, config)
    real_donors, real_audit = _select_real_donors(inputs, pool_frame, config)
    node_specs = config.values["perturbation"]["nodes"]
    clip = float(config.values["perturbation"]["clip_scaled_features"])
    for spec in specs:
        position = int(spec["variant_position"])
        if spec["kind"] in {"baseline", "sham"}:
            continue
        node = str(spec["intervention"])
        node_spec = node_specs[node]
        focal = _encoded_index(inputs.encoded_feature_names, str(node_spec["focal_feature"]))
        orientation = float(node_spec["orientation"])
        if spec["kind"] == "continuous_do":
            before = variants[:, position, focal].copy()
            variants[:, position, focal] = np.clip(
                before + orientation * float(spec["dose"]), -clip, clip
            )
            driver_change[:, position] = orientation * (variants[:, position, focal] - before)
            continue
        donors = (
            module_donors[(node, str(spec["direction"]))]
            if spec["kind"] == "module_donor"
            else real_donors[(node, str(spec["direction"]))]
        )
        valid = donors >= 0
        available[:, position] = valid
        donor_position[:, position] = donors
        if spec["kind"] == "module_donor":
            indices = _module_indices(
                inputs.encoded_feature_names, list(node_spec["module_features"])
            )
            rows = np.flatnonzero(valid)
            for row in rows:
                variants[row, position, indices] = inputs.pool_x[donors[row], indices]
        else:
            rows = np.flatnonzero(valid)
            variants[rows, position, :] = inputs.pool_x[donors[rows], :]
        rows = np.flatnonzero(valid)
        driver_change[rows, position] = orientation * (
            variants[rows, position, focal] - inputs.query_x[rows, focal]
        )
    if not np.isfinite(variants).all():
        raise ValueError("intervention variants contain non-finite values")
    audit = pd.concat([module_audit, real_audit], ignore_index=True)
    metadata_rows = []
    for query_local in range(len(inputs.query_x)):
        for spec in specs:
            position = int(spec["variant_position"])
            donor = int(donor_position[query_local, position])
            metadata_rows.append(
                {
                    **spec,
                    "query_local_position": query_local,
                    "available": bool(available[query_local, position]),
                    "driver_change": float(driver_change[query_local, position]),
                    "donor_pool_position": donor,
                    "donor_observation_id": (str(inputs.pool_ids[donor]) if donor >= 0 else ""),
                    "donor_truth": (
                        float(pool_frame.iloc[donor].editing_efficiency_fraction)
                        if donor >= 0
                        else float("nan")
                    ),
                }
            )
    metadata = pd.DataFrame(metadata_rows)
    metadata["flat_order"] = np.arange(len(metadata), dtype=int)
    metadata = (
        metadata.merge(
            audit,
            on=[
                "query_local_position",
                "intervention",
                "direction",
                "donor_pool_position",
            ],
            how="left",
            suffixes=("", "_audit"),
        )
        .sort_values("flat_order")
        .reset_index(drop=True)
    )
    return variants, specs, metadata


def _scalar_audit(model: Any, inputs: Any, predictions: np.ndarray, count: int) -> pd.DataFrame:
    positions = np.linspace(
        0, len(inputs.query_x) - 1, num=min(count, len(inputs.query_x)), dtype=int
    )
    estimator = model.estimator
    original_fit_mode = estimator.fit_mode
    original_memory_saving_mode = estimator.memory_saving_mode
    rows = []
    try:
        estimator.fit_mode = "fit_preprocessors"
        estimator.memory_saving_mode = True
        for position in positions:
            model.fit(inputs.contexts[int(position)], inputs.context_labels[int(position)])
            scalar = float(model.predict(inputs.query_x[int(position) : int(position) + 1])[0])
            batched = float(predictions[int(position), 0])
            rows.append(
                {
                    "query_local_position": int(position),
                    "observation_id": str(inputs.query_metadata.iloc[int(position)].observation_id),
                    "batched_prediction": batched,
                    "scalar_prediction": scalar,
                    "absolute_drift": abs(batched - scalar),
                }
            )
    finally:
        estimator.fit_mode = original_fit_mode
        estimator.memory_saving_mode = original_memory_saving_mode
    return pd.DataFrame(rows)


def run_cell(
    config_path: str,
    device: str,
    cell: str,
    *,
    force: bool = False,
) -> dict[str, Any]:
    config = MechanismConfig.load(config_path)
    output_root = config.run_root / "cells" / cell
    prediction_path = output_root / "predictions.parquet"
    result_path = output_root / "result.json"
    signature = stable_hash(
        {
            "experiment": config.values["experiment_id"],
            "selection_algorithm": "pair_eligible_driver_contrast_v1",
            "cell": cell,
            "sampling": config.values["sampling"],
            "doses": config.values["perturbation"]["doses"],
            "nodes": config.values["perturbation"]["nodes"],
            "model": config.values["model"],
        }
    )
    if not force and result_path.is_file() and prediction_path.is_file():
        previous = json.loads(result_path.read_text(encoding="utf-8"))
        if previous.get("signature") == signature:
            return previous
    threads = int(config.values["runtime"]["cpu_threads_per_worker"])
    os.environ["OMP_NUM_THREADS"] = str(threads)
    os.environ["MKL_NUM_THREADS"] = str(threads)
    torch.set_num_threads(threads)
    started = time.perf_counter()
    runtime = None
    for attempt in range(30):
        try:
            runtime = UpstreamRuntime.load(config)
            break
        except BlockingIOError:
            if attempt == 29:
                raise
            time.sleep(1.0)
    if runtime is None:
        raise RuntimeError("failed to load the frozen upstream runtime")
    inputs = _pair_eligible_inputs(runtime, cell, config)
    split_seed = int(config.values["upstream"]["split_seed"])
    pool_frame = runtime.data.target(cell, split_seed, "test").reset_index(drop=True)
    variants, specs, variant_metadata = _build_variants(inputs, pool_frame, config)
    model = runtime.new_model(device)
    batch_size = int(config.values["model"]["pair_batch_size"])
    prediction = np.zeros((len(inputs.query_x), len(specs)), dtype=np.float32)
    try:
        for start in range(0, len(inputs.query_x), batch_size):
            stop = min(start + batch_size, len(inputs.query_x))
            result = model.predict_query_sets(
                inputs.contexts[start:stop],
                inputs.context_labels[start:stop],
                variants[start:stop],
                model_seeds=[int(config.values["model"]["model_seed"])] * (stop - start),
            )
            prediction[start:stop] = result.predictions
        scalar = _scalar_audit(
            model,
            inputs,
            prediction,
            int(config.values["model"]["scalar_audit_evenly_spaced"]),
        )
    finally:
        model.release()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    maximum_drift = float(scalar.absolute_drift.max())
    if maximum_drift > float(config.values["model"]["maximum_scalar_drift"]):
        raise RuntimeError(f"scalar audit drift exceeds tolerance: {maximum_drift}")
    baseline_sham_drift = float(np.abs(prediction[:, 0] - prediction[:, 1]).max())
    if baseline_sham_drift > 1.0e-7:
        raise RuntimeError(f"exact sham intervention changed predictions: {baseline_sham_drift}")
    metadata = inputs.query_metadata.reset_index(drop=True).copy()
    metadata["query_local_position"] = np.arange(len(metadata), dtype=int)
    long = (
        variant_metadata.merge(
            metadata, on="query_local_position", validate="many_to_one", sort=False
        )
        .sort_values("flat_order")
        .reset_index(drop=True)
    )
    long["prediction"] = prediction.reshape(-1)
    long = long.drop(columns="flat_order")
    baseline = long.loc[long.kind.eq("baseline"), ["query_local_position", "prediction"]].rename(
        columns={"prediction": "baseline_prediction"}
    )
    long = long.merge(baseline, on="query_local_position", validate="many_to_one")
    long["prediction_effect"] = long.prediction - long.baseline_prediction
    long["observed_change"] = long.donor_truth - long.truth
    output_root.mkdir(parents=True, exist_ok=True)
    atomic_parquet(long, prediction_path)
    atomic_parquet(scalar, output_root / "scalar_audit.parquet")
    result = {
        "format": "xudongran.tfm_intervention.cell.v1",
        "signature": signature,
        "cell": cell,
        "device": device,
        "queries": len(inputs.query_x),
        "variants_per_query": len(specs),
        "logical_predictions": int(prediction.size),
        "available_module_donors": int(long.kind.eq("module_donor").mul(long.available).sum()),
        "available_real_swaps": int(long.kind.eq("real_same_locus_swap").mul(long.available).sum()),
        "maximum_scalar_drift": maximum_drift,
        "baseline_sham_maximum_drift": baseline_sham_drift,
        "elapsed_seconds": time.perf_counter() - started,
        "prediction_path": str(prediction_path),
    }
    atomic_json(result_path, result)
    return result


def audit_scalar_effects(
    config_path: str,
    device: str,
    cell: str,
    *,
    query_count: int = 8,
) -> dict[str, Any]:
    """Recompute every variant as an independent one-row query for audited loci."""
    config = MechanismConfig.load(config_path)
    threads = int(config.values["runtime"]["cpu_threads_per_worker"])
    os.environ["OMP_NUM_THREADS"] = str(threads)
    os.environ["MKL_NUM_THREADS"] = str(threads)
    torch.set_num_threads(threads)
    runtime = None
    for attempt in range(30):
        try:
            runtime = UpstreamRuntime.load(config)
            break
        except BlockingIOError:
            if attempt == 29:
                raise
            time.sleep(1.0)
    if runtime is None:
        raise RuntimeError("failed to load the frozen upstream runtime")
    inputs = _pair_eligible_inputs(runtime, cell, config)
    split_seed = int(config.values["upstream"]["split_seed"])
    pool_frame = runtime.data.target(cell, split_seed, "test").reset_index(drop=True)
    variants, specs, _ = _build_variants(inputs, pool_frame, config)
    prediction_path = config.run_root / "cells" / cell / "predictions.parquet"
    stored = pd.read_parquet(prediction_path)
    baseline = stored.loc[stored.kind.eq("baseline")].sort_values("query_local_position")
    baseline_drift = (baseline.prediction - baseline.reference_prediction).abs()
    largest = (
        baseline.iloc[
            np.argsort(-baseline_drift.to_numpy(float))[: min(query_count // 2, len(baseline))]
        ]
        .query_local_position.astype(int)
        .tolist()
    )
    evenly = np.linspace(
        0, len(inputs.query_x) - 1, num=min(query_count, len(inputs.query_x)), dtype=int
    ).tolist()
    selected = list(dict.fromkeys([*largest, *evenly]))[: min(query_count, len(inputs.query_x))]
    tasks = [(query, variant) for query in selected for variant in range(len(specs))]
    scalar_values = np.empty(len(tasks), dtype=np.float32)
    model = runtime.new_model(device)
    batch_size = int(config.values["model"]["pair_batch_size"])
    try:
        for start in range(0, len(tasks), batch_size):
            stop = min(start + batch_size, len(tasks))
            batch = tasks[start:stop]
            result = model.predict_pairs(
                [inputs.contexts[query] for query, _ in batch],
                [inputs.context_labels[query] for query, _ in batch],
                np.stack([variants[query, variant] for query, variant in batch]),
                model_seeds=[int(config.values["model"]["model_seed"])] * len(batch),
            )
            scalar_values[start:stop] = result.predictions
    finally:
        model.release()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    rows = []
    stored_lookup = stored.set_index(["query_local_position", "variant_position"])
    for (query, variant), scalar_prediction in zip(tasks, scalar_values, strict=True):
        batched = stored_lookup.loc[(query, variant)]
        rows.append(
            {
                "cell": cell,
                "query_local_position": query,
                "variant_position": variant,
                "kind": str(batched.kind),
                "intervention": str(batched.intervention),
                "dose": float(batched.dose),
                "batched_prediction": float(batched.prediction),
                "scalar_prediction": float(scalar_prediction),
            }
        )
    frame = pd.DataFrame(rows)
    scalar_baseline = frame.loc[
        frame.kind.eq("baseline"), ["query_local_position", "scalar_prediction"]
    ].rename(columns={"scalar_prediction": "scalar_baseline"})
    batched_baseline = frame.loc[
        frame.kind.eq("baseline"), ["query_local_position", "batched_prediction"]
    ].rename(columns={"batched_prediction": "batched_baseline"})
    frame = frame.merge(scalar_baseline, on="query_local_position", validate="many_to_one")
    frame = frame.merge(batched_baseline, on="query_local_position", validate="many_to_one")
    frame["scalar_effect"] = frame.scalar_prediction - frame.scalar_baseline
    frame["batched_effect"] = frame.batched_prediction - frame.batched_baseline
    frame["absolute_prediction_drift"] = (frame.scalar_prediction - frame.batched_prediction).abs()
    frame["absolute_effect_drift"] = (frame.scalar_effect - frame.batched_effect).abs()
    output = config.run_root / "cells" / cell / "scalar_effect_audit.parquet"
    atomic_parquet(frame, output)
    result = {
        "format": "xudongran.tfm_intervention.scalar_effect_audit.v1",
        "cell": cell,
        "device": device,
        "queries": len(selected),
        "variants": len(frame),
        "maximum_absolute_prediction_drift": float(frame.absolute_prediction_drift.max()),
        "p95_absolute_prediction_drift": float(frame.absolute_prediction_drift.quantile(0.95)),
        "maximum_absolute_effect_drift": float(frame.absolute_effect_drift.max()),
        "p95_absolute_effect_drift": float(frame.absolute_effect_drift.quantile(0.95)),
        "output": str(output),
    }
    atomic_json(output.with_suffix(".json"), result)
    return result


def correct_scalar_predictions(
    config_path: str,
    device: str,
    cell: str,
    *,
    force: bool = False,
) -> dict[str, Any]:
    """Replace query-set predictions with independent one-query predictions."""
    config = MechanismConfig.load(config_path)
    output_root = config.run_root / "cells" / cell
    output_path = output_root / "predictions_scalar.parquet"
    result_path = output_root / "scalar_result.json"
    if output_path.is_file() and result_path.is_file() and not force:
        return json.loads(result_path.read_text(encoding="utf-8"))
    threads = int(config.values["runtime"]["cpu_threads_per_worker"])
    os.environ["OMP_NUM_THREADS"] = str(threads)
    os.environ["MKL_NUM_THREADS"] = str(threads)
    torch.set_num_threads(threads)
    started = time.perf_counter()
    runtime = None
    for attempt in range(30):
        try:
            runtime = UpstreamRuntime.load(config)
            break
        except BlockingIOError:
            if attempt == 29:
                raise
            time.sleep(1.0)
    if runtime is None:
        raise RuntimeError("failed to load the frozen upstream runtime")
    inputs = _pair_eligible_inputs(runtime, cell, config)
    split_seed = int(config.values["upstream"]["split_seed"])
    pool_frame = runtime.data.target(cell, split_seed, "test").reset_index(drop=True)
    variants, _specs, _ = _build_variants(inputs, pool_frame, config)
    stored = pd.read_parquet(output_root / "predictions.parquet")
    stored = stored.sort_values(["query_local_position", "variant_position"]).reset_index(drop=True)
    task_frame = (
        stored.loc[
            ~stored.kind.eq("sham")
            & (stored.available | stored.kind.isin(["baseline", "continuous_do"])),
            ["query_local_position", "variant_position"],
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    task_frame["task_position"] = np.arange(len(task_frame), dtype=int)
    signature = stable_hash(
        {
            "format": "scalar_independent_pairs_v1",
            "cell": cell,
            "model_seed": config.values["model"]["model_seed"],
            "tasks": task_frame[["query_local_position", "variant_position"]].values.tolist(),
        }
    )
    chunk_root = output_root / "scalar_chunks"
    chunk_root.mkdir(parents=True, exist_ok=True)
    batch_size = int(config.values["model"]["scalar_pair_batch_size"])
    model = runtime.new_model(device)
    chunk_paths = []
    try:
        for start in range(0, len(task_frame), batch_size):
            stop = min(start + batch_size, len(task_frame))
            chunk = task_frame.iloc[start:stop]
            chunk_path = chunk_root / f"chunk_{start:06d}.parquet"
            chunk_meta = chunk_path.with_suffix(".json")
            chunk_signature = stable_hash({"run": signature, "start": start, "stop": stop})
            chunk_paths.append(chunk_path)
            if not force and chunk_path.is_file() and chunk_meta.is_file():
                previous = json.loads(chunk_meta.read_text(encoding="utf-8"))
                if previous.get("signature") == chunk_signature and previous.get("rows") == len(
                    chunk
                ):
                    continue
            queries = chunk.query_local_position.to_numpy(dtype=int)
            variant_positions = chunk.variant_position.to_numpy(dtype=int)
            result = model.predict_pairs(
                [inputs.contexts[position] for position in queries],
                [inputs.context_labels[position] for position in queries],
                np.stack(
                    [
                        variants[query, variant]
                        for query, variant in zip(queries, variant_positions, strict=True)
                    ]
                ),
                model_seeds=[int(config.values["model"]["model_seed"])] * len(chunk),
            )
            values = chunk.copy()
            values["prediction_scalar"] = result.predictions
            atomic_parquet(values, chunk_path)
            atomic_json(
                chunk_meta,
                {"signature": chunk_signature, "rows": len(chunk), "device": device},
            )
    finally:
        model.release()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    scalar = pd.concat([pd.read_parquet(path) for path in chunk_paths], ignore_index=True)
    if len(scalar) != len(task_frame) or scalar.task_position.nunique() != len(task_frame):
        raise RuntimeError("scalar prediction chunks are incomplete")
    corrected = stored.merge(
        scalar[["query_local_position", "variant_position", "prediction_scalar"]],
        on=["query_local_position", "variant_position"],
        how="left",
        validate="one_to_one",
    )
    scalar_baseline = corrected.loc[
        corrected.kind.eq("baseline"), ["query_local_position", "prediction_scalar"]
    ].rename(columns={"prediction_scalar": "scalar_baseline"})
    corrected = corrected.merge(scalar_baseline, on="query_local_position", validate="many_to_one")
    fill_with_baseline = corrected.kind.eq("sham") | ~corrected.available
    corrected.loc[fill_with_baseline, "prediction_scalar"] = corrected.loc[
        fill_with_baseline, "scalar_baseline"
    ]
    if corrected.prediction_scalar.isna().any():
        raise RuntimeError("some scalar intervention predictions are missing")
    corrected["prediction_query_set"] = corrected.prediction
    corrected["prediction"] = corrected.prediction_scalar
    corrected["baseline_prediction"] = corrected.scalar_baseline
    corrected["prediction_effect"] = corrected.prediction - corrected.baseline_prediction
    corrected["prediction_mode"] = "scalar_independent_pairs"
    corrected = corrected.drop(columns=["prediction_scalar", "scalar_baseline"])
    atomic_parquet(corrected, output_path)
    baseline = corrected.loc[corrected.kind.eq("baseline")]
    result = {
        "format": "xudongran.tfm_intervention.scalar_cell.v1",
        "signature": signature,
        "cell": cell,
        "device": device,
        "queries": len(inputs.query_x),
        "scalar_tasks": len(task_frame),
        "physical_forwards": math.ceil(len(task_frame) / batch_size),
        "baseline_reference_maximum_absolute_drift": float(
            (baseline.prediction - baseline.reference_prediction).abs().max()
        ),
        "sham_maximum_absolute_drift": float(
            corrected.loc[corrected.kind.eq("sham"), "prediction_effect"].abs().max()
        ),
        "elapsed_seconds": time.perf_counter() - started,
        "output": str(output_path),
    }
    atomic_json(result_path, result)
    return result


def audit_true_scalar_effects(
    config_path: str,
    device: str,
    cell: str,
    *,
    query_count: int = 4,
) -> dict[str, Any]:
    """Audit pair-batched effects against literal one-context, one-query calls."""
    config = MechanismConfig.load(config_path)
    threads = int(config.values["runtime"]["cpu_threads_per_worker"])
    os.environ["OMP_NUM_THREADS"] = str(threads)
    os.environ["MKL_NUM_THREADS"] = str(threads)
    torch.set_num_threads(threads)
    runtime = None
    for attempt in range(30):
        try:
            runtime = UpstreamRuntime.load(config)
            break
        except BlockingIOError:
            if attempt == 29:
                raise
            time.sleep(1.0)
    if runtime is None:
        raise RuntimeError("failed to load the frozen upstream runtime")
    inputs = _pair_eligible_inputs(runtime, cell, config)
    split_seed = int(config.values["upstream"]["split_seed"])
    pool_frame = runtime.data.target(cell, split_seed, "test").reset_index(drop=True)
    variants, specs, _ = _build_variants(inputs, pool_frame, config)
    stored = pd.read_parquet(config.run_root / "cells" / cell / "predictions_scalar.parquet")
    baseline = stored.loc[stored.kind.eq("baseline")].sort_values("query_local_position")
    drift = (baseline.prediction - baseline.reference_prediction).abs()
    largest = (
        baseline.iloc[np.argsort(-drift.to_numpy(float))[: min(2, query_count, len(baseline))]]
        .query_local_position.astype(int)
        .tolist()
    )
    evenly = np.linspace(
        0, len(inputs.query_x) - 1, num=min(query_count, len(inputs.query_x)), dtype=int
    ).tolist()
    selected = list(dict.fromkeys([*largest, *evenly]))[: min(query_count, len(inputs.query_x))]
    model = runtime.new_model(device)
    estimator = model.estimator
    original_fit_mode = estimator.fit_mode
    original_memory_saving_mode = estimator.memory_saving_mode
    rows = []
    lookup = stored.set_index(["query_local_position", "variant_position"])
    try:
        estimator.fit_mode = "fit_preprocessors"
        estimator.memory_saving_mode = True
        for query in selected:
            model.fit(inputs.contexts[query], inputs.context_labels[query])
            true_values = []
            for variant in range(len(specs)):
                true_values.append(float(model.predict(variants[query, variant : variant + 1])[0]))
            true_baseline = true_values[0]
            pair_baseline = float(lookup.loc[(query, 0)].prediction)
            for variant, true_prediction in enumerate(true_values):
                pair = lookup.loc[(query, variant)]
                rows.append(
                    {
                        "cell": cell,
                        "query_local_position": query,
                        "variant_position": variant,
                        "kind": str(pair.kind),
                        "intervention": str(pair.intervention),
                        "pair_prediction": float(pair.prediction),
                        "true_scalar_prediction": true_prediction,
                        "pair_effect": float(pair.prediction) - pair_baseline,
                        "true_scalar_effect": true_prediction - true_baseline,
                    }
                )
    finally:
        estimator.fit_mode = original_fit_mode
        estimator.memory_saving_mode = original_memory_saving_mode
        model.release()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    frame = pd.DataFrame(rows)
    frame["absolute_prediction_drift"] = (
        frame.pair_prediction - frame.true_scalar_prediction
    ).abs()
    frame["absolute_effect_drift"] = (frame.pair_effect - frame.true_scalar_effect).abs()
    output = config.run_root / "cells" / cell / "true_scalar_effect_audit.parquet"
    atomic_parquet(frame, output)
    result = {
        "format": "xudongran.tfm_intervention.true_scalar_effect_audit.v1",
        "cell": cell,
        "device": device,
        "queries": len(selected),
        "variants": len(frame),
        "maximum_absolute_prediction_drift": float(frame.absolute_prediction_drift.max()),
        "p95_absolute_prediction_drift": float(frame.absolute_prediction_drift.quantile(0.95)),
        "maximum_absolute_effect_drift": float(frame.absolute_effect_drift.max()),
        "p95_absolute_effect_drift": float(frame.absolute_effect_drift.quantile(0.95)),
        "output": str(output),
    }
    atomic_json(output.with_suffix(".json"), result)
    return result


def correct_true_scalar_outliers(
    config_path: str,
    device: str,
    cell: str,
) -> dict[str, Any]:
    """Literal-scalar overrides for contexts flagged by pair-batch baseline drift."""
    config = MechanismConfig.load(config_path)
    output_root = config.run_root / "cells" / cell
    stored = pd.read_parquet(output_root / "predictions_scalar.parquet")
    baseline = stored.loc[stored.kind.eq("baseline")].sort_values("query_local_position")
    threshold = float(config.values["model"]["true_scalar_override_baseline_drift"])
    baseline_drift = (baseline.prediction - baseline.reference_prediction).abs()
    selected = (
        baseline.loc[baseline_drift.gt(threshold), "query_local_position"].astype(int).tolist()
    )
    output = output_root / "true_scalar_overrides.parquet"
    columns = [
        "cell",
        "query_local_position",
        "variant_position",
        "true_scalar_prediction",
        "true_scalar_effect",
    ]
    if not selected:
        atomic_parquet(pd.DataFrame(columns=columns), output)
        result = {
            "format": "xudongran.tfm_intervention.true_scalar_overrides.v1",
            "cell": cell,
            "device": device,
            "queries": 0,
            "variants": 0,
            "selection_threshold": threshold,
            "output": str(output),
        }
        atomic_json(output.with_suffix(".json"), result)
        return result
    threads = int(config.values["runtime"]["cpu_threads_per_worker"])
    os.environ["OMP_NUM_THREADS"] = str(threads)
    os.environ["MKL_NUM_THREADS"] = str(threads)
    torch.set_num_threads(threads)
    runtime = None
    for attempt in range(30):
        try:
            runtime = UpstreamRuntime.load(config)
            break
        except BlockingIOError:
            if attempt == 29:
                raise
            time.sleep(1.0)
    if runtime is None:
        raise RuntimeError("failed to load the frozen upstream runtime")
    inputs = _pair_eligible_inputs(runtime, cell, config)
    split_seed = int(config.values["upstream"]["split_seed"])
    pool_frame = runtime.data.target(cell, split_seed, "test").reset_index(drop=True)
    variants, specs, _ = _build_variants(inputs, pool_frame, config)
    model = runtime.new_model(device)
    estimator = model.estimator
    original_fit_mode = estimator.fit_mode
    original_memory_saving_mode = estimator.memory_saving_mode
    rows = []
    try:
        estimator.fit_mode = "fit_preprocessors"
        estimator.memory_saving_mode = True
        for query in selected:
            model.fit(inputs.contexts[query], inputs.context_labels[query])
            values = [
                float(model.predict(variants[query, variant : variant + 1])[0])
                for variant in range(len(specs))
            ]
            baseline_value = values[0]
            for variant, prediction in enumerate(values):
                rows.append(
                    {
                        "cell": cell,
                        "query_local_position": query,
                        "variant_position": variant,
                        "true_scalar_prediction": prediction,
                        "true_scalar_effect": prediction - baseline_value,
                    }
                )
    finally:
        estimator.fit_mode = original_fit_mode
        estimator.memory_saving_mode = original_memory_saving_mode
        model.release()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    frame = pd.DataFrame(rows, columns=columns)
    atomic_parquet(frame, output)
    result = {
        "format": "xudongran.tfm_intervention.true_scalar_overrides.v1",
        "cell": cell,
        "device": device,
        "queries": len(selected),
        "variants": len(frame),
        "selection_threshold": threshold,
        "maximum_selected_baseline_drift": float(
            baseline_drift.loc[baseline.query_local_position.isin(selected)].max()
        ),
        "output": str(output),
    }
    atomic_json(output.with_suffix(".json"), result)
    return result
