"""Verify a completed multi-task HeLa local-shot scoring run."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

BASELINE = "tabpfn3_hela_localshot_policy_per_query_ctx1000"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", required=True, type=Path)
    parser.add_argument("--input-csv", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def atomic_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def main() -> int:
    args = parse_args()
    consolidated = args.run_root / "consolidated"
    selected = json.loads(
        (args.run_root / "validation" / "selected_k.json").read_text(encoding="utf-8")
    )
    selected_k = int(selected["selected_k"])
    validation_qc = json.loads(
        (args.run_root / "validation" / "qc.json").read_text(encoding="utf-8")
    )
    final_qc = json.loads((consolidated / "qc.json").read_text(encoding="utf-8"))
    ranked = pd.read_parquet(consolidated / "ranked_candidates_all.parquet")
    audits = pd.read_parquet(consolidated / "retrieval_audit_all.parquet")
    shots = pd.read_parquet(consolidated / "selected_hela_shots_all.parquet")
    requests = pd.read_parquet(consolidated / "requests.parquet")
    primers = pd.read_parquet(consolidated / "primers.parquet")
    shortlist = pd.read_csv(consolidated / "shortlist_top3_unique_spacers.csv")
    top10 = pd.read_csv(consolidated / "top10_candidates.csv")
    input_tasks = pd.read_csv(args.input_csv, dtype="string", keep_default_na=False)

    task_rows = sorted(ranked["source_task_row"].astype(int).unique().tolist())
    require(task_rows == list(range(1, len(task_rows) + 1)), "task rows are not contiguous")
    require(len(input_tasks) == len(task_rows), "input task count mismatch")
    require(bool(validation_qc["passed"]), "reused validation QC did not pass")
    require(bool(final_qc["passed"]), "consolidated QC did not pass")
    require(int(final_qc["tasks"]) == len(task_rows), "consolidated task count mismatch")
    require(int(final_qc["candidate_rows"]) == len(ranked), "candidate count mismatch")
    require(selected_k == 16, f"expected selected k=16, found {selected_k}")
    require(ranked["design_id"].notna().all(), "missing design ID")
    require(ranked["design_id"].is_unique, "duplicate design ID")
    require(set(ranked["baseline"].astype(str)) == {BASELINE}, "baseline mismatch")
    require(
        np.isfinite(ranked["predicted_efficiency"].to_numpy(dtype=np.float64)).all(),
        "non-finite predicted efficiency",
    )
    require(len(audits) == len(ranked), "retrieval audit coverage mismatch")
    require(
        set(audits["design_id"].astype(str)) == set(ranked["design_id"].astype(str)),
        "retrieval audit design IDs differ from ranked designs",
    )

    expected_audit_values = {
        "k": selected_k,
        "context_budget": 1000,
        "hela_shot_rows": 16,
        "source_retrieval_rows": 984,
        "source_floor_rows": 246,
        "source_query_feature_rows": 554,
        "source_shot_joint_xy_rows": 184,
    }
    for column, expected in expected_audit_values.items():
        require(audits[column].eq(expected).all(), f"unexpected {column}")
    require(not audits["query_label_used"].astype(bool).any(), "query label leakage")
    require(audits["shot_labels_used"].astype(bool).all(), "shot labels were not used")
    require(
        audits["source_selection_sha256"].astype(str).is_unique,
        "HEK293T source contexts are not distinct per candidate",
    )

    shot_counts = shots.groupby("design_id", sort=False).size()
    shot_unique_ids = shots.groupby("design_id", sort=False)["hela_observation_id"].nunique()
    shot_unique_ranks = shots.groupby("design_id", sort=False)["shot_rank"].nunique()
    require(len(shot_counts) == len(ranked), "selected-shot coverage mismatch")
    require(shot_counts.eq(selected_k).all(), "wrong selected-shot row count")
    require(shot_unique_ids.eq(selected_k).all(), "duplicate HeLa shot within a context")
    require(shot_unique_ranks.eq(selected_k).all(), "duplicate HeLa shot rank")

    request_by_task = requests.set_index("source_task_row")["editseq"].astype(str)
    per_task: list[dict[str, object]] = []
    for task_row in task_rows:
        task_name = f"task_{task_row:06d}"
        generation_dir = args.run_root / "generation" / task_name
        output_dir = args.run_root / "outputs" / task_name
        generation_manifest = json.loads(
            (generation_dir / "manifest.json").read_text(encoding="utf-8")
        )
        score_manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
        generated_candidates = pd.read_parquet(generation_dir / "candidates.parquet")
        generated_features = pd.read_parquet(generation_dir / "features.parquet")
        generated_errors = pd.read_parquet(generation_dir / "errors.parquet")
        part = ranked.loc[ranked["source_task_row"].astype(int).eq(task_row)].copy()
        part = part.sort_values("rank", kind="stable")
        part_audits = audits.loc[
            audits["design_id"].astype(str).isin(part["design_id"].astype(str))
        ]
        part_shots = shots.loc[shots["source_task_row"].astype(int).eq(task_row)]
        target_ids = set(score_manifest["target_exclusion"]["task_canonical_target_locus_ids"])

        require(generation_manifest["mode"] == "generate_only", "generation mode mismatch")
        require(len(generated_errors) == 0, f"task {task_row} has generation errors")
        require(len(generated_candidates) == len(part), f"task {task_row} candidate mismatch")
        require(
            set(generated_candidates["design_id"].astype(str))
            == set(generated_features["design_id"].astype(str))
            == set(part["design_id"].astype(str)),
            f"task {task_row} design IDs differ across generation and scoring",
        )
        require(
            part["rank"].astype(int).tolist() == list(range(1, len(part) + 1)),
            f"task {task_row} ranks are not contiguous",
        )
        require(
            part["candidate_count"].astype(int).eq(len(part)).all(),
            f"task {task_row} candidate_count column mismatch",
        )
        require(
            str(input_tasks.iloc[task_row - 1]["editseq"]) == request_by_task.loc[task_row],
            f"task {task_row} input sequence changed during generation",
        )
        require(
            not part_shots["hela_target_locus_id"].astype(str).isin(target_ids).any(),
            f"task {task_row} includes a same-target HeLa shot",
        )
        require(
            part_audits["forbidden_hela_rows"].eq(
                int(score_manifest["target_exclusion"]["excluded_hela_rows"])
            ).all(),
            f"task {task_row} HeLa exclusion audit mismatch",
        )
        require(
            part_audits["forbidden_source_rows"].eq(
                int(score_manifest["target_exclusion"]["excluded_hek293t_rows"])
            ).all(),
            f"task {task_row} HEK293T exclusion audit mismatch",
        )
        actual_batches = [int(value) for value in score_manifest["tabpfn"]["actual_batch_sizes"]]
        require(
            int(score_manifest["tabpfn"]["requested_pair_batch_size"]) == 56,
            f"task {task_row} requested batch size changed",
        )
        require(
            int(score_manifest["tabpfn"]["final_batch_limit"]) == 56,
            f"task {task_row} used OOM batch backoff",
        )
        require(
            all(value == 56 for value in actual_batches[:-1])
            and 1 <= actual_batches[-1] <= 56,
            f"task {task_row} batch schedule is invalid",
        )
        per_task.append(
            {
                "source_task_row": task_row,
                "candidate_rows": len(part),
                "unique_spacers": int(part["spacer"].nunique()),
                "top_score": float(part.iloc[0]["predicted_efficiency"]),
                "top_design_id": str(part.iloc[0]["design_id"]),
                "top_spacer": str(part.iloc[0]["spacer"]),
                "device": str(score_manifest["device"]),
                "actual_batch_sizes": actual_batches,
                "peak_reserved_gib": float(
                    score_manifest["tabpfn"]["peak_memory_reserved_bytes"] / 1024**3
                ),
                "excluded_hela_rows": int(
                    score_manifest["target_exclusion"]["excluded_hela_rows"]
                ),
                "excluded_hek293t_rows": int(
                    score_manifest["target_exclusion"]["excluded_hek293t_rows"]
                ),
            }
        )

    require(len(requests) == len(task_rows), "request count mismatch")
    require(requests["status"].astype(str).eq("ok").all(), "request status is not ok")
    require(len(primers) == len(task_rows), "primer count mismatch")
    require(primers["status"].astype(str).eq("ok").all(), "primer status is not ok")
    require(
        shortlist.groupby("source_task_row")["spacer"].nunique().eq(3).all(),
        "shortlist does not contain three unique spacers per task",
    )
    require(
        top10.groupby("source_task_row").size().eq(10).all(),
        "top10 row count mismatch",
    )

    verification = {
        "format": "xudongran.pe2_hela_localshot_run_verification.v1",
        "passed": True,
        "tasks": len(task_rows),
        "candidate_rows": len(ranked),
        "retrieval_audit_rows": len(audits),
        "selected_shot_rows": len(shots),
        "selected_k": selected_k,
        "context_budget": 1000,
        "quota": {
            "hela_shots": 16,
            "hek293t_floor": 246,
            "hek293t_query": 554,
            "hek293t_shot_joint": 184,
        },
        "query_labels_used": False,
        "shot_labels_used": True,
        "same_target_hela_shots": 0,
        "distinct_hek293t_source_contexts": int(
            audits["source_selection_sha256"].astype(str).nunique()
        ),
        "generation_errors": 0,
        "primer_rows_ok": len(primers),
        "per_task": per_task,
    }
    atomic_json(args.output, verification)
    print(json.dumps(verification, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
