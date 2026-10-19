from __future__ import annotations

from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from utils import resolve_path, stable_hash, write_json

METADATA_COLUMNS = [
    "observation_id",
    "cell_line",
    "target_locus_id",
    "condition_id",
    "source_study",
    "source_dataset_id",
    "editing_efficiency_fraction",
    "edit_type_substitution",
    "edit_type_insertion",
    "edit_type_deletion",
]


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


def _load_groups(path: Path, selected: list[str]) -> dict[str, list[str]]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))["groups"]
    missing = sorted(set(selected) - set(payload))
    if missing:
        raise KeyError(f"unknown feature groups: {missing}")
    return {name: list(payload[name]["features"]) for name in selected}


def _load_tfm_predictions(root: Path, cell: str, seeds: list[int]) -> pd.DataFrame:
    frames = []
    for seed in seeds:
        path = root / cell / f"seed_{seed}" / "predictions.parquet"
        if not path.is_file():
            raise FileNotFoundError(path)
        frame = pd.read_parquet(path, columns=["observation_id", "prediction"])
        frame = frame.rename(columns={"prediction": f"tfm_seed_{seed}"})
        if frame.observation_id.duplicated().any():
            raise ValueError(f"duplicate TFM predictions: {cell}/{seed}")
        frames.append(frame)
    merged = frames[0]
    for frame in frames[1:]:
        merged = merged.merge(frame, on="observation_id", how="outer", validate="one_to_one")
    seed_columns = [f"tfm_seed_{seed}" for seed in seeds]
    merged["tfm_prediction_mean"] = merged[seed_columns].mean(axis=1)
    merged["tfm_prediction_std"] = merged[seed_columns].std(axis=1).fillna(0.0)
    merged["tfm_prediction_count"] = merged[seed_columns].notna().sum(axis=1)
    return merged


def _scaled_features(frame: pd.DataFrame, features: list[str]) -> np.ndarray:
    columns = []
    for feature in features:
        values = frame[feature]
        numeric = pd.to_numeric(values, errors="coerce")
        if numeric.notna().sum() == values.notna().sum():
            numeric = numeric.astype(float)
            median = float(numeric.median())
            q25, q75 = numeric.quantile([0.25, 0.75])
            scale = float(q75 - q25)
            if not np.isfinite(scale) or scale <= 1.0e-12:
                scale = float(numeric.std())
            if not np.isfinite(scale) or scale <= 1.0e-12:
                scale = 1.0
            columns.append(((numeric - median) / scale).to_numpy(dtype=np.float32))
        else:
            codes, _ = pd.factorize(values.astype("string").fillna("<NA>"), sort=True)
            columns.append(codes.astype(np.float32))
    return np.column_stack(columns)


def _pair_rows(
    frame: pd.DataFrame,
    matrix: np.ndarray,
    groups: dict[str, list[str]],
    all_features: list[str],
    seeds: list[int],
    minimum_common_seeds: int,
    split_salt: str,
) -> pd.DataFrame:
    feature_index = {name: index for index, name in enumerate(all_features)}
    group_indices = {
        group: np.asarray([feature_index[name] for name in features], dtype=int)
        for group, features in groups.items()
    }
    all_indices = np.arange(len(all_features), dtype=int)
    seed_columns = [f"tfm_seed_{seed}" for seed in seeds]
    rows: list[dict[str, Any]] = []
    grouping = [
        "cell_line",
        "target_locus_id",
        "condition_id",
        "source_dataset_id",
        "edit_type",
    ]
    for keys, subset in frame.groupby(grouping, sort=True, dropna=False):
        if len(subset) < 2:
            continue
        for left_index, right_index in combinations(subset.index.to_numpy(dtype=int), 2):
            left = frame.loc[left_index]
            right = frame.loc[right_index]
            left_id, right_id = str(left.observation_id), str(right.observation_id)
            if right_id < left_id:
                left_index, right_index = right_index, left_index
                left, right = right, left
                left_id, right_id = right_id, left_id
            left_seed = left[seed_columns].to_numpy(dtype=float)
            right_seed = right[seed_columns].to_numpy(dtype=float)
            common = np.isfinite(left_seed) & np.isfinite(right_seed)
            if int(common.sum()) < int(minimum_common_seeds):
                continue
            tfm_differences = left_seed[common] - right_seed[common]
            delta = matrix[left_index] - matrix[right_index]
            squared = delta**2
            row: dict[str, Any] = {
                "pair_id": "same_locus_" + stable_hash(left_id, right_id)[:24],
                "cell": str(keys[0]),
                "target_locus_id": str(keys[1]),
                "condition_id": str(keys[2]),
                "source_dataset_id": str(keys[3]),
                "edit_type": str(keys[4]),
                "observation_id": left_id,
                "donor_observation_id": right_id,
                "tfm_delta": float(tfm_differences.mean()),
                "tfm_delta_std": float(tfm_differences.std(ddof=1)) if common.sum() > 1 else 0.0,
                "common_seed_count": int(common.sum()),
                "observed_delta": float(
                    left.editing_efficiency_fraction - right.editing_efficiency_fraction
                ),
                "first_observed_efficiency": float(left.editing_efficiency_fraction),
                "second_observed_efficiency": float(right.editing_efficiency_fraction),
                "split": (
                    "discovery"
                    if int(stable_hash(split_salt, keys[1])[:8], 16) % 2 == 0
                    else "validation"
                ),
            }
            for group, indices in group_indices.items():
                complement = np.setdiff1d(all_indices, indices, assume_unique=True)
                group_distance = float(np.sqrt(squared[indices].mean()))
                complement_distance = float(np.sqrt(squared[complement].mean()))
                specificity = group_distance / (group_distance + complement_distance + 1.0e-12)
                row[f"distance_{group}"] = group_distance
                row[f"specificity_{group}"] = specificity
                row[f"selection_score_{group}"] = group_distance / (1.0 + complement_distance)
            rows.append(row)
    if not rows:
        raise ValueError("no same-locus pairs satisfy the common-seed requirement")
    return pd.DataFrame(rows)


