from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pandas as pd
import yaml
from common import resolve_path, stable_key, write_json

PAIR_COLUMNS = [
    "pair_id",
    "cell",
    "group",
    "observation_id",
    "donor_observation_id",
    "repeat",
    "query_edit_type",
    "donor_edit_type",
    "complement_distance",
    "group_distance",
    "neighbor_rank",
    "tfm_original_prediction",
    "tfm_group_swapped_prediction",
    "tfm_delta_original_minus_swapped",
]


def load_group_features(path: Path, groups: Iterable[str]) -> dict[str, list[str]]:
    payload = yaml.safe_load(path.read_text())
    available = payload["groups"]
    missing = sorted(set(groups) - set(available))
    if missing:
        raise KeyError(f"unknown feature groups: {missing}")
    return {group: list(available[group]["features"]) for group in groups}


def select_pairs(
    matched: pd.DataFrame,
    predictions: pd.DataFrame,
    groups: list[str],
    *,
    require_same_edit_type: bool,
    minimum_group_distance: float,
    max_pairs_per_group: int | None = None,
) -> pd.DataFrame:
    baseline = predictions.loc[
        predictions.kind.eq("baseline"), ["observation_id", "prediction"]
    ].drop_duplicates("observation_id")
    baseline = baseline.rename(columns={"prediction": "tfm_original_prediction"})
    singles = predictions.loc[
        predictions.kind.eq("single") & predictions.group_a.isin(groups),
        ["observation_id", "group_a", "repeat", "prediction"],
    ].rename(
        columns={
            "group_a": "group",
            "prediction": "tfm_group_swapped_prediction",
        }
    )

    candidates = matched.loc[matched.group.isin(groups)].copy()
    if require_same_edit_type:
        candidates = candidates.loc[candidates.same_edit_type]
    candidates = candidates.loc[
        ~candidates.same_locus
        & ~candidates.used_test_labels
        & candidates.group_distance.gt(minimum_group_distance)
    ]
    candidates = candidates.merge(
        baseline, on="observation_id", how="inner", validate="many_to_one"
    ).merge(
        singles,
        on=["observation_id", "group", "repeat"],
        how="inner",
        validate="one_to_one",
    )
    candidates = candidates.sort_values(
        [
            "cell",
            "group",
            "observation_id",
            "complement_distance",
            "group_distance",
            "neighbor_rank",
            "repeat",
        ],
        ascending=[True, True, True, True, False, True, True],
    ).drop_duplicates(["cell", "group", "observation_id"], keep="first")

    if max_pairs_per_group is not None:
        candidates["_selection_key"] = candidates.apply(
            lambda row: stable_key(row.cell, row.group, row.observation_id), axis=1
        )
        candidates = (
            candidates.sort_values(["cell", "group", "_selection_key"])
            .groupby(["cell", "group"], sort=False, group_keys=False)
            .head(max_pairs_per_group)
            .drop(columns="_selection_key")
        )

    candidates["pair_id"] = candidates.apply(
        lambda row: (
            "pair_"
            + stable_key(
                row.cell,
                row.group,
                row.observation_id,
                row.donor_observation_id,
                row.repeat,
            )[:24]
        ),
        axis=1,
    )
    candidates["tfm_delta_original_minus_swapped"] = (
        candidates.tfm_original_prediction - candidates.tfm_group_swapped_prediction
    )
    result = candidates[PAIR_COLUMNS].sort_values(["cell", "group", "observation_id"])
    if result.pair_id.duplicated().any():
        raise ValueError("duplicate pair IDs")
    return result.reset_index(drop=True)


