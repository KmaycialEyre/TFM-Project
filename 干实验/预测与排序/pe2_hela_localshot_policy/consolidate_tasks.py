"""Consolidate independently-scored RNA tasks and run final QC."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-dir", required=True, action="append", type=Path)
    parser.add_argument("--selected-k", required=True, type=Path)
    parser.add_argument("--validation-metrics", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    return parser.parse_args()


def atomic_json(path: Path, value: object) -> None:
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def main() -> int:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    selected = json.loads(args.selected_k.read_text(encoding="utf-8"))
    selected_k = int(selected["selected_k"])
    manifests = [
        json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        for path in args.task_dir
    ]
    ranked = pd.concat(
        [pd.read_parquet(path / "ranked_candidates.parquet") for path in args.task_dir],
        ignore_index=True,
    )
    audits = pd.concat(
        [pd.read_parquet(path / "retrieval_audit.parquet") for path in args.task_dir],
        ignore_index=True,
    )
    shots = pd.concat(
        [pd.read_parquet(path / "selected_hela_shots.parquet") for path in args.task_dir],
        ignore_index=True,
    )
    requests = pd.concat(
        [pd.read_parquet(path / "requests.parquet") for path in args.task_dir],
        ignore_index=True,
    )
    primers = pd.concat(
        [pd.read_parquet(path / "primers.parquet") for path in args.task_dir],
        ignore_index=True,
    )
    expected_task_rows = sorted(int(value["source_task_row"]) for value in manifests)
    contiguous_task_rows = list(range(1, len(manifests) + 1))
    if expected_task_rows != contiguous_task_rows:
        raise RuntimeError(
            f"expected contiguous task rows {contiguous_task_rows}, "
            f"found {expected_task_rows}"
        )
    if any(int(value["selected_k"]) != selected_k for value in manifests):
        raise RuntimeError("task manifests do not use the selected validation k")
    if ranked["design_id"].isna().any() or ranked["design_id"].duplicated().any():
        raise RuntimeError("consolidated design IDs are missing or duplicated")
    if not np.isfinite(ranked["predicted_efficiency"].to_numpy(dtype=np.float64)).all():
        raise RuntimeError("consolidated scores contain non-finite values")
    if len(audits) != len(ranked):
        raise RuntimeError("retrieval audits do not cover every candidate")
    if not audits["context_budget"].eq(1000).all():
        raise RuntimeError("a task used a context budget other than 1000")
    if audits["query_label_used"].astype(bool).any():
        raise RuntimeError("an external query label was marked as used")
    if not audits["shot_labels_used"].astype(bool).all():
        raise RuntimeError("shot labels were not used by every context")
    if len(shots) != len(ranked) * selected_k:
        raise RuntimeError("selected-shot table has the wrong number of rows")

    ranked = ranked.sort_values(["source_task_row", "rank"], kind="stable")
    task_summary = (
        ranked.groupby("source_task_row", as_index=False)
        .agg(
            candidate_count=("design_id", "size"),
            maximum_predicted_efficiency=("predicted_efficiency", "max"),
            median_predicted_efficiency=("predicted_efficiency", "median"),
            minimum_predicted_efficiency=("predicted_efficiency", "min"),
        )
        .sort_values("source_task_row")
    )
    top10 = ranked.loc[ranked["rank"].le(10)].copy()
    shortlist_parts: list[pd.DataFrame] = []
    for _, part in ranked.groupby("source_task_row", sort=True):
        shortlist_parts.append(part.drop_duplicates("spacer", keep="first").head(3))
    shortlist = pd.concat(shortlist_parts, ignore_index=True)

    ranked.to_parquet(args.output_dir / "ranked_candidates_all.parquet", index=False)
    ranked.to_csv(args.output_dir / "ranked_candidates_all.csv", index=False)
    task_summary.to_csv(args.output_dir / "task_summary.csv", index=False)
    top10.to_csv(args.output_dir / "top10_candidates.csv", index=False)
    shortlist.to_csv(args.output_dir / "shortlist_top3_unique_spacers.csv", index=False)
    audits.to_parquet(args.output_dir / "retrieval_audit_all.parquet", index=False)
    shots.to_parquet(args.output_dir / "selected_hela_shots_all.parquet", index=False)
    requests.to_parquet(args.output_dir / "requests.parquet", index=False)
    primers.to_parquet(args.output_dir / "primers.parquet", index=False)

    validation_metrics = pd.read_csv(args.validation_metrics)
    qc = {
        "format": "xudongran.pe2_hela_localshot_consolidated_qc.v1",
        "passed": True,
        "tasks": len(manifests),
        "candidate_rows": len(ranked),
        "selected_k": selected_k,
        "context_rows_per_candidate": 1000,
        "retrieval_audits": len(audits),
        "selected_shot_rows": len(shots),
        "external_query_labels_used": False,
        "shot_labels_used_for_joint_retrieval": True,
        "target_exclusion": {
            "applied": True,
            "excluded_hela_rows": int(
                sum(value["target_exclusion"]["excluded_hela_rows"] for value in manifests)
            ),
            "excluded_hek293t_rows": int(
                sum(value["target_exclusion"]["excluded_hek293t_rows"] for value in manifests)
            ),
        },
        "requested_pair_batch_size": 56,
        "actual_pair_batch_sizes": {
            str(value["source_task_row"]): value["tabpfn"]["actual_batch_sizes"]
            for value in manifests
        },
        "gpu_peak_reserved_bytes": {
            str(value["source_task_row"]): value["tabpfn"][
                "peak_memory_reserved_bytes"
            ]
            for value in manifests
        },
        "validation_metrics": validation_metrics.to_dict("records"),
    }
    atomic_json(args.output_dir / "qc.json", qc)
    print(json.dumps(qc, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