def _mark_selections(pairs: pd.DataFrame, groups: list[str]) -> pd.DataFrame:
    result = pairs.copy()
    unit = ["cell", "target_locus_id", "condition_id", "source_dataset_id", "edit_type"]
    result["screening_selected"] = False
    screening = (
        result.assign(_score=result.tfm_delta.abs())
        .sort_values([*unit, "_score", "pair_id"], ascending=[True] * len(unit) + [False, True])
        .groupby(unit, sort=False, group_keys=False)
        .head(1)
        .index
    )
    result.loc[screening, "screening_selected"] = True
    for group in groups:
        column = f"selected_{group}"
        result[column] = False
        score = f"selection_score_{group}"
        chosen = (
            result.loc[result[f"distance_{group}"].gt(0)]
            .sort_values([*unit, score, "pair_id"], ascending=[True] * len(unit) + [False, True])
            .groupby(unit, sort=False, group_keys=False)
            .head(1)
            .index
        )
        result.loc[chosen, column] = True
    distance_columns = [f"distance_{group}" for group in groups]
    result["dominant_group"] = (
        result[distance_columns].idxmax(axis=1).str.removeprefix("distance_")
    )
    return result.sort_values(["cell", "target_locus_id", "pair_id"]).reset_index(drop=True)


def build_pairs(config: dict, run_root: Path) -> Path:
    sampling = config["sampling"]
    cells = list(map(str, sampling["cells"]))
    seeds = list(map(int, sampling["seeds"]))
    selected_groups = list(map(str, sampling["groups"]))
    groups = _load_groups(resolve_path(config["paths"]["feature_groups"]), selected_groups)
    all_features = sorted({feature for values in groups.values() for feature in values})
    wide = pd.read_parquet(
        resolve_path(config["paths"]["wide_table"]),
        columns=list(dict.fromkeys([*METADATA_COLUMNS, *all_features])),
    )
    wide = wide.loc[
        wide.cell_line.isin(cells) & wide.editing_efficiency_fraction.notna()
    ].copy()
    prediction_root = resolve_path(config["paths"]["tfm_prediction_root"])
    cell_pairs = []
    cell_summary = {}
    for cell in cells:
        predictions = _load_tfm_predictions(prediction_root, cell, seeds)
        frame = wide.loc[wide.cell_line.eq(cell)].merge(
            predictions, on="observation_id", how="inner", validate="one_to_one"
        )
        frame["edit_type"] = _edit_type(frame)
        frame = frame.reset_index(drop=True)
        matrix = _scaled_features(frame, all_features)
        pairs = _pair_rows(
            frame,
            matrix,
            groups,
            all_features,
            seeds,
            int(sampling["minimum_common_seeds"]),
            str(sampling["split_salt"]),
        )
        cell_pairs.append(pairs)
        cell_summary[cell] = {
            "eligible_observations": len(frame),
            "pairs": len(pairs),
            "loci": int(pairs.target_locus_id.nunique()),
        }
    pairs = _mark_selections(pd.concat(cell_pairs, ignore_index=True), selected_groups)
    if pairs.pair_id.duplicated().any():
        raise ValueError("pair IDs are not unique")
    run_root.mkdir(parents=True, exist_ok=True)
    path = run_root / "same_locus_pairs.parquet"
    pairs.to_parquet(path, index=False)
    pairs.to_csv(run_root / "same_locus_pairs.csv", index=False)
    write_json(
        run_root / "pairing_summary.json",
        {
            "format": "team.same_locus_signal_pairs.v1",
            "pairs": len(pairs),
            "unique_observations": int(
                len(set(pairs.observation_id) | set(pairs.donor_observation_id))
            ),
            "screening_pairs": int(pairs.screening_selected.sum()),
            "split_counts": {
                str(key): int(value) for key, value in pairs.split.value_counts().items()
            },
            "cells": cell_summary,
            "pair_contract": (
                "Same cell, condition, source dataset, edit type, and target locus; "
                "TFM differences use only seeds where both observations were held-out tests."
            ),
        },
    )
    return path
