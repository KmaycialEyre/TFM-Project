"""Compare corrected OptiPrime predictions with PolicyContext on exact test rows."""

from __future__ import annotations

import argparse
import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path("/home/z/Projects/TFM-Project")
EVAL = ROOT / "workspace/xudongran/experiments/optiprime_eval"
EXP = ROOT / "workspace/xudongran/experiments/hek293t_cross_cell_adaptation"
WIDE = ROOT / "workspace/xudongran/data/prime_editing_training_wide_v1.1.parquet"

CELLS = [
    "A549",
    "HCT116",
    "HeLa",
    "HepG2",
    "K562",
    "K562-MLH1dn",
    "MDA-MB-231",
    "NIH3T3",
    "mouse_hepatocyte_in_vivo",
]

PROTOCOL_DEFINITIONS = {
    "strict_held_out": (
        "DeepPrime rows marked Test in the source study; these are the defensible "
        "released-model held-out evaluation rows."
    ),
    "training_source_overlap": (
        "DeepPrime Train rows that overlap a data source used to train OptiPrime."
    ),
    "nested_cv_unresolved": (
        "PRIDICT2 Library-Diverse rows. OptiPrime used nested cross-validation, but "
        "the released checkpoints do not expose the exact row-to-fold mapping."
    ),
    "arrayed_source_overlap_unknown": (
        "PRIDICT2 arrayed-validation rows whose relationship to the released "
        "OptiPrime checkpoints is not documented precisely enough for a strict claim."
    ),
    "all_rows_descriptive": (
        "All frozen test rows, reported descriptively and not called leakage-free."
    ),
}


def evaluation_protocol(source_study: str, source_dataset_id: str, upstream_split: str) -> str:
    """Classify one row using source-level evidence, not its cell-line name."""
    if source_study == "DeepPrime":
        return "strict_held_out" if upstream_split == "Test" else "training_source_overlap"
    if source_study == "PRIDICT2":
        if source_dataset_id == "PRIDICT2_Library_Diverse":
            return "nested_cv_unresolved"
        if source_dataset_id == "PRIDICT2_Arrayed_PE":
            return "arrayed_source_overlap_unknown"
    raise ValueError(
        "unclassified evaluation row: "
        f"source_study={source_study!r}, source_dataset_id={source_dataset_id!r}, "
        f"upstream_split={upstream_split!r}"
    )


def metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float | int]:
    if len(y_true) < 2:
        rho = math.nan
    else:
        rho = float(spearmanr(y_true, y_pred).statistic)
    return {
        "spearman": rho,
        "mae": float(np.mean(np.abs(y_true - y_pred))),
        "n": len(y_true),
    }


def metric_record(frame: pd.DataFrame, cell: str, seed: int, protocol: str) -> dict[str, Any]:
    y = frame["editing_efficiency_fraction"].to_numpy(dtype=float)
    op = metrics(y, frame["optiprime_pred"].to_numpy(dtype=float))
    policy = metrics(y, frame["prediction"].to_numpy(dtype=float))
    return {
        "cell": cell,
        "seed": seed,
        "protocol": protocol,
        "optiprime_spearman": op["spearman"],
        "policy_spearman": policy["spearman"],
        "optiprime_mae": op["mae"],
        "policy_mae": policy["mae"],
        "n": op["n"],
    }