def build_pair_dataset(
    config: dict,
    run_root: Path,
    *,
    cells: list[str] | None = None,
    max_pairs_per_cell_group: int | None = None,
) -> tuple[Path, Path]:
    paths = config["paths"]
    sampling = config["sampling"]
    cells = cells or list(sampling["cells"])
    groups = list(sampling["groups"])
    perturbation_root = resolve_path(paths["perturbation_run"]) / "cells"
    feature_groups = load_group_features(resolve_path(paths["feature_groups"]), groups)

    frames = []
    for cell in cells:
        cell_root = perturbation_root / cell
        matched = pd.read_parquet(cell_root / "matched_donors.parquet")
        predictions = pd.read_parquet(cell_root / "predictions.parquet")
        frames.append(
            select_pairs(
                matched,
                predictions,
                groups,
                require_same_edit_type=bool(sampling["require_same_edit_type"]),
                minimum_group_distance=float(sampling["minimum_group_distance"]),
                max_pairs_per_group=max_pairs_per_cell_group,
            )
        )
    pairs = pd.concat(frames, ignore_index=True)

    all_features = sorted({feature for values in feature_groups.values() for feature in values})
    metadata_columns = [
        "observation_id",
        "target_locus_id",
        "design_id",
        "source_study",
        "source_dataset_id",
        "cell_line",
        *all_features,
    ]
    ids = set(pairs.observation_id) | set(pairs.donor_observation_id)
    wide = pd.read_parquet(resolve_path(paths["wide_table"]), columns=metadata_columns)
    wide = wide.loc[wide.observation_id.isin(ids)].drop_duplicates("observation_id")
    missing = ids - set(wide.observation_id)
    if missing:
        raise ValueError(f"{len(missing)} pair observations are absent from the wide table")

    query_meta = wide[
        [
            "observation_id",
            "target_locus_id",
            "design_id",
            "source_study",
            "source_dataset_id",
            "cell_line",
        ]
    ].rename(
        columns={
            "target_locus_id": "query_target_locus_id",
            "design_id": "query_design_id",
            "source_study": "query_source_study",
            "source_dataset_id": "query_source_dataset_id",
            "cell_line": "query_cell_line",
        }
    )
    donor_meta = query_meta.rename(
        columns={
            "observation_id": "donor_observation_id",
            "query_target_locus_id": "donor_target_locus_id",
            "query_design_id": "donor_design_id",
            "query_source_study": "donor_source_study",
            "query_source_dataset_id": "donor_source_dataset_id",
            "query_cell_line": "donor_cell_line",
        }
    )
    pairs = pairs.merge(query_meta, on="observation_id", how="left", validate="many_to_one").merge(
        donor_meta, on="donor_observation_id", how="left", validate="many_to_one"
    )
    if (
        not pairs.cell.eq(pairs.query_cell_line).all()
        or not pairs.cell.eq(pairs.donor_cell_line).all()
    ):
        raise ValueError("pair cell metadata mismatch")

    indexed = wide.set_index("observation_id")
    feature_rows: list[pd.DataFrame] = []
    for group, features in feature_groups.items():
        group_pairs = pairs.loc[
            pairs.group.eq(group), ["pair_id", "observation_id", "donor_observation_id"]
        ]
        if group_pairs.empty:
            continue
        for feature in features:
            query_values = group_pairs.observation_id.map(indexed[feature])
            donor_values = group_pairs.donor_observation_id.map(indexed[feature])
            feature_rows.append(
                pd.DataFrame(
                    {
                        "pair_id": group_pairs.pair_id.to_numpy(),
                        "group": group,
                        "feature": feature,
                        "query_value": query_values.to_numpy(),
                        "donor_value": donor_values.to_numpy(),
                    }
                )
            )
    pair_features = pd.concat(feature_rows, ignore_index=True)
    pair_features["query_numeric"] = pd.to_numeric(pair_features.query_value, errors="coerce")
    pair_features["donor_numeric"] = pd.to_numeric(pair_features.donor_value, errors="coerce")
    pair_features["feature_delta_query_minus_donor"] = (
        pair_features.query_numeric - pair_features.donor_numeric
    )
    pair_features["categorical_changed"] = pair_features.query_value.astype(
        str
    ) != pair_features.donor_value.astype(str)
    # A feature group can mix numeric measurements and categorical bases. Keep
    # a uniform textual representation for provenance while retaining the two
    # dedicated numeric columns above for correlation analysis.
    pair_features["query_value"] = pair_features.query_value.astype("string")
    pair_features["donor_value"] = pair_features.donor_value.astype("string")

    run_root.mkdir(parents=True, exist_ok=True)
    pairs_path = run_root / "pairs.parquet"
    features_path = run_root / "pair_features.parquet"
    pairs.to_parquet(pairs_path, index=False)
    pair_features.to_parquet(features_path, index=False)
    summary = {
        "pairs": len(pairs),
        "unique_queries": int(pairs.observation_id.nunique()),
        "unique_donors": int(pairs.donor_observation_id.nunique()),
        "cells": cells,
        "groups": groups,
        "same_edit_type_fraction": float(pairs.query_edit_type.eq(pairs.donor_edit_type).mean()),
        "same_source_study_fraction": float(
            pairs.query_source_study.eq(pairs.donor_source_study).mean()
        ),
        "counts_by_cell_group": {
            f"{cell}/{group}": int(count)
            for (cell, group), count in pairs.groupby(["cell", "group"]).size().items()
        },
        "interpretation_boundary": (
            "TFM uses a one-group feature replacement; OptiPrime compares the two complete "
            "real sequences. Complement features are matched but not identical."
        ),
    }
    write_json(run_root / "prepare_summary.json", summary)
    return pairs_path, features_path
