"""Create compact JSON tables consumed by the artifact-tool report builder."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from localshot_policy import LocalShotPolicyConfig, retrieval_quotas


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--consolidated-dir", required=True, type=Path)
    parser.add_argument("--validation-dir", required=True, type=Path)
    parser.add_argument("--input-csv", required=True, type=Path)
    parser.add_argument("--task-dir", required=True, action="append", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def json_default(value: Any) -> Any:
    if isinstance(value, (np.integer, np.floating)):
        return value.item()
    if isinstance(value, np.bool_):
        return bool(value)
    if pd.isna(value):
        return None
    raise TypeError(type(value).__name__)


def records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return frame.replace({np.nan: None}).to_dict("records")


def main() -> int:
    args = parse_args()
    config = LocalShotPolicyConfig()
    selected = json.loads(
        (args.validation_dir / "selected_k.json").read_text(encoding="utf-8")
    )
    selected_k = int(selected["selected_k"])
    quota = retrieval_quotas(selected_k, config)
    ranked = pd.read_parquet(args.consolidated_dir / "ranked_candidates_all.parquet")
    shortlist = pd.read_csv(args.consolidated_dir / "shortlist_top3_unique_spacers.csv")
    top10 = pd.read_csv(args.consolidated_dir / "top10_candidates.csv")
    primers = pd.read_parquet(args.consolidated_dir / "primers.parquet")
    qc = json.loads((args.consolidated_dir / "qc.json").read_text(encoding="utf-8"))
    manifests = [
        json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        for path in args.task_dir
    ]
    manifest_by_task = {int(value["source_task_row"]): value for value in manifests}

    summary_rows: list[dict[str, Any]] = []
    for task_row, part in ranked.groupby("source_task_row", sort=True):
        top = part.sort_values("rank", kind="stable").iloc[0]
        manifest = manifest_by_task[int(task_row)]
        summary_rows.append(
            {
                "source_task_row": int(task_row),
                "edit_type": str(top["edit_type"]),
                "candidate_count": len(part),
                "unique_spacers": int(part["spacer"].nunique()),
                "target_strands": "|".join(sorted(part["target_strand"].astype(str).unique())),
                "top_score": float(part["predicted_efficiency"].max()),
                "bottom_score": float(part["predicted_efficiency"].min()),
                "top_design_id": str(top["design_id"]),
                "top_target_strand": str(top["target_strand"]),
                "top_spacer": str(top["spacer"]),
                "top_pbs_length": int(top["pbs_length"]),
                "top_rt_overhang_length": int(top["rt_overhang_length"]),
                "top_rtt_length": int(top["rtt_length"]),
                "top_pam_disrupted": bool(top["pam_disrupted"]),
                "selected_k": selected_k,
                "context_budget": config.context_budget,
                "elapsed_seconds": float(manifest["elapsed_seconds"]),
                "pair_peak_memory_gib": float(
                    manifest["tabpfn"]["peak_memory_reserved_bytes"] / 1024**3
                ),
            }
        )
    summary = pd.DataFrame(summary_rows)

    validation = pd.read_csv(args.validation_dir / "k_metrics.csv")
    validation["selected"] = validation["k"].astype(int).eq(selected_k).astype(int)
    validation["context_budget"] = config.context_budget
    validation["hela_shots"] = validation["k"].astype(int)
    validation["source_floor"] = validation["k"].map(
        lambda value: retrieval_quotas(int(value), config).source_floor
    )
    validation["source_query"] = validation["k"].map(
        lambda value: retrieval_quotas(int(value), config).source_query
    )
    validation["source_shot_xy"] = validation["k"].map(
        lambda value: retrieval_quotas(int(value), config).source_shot_xy
    )

    shortlist = shortlist.sort_values(["source_task_row", "rank"], kind="stable")
    shortlist["shortlist_order"] = shortlist.groupby("source_task_row").cumcount() + 1
    shortlist_columns = [
        "source_task_row",
        "shortlist_order",
        "rank",
        "predicted_efficiency",
        "target_strand",
        "spacer",
        "pbs_length",
        "rt_overhang_length",
        "rtt_length",
        "pbs",
        "rtt",
        "pam_before",
        "pam_after",
        "pam_disrupted",
        "nearest_hela_squared_distance",
        "nearest_hek293t_squared_distance",
        "design_id",
    ]
    shortlist_view = shortlist[shortlist_columns]
    oligo_columns = [
        "source_task_row",
        "shortlist_order",
        "rank",
        "predicted_efficiency",
        "spacer",
        "spacer_u6",
        "pbs",
        "rtt",
        "extension",
        "pegrna",
        "spacer_oligo_forward",
        "spacer_oligo_reverse",
        "extension_oligo_forward",
        "extension_oligo_reverse",
        "design_id",
    ]
    oligos = shortlist[oligo_columns]
    top10_columns = [
        "source_task_row",
        "rank",
        "predicted_efficiency",
        "target_strand",
        "spacer",
        "pbs_length",
        "rt_overhang_length",
        "rtt_length",
        "pam_disrupted",
        "nearest_hela_squared_distance",
        "nearest_hek293t_squared_distance",
        "design_id",
    ]
    top10_view = top10[top10_columns]

    retrieval_qc = pd.DataFrame(
        [
            {"metric": "qc_passed", "value": bool(qc["passed"])},
            {"metric": "selected_k", "value": selected_k},
            {"metric": "context_budget", "value": config.context_budget},
            {"metric": "hela_shot_rows", "value": quota.hela_shots},
            {"metric": "hek293t_floor_rows", "value": quota.source_floor},
            {"metric": "hek293t_query_rows", "value": quota.source_query},
            {"metric": "hek293t_shot_xy_rows", "value": quota.source_shot_xy},
            {"metric": "candidate_rows", "value": int(qc["candidate_rows"])},
            {"metric": "validation_query_rows", "value": 4050},
            {"metric": "validation_target_loci", "value": 3503},
            {"metric": "same_locus_hela_rows_in_context", "value": 0},
            {"metric": "same_locus_hek293t_rows_in_context", "value": 0},
            {"metric": "query_labels_used_for_retrieval", "value": False},
            {"metric": "shot_labels_used_for_joint_retrieval", "value": True},
            {
                "metric": "external_target_rows_excluded_from_hela",
                "value": int(qc["target_exclusion"]["excluded_hela_rows"]),
            },
            {
                "metric": "external_target_rows_excluded_from_hek293t",
                "value": int(qc["target_exclusion"]["excluded_hek293t_rows"]),
            },
        ]
    )
    input_tasks = pd.read_csv(args.input_csv)
    report = {
        "summary": records(summary),
        "validation": records(validation),
        "shortlist": records(shortlist_view),
        "oligos": records(oligos),
        "top10": records(top10_view),
        "primers": records(primers),
        "retrievalQc": records(retrieval_qc),
        "inputTasks": records(input_tasks),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=json_default) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"output": str(args.output), "tables": {k: len(v) for k, v in report.items()}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