def json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [json_safe(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return None if not math.isfinite(float(value)) else float(value)
    return value


def macro_summary(metrics_df: pd.DataFrame, protocol: str) -> dict[str, Any] | None:
    subset = metrics_df[metrics_df.protocol == protocol]
    if subset.empty:
        return None
    per_cell = (
        subset.groupby("cell", as_index=False)
        .agg(
            optiprime_spearman=("optiprime_spearman", "mean"),
            policy_spearman=("policy_spearman", "mean"),
            optiprime_mae=("optiprime_mae", "mean"),
            policy_mae=("policy_mae", "mean"),
            mean_rows_per_seed=("n", "mean"),
            completed_seeds=("seed", "nunique"),
        )
    )
    return {
        "optiprime_spearman": float(per_cell.optiprime_spearman.mean()),
        "policy_spearman": float(per_cell.policy_spearman.mean()),
        "optiprime_mae": float(per_cell.optiprime_mae.mean()),
        "policy_mae": float(per_cell.policy_mae.mean()),
        "cells": sorted(per_cell.cell.tolist()),
        "cell_count": len(per_cell),
        "cell_seed_evaluations": len(subset),
        "mean_rows_per_cell_seed": float(subset.n.mean()),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--seeds", nargs="+", type=int, required=True)
    parser.add_argument("--result-name", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_dir = args.run_dir.resolve()
    result_dir = run_dir / "results" / args.result_name
    result_dir.mkdir(parents=True, exist_ok=True)

    wide = pd.read_parquet(
        WIDE,
        columns=[
            "observation_id",
            "editing_efficiency_fraction",
            "source_study",
            "source_dataset_id",
            "upstream_split",
            "upstream_fold",
            "upstream_model",
        ],
    )
    if not wide.observation_id.is_unique:
        raise ValueError("wide table has duplicate observation_id")

    prediction_frames: list[pd.DataFrame] = []
    metric_rows: list[dict[str, Any]] = []
    missing_tasks: list[str] = []

    for seed in args.seeds:
        for cell in CELLS:
            op_path = run_dir / "outputs" / cell / f"seed_{seed}.csv"
            input_path = run_dir / "inputs" / cell / f"seed_{seed}" / "input.csv"
            policy_path = (
                EXP
                / "runs/formal_v1/predictions/tabpfn3_policy_per_query_ctx1000"
                / cell
                / f"seed_{seed}/predictions.parquet"
            )
            if not op_path.exists() or not policy_path.exists() or not input_path.exists():
                missing_tasks.append(f"{cell}/seed_{seed}")
                continue

            op = pd.read_csv(op_path)
            policy = pd.read_parquet(policy_path)[["observation_id", "prediction"]]
            input_meta = pd.read_csv(
                input_path,
                usecols=[
                    "observation_id",
                    "context_mapping_status",
                    "group",
                    "scaffold_name",
                    "cas9_type",
                    "pe_type",
                    "motif",
                    "time",
                ],
            )
            if not op.observation_id.is_unique:
                raise ValueError(f"duplicate OptiPrime IDs in {op_path}")

            merged = op.merge(policy, on="observation_id", how="inner", validate="one_to_one")
            merged = merged.merge(wide, on="observation_id", how="left", validate="one_to_one")
            merged = merged.merge(
                input_meta, on="observation_id", how="left", validate="one_to_one"
            )
            if len(merged) != len(op):
                raise ValueError(
                    f"row mismatch for {cell}/seed_{seed}: predictions={len(op)}, merged={len(merged)}"
                )
            required = ["editing_efficiency_fraction", "source_study", "source_dataset_id"]
            if not merged[required].notna().all().all():
                raise ValueError(f"missing labels/provenance for {cell}/seed_{seed}")

            merged["cell"] = cell
            merged["seed"] = seed
            merged["evaluation_protocol"] = merged.apply(
                lambda row: evaluation_protocol(
                    row.source_study, row.source_dataset_id, row.upstream_split
                ),
                axis=1,
            )
            prediction_frames.append(merged)

            metric_rows.append(metric_record(merged, cell, seed, "all_rows_descriptive"))
            for protocol, protocol_frame in merged.groupby("evaluation_protocol"):
                metric_rows.append(metric_record(protocol_frame, cell, seed, protocol))

    if not prediction_frames:
        raise RuntimeError("no completed prediction tasks found")

    predictions = pd.concat(prediction_frames, ignore_index=True)
    metrics_df = pd.DataFrame(metric_rows).sort_values(["protocol", "cell", "seed"])
    predictions.to_parquet(result_dir / "comparison_rows.parquet", index=False)
    metrics_df.to_csv(result_dir / "metrics_by_cell_seed.csv", index=False)

    per_cell = (
        metrics_df.groupby(["protocol", "cell"], as_index=False)
        .agg(
            optiprime_spearman=("optiprime_spearman", "mean"),
            policy_spearman=("policy_spearman", "mean"),
            optiprime_mae=("optiprime_mae", "mean"),
            policy_mae=("policy_mae", "mean"),
            mean_rows_per_seed=("n", "mean"),
            completed_seeds=("seed", "nunique"),
        )
        .sort_values(["protocol", "cell"])
    )
    per_cell.to_csv(result_dir / "metrics_by_protocol_cell.csv", index=False)

    protocol_macro = {
        protocol: macro_summary(metrics_df, protocol) for protocol in PROTOCOL_DEFINITIONS
    }
    summary = json_safe(
        {
            "created_at_utc": datetime.now(UTC).isoformat(),
            "run_dir": str(run_dir),
            "seeds": sorted(args.seeds),
            "completed_tasks": len(prediction_frames),
            "missing_tasks": missing_tasks,
            "protocol_definitions": PROTOCOL_DEFINITIONS,
            "protocol_macro": protocol_macro,
            "per_cell": per_cell.to_dict(orient="records"),
        }
    )
    summary_text = json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False)
    (result_dir / "summary.json").write_text(summary_text + "\n")
    (run_dir / "results" / "latest_summary.json").write_text(summary_text + "\n")
    print(summary_text)
    print(f"wrote incremental results to {result_dir}")


if __name__ == "__main__":
    main()
