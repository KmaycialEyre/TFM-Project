"""Recompute paired metrics from saved predictions and measured labels."""
from __future__ import annotations
import numpy as np
import pandas as pd
from official_reference.common import LABEL, ROW_ID, OfficialReferenceConfig, load_test_manifest
from pipeline.metrics import regression_metrics

def load_policy_predictions(config: OfficialReferenceConfig) -> pd.DataFrame:
    """Load the completed seed-specific prism baseline with strict path checks."""

    root = config.path(config.data["policy_prediction_root"])
    frames: list[pd.DataFrame] = []
    for path in sorted(root.glob("*/seed_*/predictions.parquet")):
        cell = path.parent.parent.name
        seed = int(path.parent.name.removeprefix("seed_"))
        frame = pd.read_parquet(path, columns=[ROW_ID, "prediction"]).rename(
            columns={"prediction": "policy_prediction"}
        )
        frame["cell"] = cell
        frame["seed"] = seed
        frames.append(frame)
    result = pd.concat(frames, ignore_index=True)
    expected = len(config.data["target_cells"]) * len(config.data["split_seeds"])
    if len(frames) != expected:
        raise FileNotFoundError(f"expected {expected} prism files under {root}, found {len(frames)}")
    if result.duplicated(["cell", "seed", ROW_ID]).any():
        raise ValueError("prism predictions contain duplicate observation IDs")
    return result

def paired_metrics(
    config: OfficialReferenceConfig,
    predictions: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compare every clean checkpoint with prism on identical rows."""

    required = {
        ROW_ID,
        "cell_line",
        "reference",
        "checkpoint_id",
        "prediction",
        "strictly_clean",
        "clean_reason",
    }
    missing = required.difference(predictions.columns)
    if missing:
        raise KeyError(f"comparison predictions are missing columns: {sorted(missing)}")
    clean = predictions.loc[predictions["strictly_clean"]].copy()
    if clean.duplicated(["checkpoint_id", ROW_ID]).any():
        raise ValueError("a checkpoint has duplicate clean predictions for one observation")

    manifest = load_test_manifest(config)
    policy = load_policy_predictions(config)
    joined = manifest.merge(
        clean,
        how="inner",
        left_on=[ROW_ID, "cell"],
        right_on=[ROW_ID, "cell_line"],
        validate="many_to_many",
    ).merge(policy, on=[ROW_ID, "cell", "seed"], how="left", validate="many_to_one")
    if joined["policy_prediction"].isna().any():
        raise ValueError("prism lacks predictions for clean paired rows")

    rows: list[dict[str, object]] = []
    grouping = ["reference", "checkpoint_id", "cell", "seed"]
    for keys, group in joined.groupby(grouping, sort=True):
        official = regression_metrics(
            group[LABEL].to_numpy(dtype=np.float64),
            group["prediction"].to_numpy(dtype=np.float64),
        )
        policy_metrics = regression_metrics(
            group[LABEL].to_numpy(dtype=np.float64),
            group["policy_prediction"].to_numpy(dtype=np.float64),
        )
        rows.append(
            {
                **dict(zip(grouping, keys)),
                "n": len(group),
                "clean_reason": "+".join(sorted(group["clean_reason"].unique())),
                "official_spearman": official["spearman"],
                "policy_spearman": policy_metrics["spearman"],
                "official_minus_policy": official["spearman"] - policy_metrics["spearman"],
                "official_pearson": official["pearson"],
                "policy_pearson": policy_metrics["pearson"],
                "official_mae": official["mae"],
                "policy_mae": policy_metrics["mae"],
            }
        )
    per_run = pd.DataFrame(rows).sort_values(grouping).reset_index(drop=True)
    per_cell = (
        per_run.groupby(["reference", "checkpoint_id", "cell"], as_index=False)
        .agg(
            seeds=("seed", "nunique"),
            n_mean=("n", "mean"),
            official_spearman=("official_spearman", "mean"),
            policy_spearman=("policy_spearman", "mean"),
            official_minus_policy=("official_minus_policy", "mean"),
            official_pearson=("official_pearson", "mean"),
            policy_pearson=("policy_pearson", "mean"),
            clean_reason=("clean_reason", "first"),
        )
        .sort_values(["reference", "checkpoint_id", "cell"])
        .reset_index(drop=True)
    )
    per_weight = (
        per_cell.groupby(["reference", "checkpoint_id"], as_index=False)
        .agg(
            cells=("cell", "nunique"),
            seeds=("seeds", "min"),
            n_per_run_mean=("n_mean", "mean"),
            official_spearman_macro=("official_spearman", "mean"),
            policy_spearman_macro=("policy_spearman", "mean"),
            official_minus_policy=("official_minus_policy", "mean"),
            official_pearson_macro=("official_pearson", "mean"),
            policy_pearson_macro=("policy_pearson", "mean"),
            clean_reason=("clean_reason", "first"),
        )
        .sort_values(["reference", "checkpoint_id"])
        .reset_index(drop=True)
    )
    return per_run, per_cell, per_weight
