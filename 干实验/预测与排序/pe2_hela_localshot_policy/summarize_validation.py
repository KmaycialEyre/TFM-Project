"""Consolidate HeLa validation shards, verify retrieval invariants, and choose k."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

from localshot_policy import LocalShotPolicyConfig, policy_signature, retrieval_quotas


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets-dir", required=True, type=Path)
    parser.add_argument("--shard-dir", required=True, action="append", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    return parser.parse_args()


def atomic_json(path: Path, value: object) -> None:
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def scalar_correlation(function, left: np.ndarray, right: np.ndarray) -> float:
    value = function(left, right).statistic
    return float(value) if np.isfinite(value) else float("nan")


def main() -> int:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    config = LocalShotPolicyConfig()
    hela_meta = pd.read_parquet(args.assets_dir / "hela_meta.parquet")
    hela_loci = hela_meta["target_locus_id"].astype(str).to_numpy()
    expected_queries = len(hela_meta)
    locus_rows = hela_meta.groupby("target_locus_id", sort=False).size().to_dict()
    source_meta = pd.read_parquet(args.assets_dir / "source_meta.parquet")
    source_locus_rows = source_meta.groupby("target_locus_id", sort=False).size().to_dict()

    predictions = pd.concat(
        [pd.read_parquet(path / "predictions.parquet") for path in args.shard_dir],
        ignore_index=True,
    )
    audits = pd.concat(
        [pd.read_parquet(path / "retrieval_audit.parquet") for path in args.shard_dir],
        ignore_index=True,
    )
    manifests = [
        json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        for path in args.shard_dir
    ]
    if any(value["policy_signature"] != policy_signature(config) for value in manifests):
        raise ValueError("validation shard policy signatures differ")
    k_values = sorted(predictions["k"].astype(int).unique().tolist())
    expected_pairs = expected_queries * len(k_values)
    if len(predictions) != expected_pairs or len(audits) != expected_pairs:
        raise RuntimeError("validation shards do not cover every query/k pair")
    if predictions.duplicated(["query_index", "k"]).any():
        raise RuntimeError("validation predictions contain duplicate query/k pairs")
    for k in k_values:
        observed = np.sort(
            predictions.loc[predictions["k"].eq(k), "query_index"].to_numpy(dtype=np.int64)
        )
        if not np.array_equal(observed, np.arange(expected_queries, dtype=np.int64)):
            raise RuntimeError(f"k={k} does not cover all HeLa validation queries")

    invariant_errors: list[str] = []
    for k in k_values:
        quota = retrieval_quotas(k, config)
        part = audits.loc[audits["k"].eq(k)]
        expected_columns = {
            "hela_shot_rows": quota.hela_shots,
            "source_retrieval_rows": quota.source_total,
            "source_floor_rows": quota.source_floor,
            "source_query_feature_rows": quota.source_query,
            "source_shot_joint_xy_rows": quota.source_shot_xy,
            "context_budget": quota.context,
        }
        for column, expected in expected_columns.items():
            if not part[column].eq(expected).all():
                invariant_errors.append(f"k={k}: {column} != {expected}")
        if part["query_label_used"].astype(bool).any():
            invariant_errors.append(f"k={k}: query label was marked as used")
        if not part["shot_labels_used"].astype(bool).all():
            invariant_errors.append(f"k={k}: shot labels were not marked as used")
    # Independently verify every stored shot index is from another locus and
    # that the forbidden-row counts agree with the source tables.
    for row in audits.itertuples(index=False):
        query_index = int(row.query_index)
        locus = str(row.target_locus_id)
        shots = np.asarray(json.loads(row.shot_indices_json), dtype=np.int64)
        if len(shots) != int(row.k):
            invariant_errors.append(f"query={query_index},k={row.k}: wrong shot count")
            break
        if np.any(hela_loci[shots] == locus):
            invariant_errors.append(f"query={query_index},k={row.k}: same-locus HeLa shot")
            break
        if int(row.forbidden_hela_rows) != int(locus_rows[locus]):
            invariant_errors.append(f"query={query_index},k={row.k}: HeLa exclusion mismatch")
            break
        if int(row.forbidden_source_rows) != int(source_locus_rows.get(locus, 0)):
            invariant_errors.append(f"query={query_index},k={row.k}: source exclusion mismatch")
            break
    if invariant_errors:
        raise RuntimeError("; ".join(invariant_errors[:10]))

    metrics: list[dict[str, float | int]] = []
    for k in k_values:
        part = predictions.loc[predictions["k"].eq(k)].copy()
        truth = part["y_true"].to_numpy(dtype=np.float64)
        score = part["prediction"].to_numpy(dtype=np.float64)
        locus_mean = part.groupby("target_locus_id", as_index=False)[
            ["y_true", "prediction"]
        ].mean()
        error = score - truth
        metrics.append(
            {
                "k": int(k),
                "rows": len(part),
                "loci": part["target_locus_id"].nunique(),
                "spearman": scalar_correlation(spearmanr, truth, score),
                "kendall_tau": scalar_correlation(kendalltau, truth, score),
                "locus_mean_spearman": scalar_correlation(
                    spearmanr,
                    locus_mean["y_true"].to_numpy(dtype=np.float64),
                    locus_mean["prediction"].to_numpy(dtype=np.float64),
                ),
                "mae": float(np.mean(np.abs(error))),
                "rmse": float(np.sqrt(np.mean(np.square(error)))),
                "prediction_min": float(np.min(score)),
                "prediction_max": float(np.max(score)),
            }
        )
    metrics_frame = pd.DataFrame(metrics).sort_values("k").reset_index(drop=True)
    ranked = metrics_frame.sort_values(
        ["spearman", "locus_mean_spearman", "mae", "k"],
        ascending=[False, False, True, True],
        kind="stable",
    ).reset_index(drop=True)
    selected_k = int(ranked.iloc[0]["k"])

    predictions = predictions.sort_values(["k", "query_index"], kind="stable")
    audits = audits.sort_values(["k", "query_index"], kind="stable")
    predictions.to_parquet(
        args.output_dir / "validation_predictions_all.parquet", index=False
    )
    audits.to_parquet(args.output_dir / "retrieval_audit_all.parquet", index=False)
    metrics_frame.to_csv(args.output_dir / "k_metrics.csv", index=False)
    atomic_json(
        args.output_dir / "selected_k.json",
        {
            "format": "xudongran.pe2_hela_localshot_k_selection.v1",
            "selected_k": selected_k,
            "primary_metric": "row-level Spearman correlation",
            "tie_breakers": [
                "locus-mean Spearman correlation",
                "lower MAE",
                "smaller k",
            ],
            "validation": "leave-one-target-locus-out over all HeLa rows",
            "query_labels_used_for_retrieval": False,
            "same_locus_excluded_from_hela_and_hek293t": True,
            "policy_signature": policy_signature(config),
            "selected_metrics": ranked.iloc[0].to_dict(),
            "all_metrics": metrics,
        },
    )
    qc = {
        "format": "xudongran.pe2_hela_localshot_validation_qc.v1",
        "passed": True,
        "queries": expected_queries,
        "query_loci": int(hela_meta["target_locus_id"].nunique()),
        "k_levels": k_values,
        "query_k_pairs": expected_pairs,
        "retrieval_invariant_errors": [],
        "same_locus_hela_shots": 0,
        "same_locus_hek293t_rows": 0,
        "query_labels_used_for_retrieval": False,
        "shot_labels_used_for_joint_retrieval": True,
        "maximum_neighbor_ranks": {
            column: int(audits[column].max())
            for column in [
                "hela_shot_maximum_neighbor_rank",
                "query_maximum_neighbor_rank",
                "shot_maximum_neighbor_rank",
            ]
        },
    }
    atomic_json(args.output_dir / "qc.json", qc)
    print(json.dumps({"selected_k": selected_k, "metrics": metrics}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
