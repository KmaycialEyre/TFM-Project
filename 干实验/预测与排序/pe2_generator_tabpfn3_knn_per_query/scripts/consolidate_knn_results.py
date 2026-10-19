from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


BASELINE = "tabpfn3_knn_per_query_ctx1000"
EXPECTED_COUNTS = {1: 612, 2: 459, 3: 918, 4: 855}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    run_root = Path(sys.argv[1]).resolve()
    consolidated = run_root / "consolidated"
    if consolidated.exists() and any(consolidated.iterdir()):
        raise FileExistsError(f"refusing to overwrite non-empty output: {consolidated}")
    consolidated.mkdir(parents=True, exist_ok=True)

    ranked_parts: list[pd.DataFrame] = []
    primer_parts: list[pd.DataFrame] = []
    summaries: list[dict[str, object]] = []
    manifest_summaries: list[dict[str, object]] = []
    shared_checksums: dict[str, set[str]] = {
        "source_manifest_sha256": set(),
        "transformer_sha256": set(),
        "model_sha256": set(),
    }

    for task_row in range(1, 5):
        task_name = f"task_{task_row:06d}"
        output = run_root / "outputs" / task_name
        ranked = pd.read_parquet(output / "ranked_candidates.parquet")
        primers = pd.read_parquet(output / "primers.parquet")
        requests = pd.read_parquet(output / "requests.parquet")
        manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        with np.load(output / "knn_neighbors.npz", allow_pickle=False) as neighbors:
            neighbor_indices = np.asarray(neighbors["neighbor_indices"])
            neighbor_distances = np.asarray(neighbors["neighbor_squared_distances"])
            context_indices = np.asarray(neighbors["context_indices_rowid_order"])

        expected = EXPECTED_COUNTS[task_row]
        if len(ranked) != expected or manifest["candidate_rows"] != expected:
            raise RuntimeError(f"{task_name}: expected {expected} candidates")
        if len(requests) != 1 or requests.iloc[0]["status"] != "ok":
            raise RuntimeError(f"{task_name}: request status is not ok")
        if len(primers) != 1 or primers.iloc[0]["status"] != "ok":
            raise RuntimeError(f"{task_name}: primer status is not ok")
        if set(ranked["baseline"]) != {BASELINE}:
            raise RuntimeError(f"{task_name}: wrong baseline in ranked output")
        if ranked["design_id"].isna().any() or ranked["design_id"].duplicated().any():
            raise RuntimeError(f"{task_name}: invalid or duplicate design IDs")
        scores = pd.to_numeric(ranked["predicted_efficiency"], errors="coerce")
        if not np.isfinite(scores.to_numpy(dtype=float)).all():
            raise RuntimeError(f"{task_name}: non-finite scores")
        if not scores.is_monotonic_decreasing:
            raise RuntimeError(f"{task_name}: scores are not sorted descending")
        if not np.array_equal(ranked["rank"].to_numpy(), np.arange(1, expected + 1)):
            raise RuntimeError(f"{task_name}: rank sequence is not continuous")
        if neighbor_indices.shape != (expected, 1000):
            raise RuntimeError(f"{task_name}: neighbor index shape changed")
        if neighbor_distances.shape != (expected, 1000):
            raise RuntimeError(f"{task_name}: neighbor distance shape changed")
        if context_indices.shape != (expected, 1000):
            raise RuntimeError(f"{task_name}: context index shape changed")
        if not np.isfinite(neighbor_distances).all() or (neighbor_distances < 0).any():
            raise RuntimeError(f"{task_name}: invalid neighbor distances")
        if (neighbor_distances[:, 0] > neighbor_distances[:, -1]).any():
            raise RuntimeError(f"{task_name}: nearest/kth distances are reversed")
        if any(len(np.unique(row)) != 1000 for row in context_indices):
            raise RuntimeError(f"{task_name}: duplicate rows within a query context")
        if manifest["baseline"] != BASELINE:
            raise RuntimeError(f"{task_name}: manifest baseline mismatch")
        if manifest["source_rows"] != 360809 or manifest["context_rows_per_query"] != 1000:
            raise RuntimeError(f"{task_name}: source/context row counts changed")
        tabpfn = manifest["tabpfn"]
        if tabpfn["requested_pair_batch_size"] != 56 or tabpfn["final_batch_limit"] != 56:
            raise RuntimeError(f"{task_name}: pair-batch size fell back from 56")
        batch_sizes = list(map(int, tabpfn["actual_batch_sizes"]))
        if sum(batch_sizes) != expected or max(batch_sizes) != 56:
            raise RuntimeError(f"{task_name}: actual pair batches do not cover all candidates")
        if any(value != 56 for value in batch_sizes[:-1]):
            raise RuntimeError(f"{task_name}: a non-final pair batch was not 56")

        for key in shared_checksums:
            shared_checksums[key].add(str(manifest["checksums"][key]))
        ranked_parts.append(ranked)
        primer_parts.append(primers)
        top = ranked.iloc[0]
        summaries.append(
            {
                "source_task_row": task_row,
                "edit_type": requests.iloc[0]["edit_type"],
                "candidate_count": expected,
                "unique_spacers": int(ranked["spacer"].nunique()),
                "target_strands": "|".join(sorted(ranked["target_strand"].unique())),
                "top_score": float(top["predicted_efficiency"]),
                "bottom_score": float(ranked.iloc[-1]["predicted_efficiency"]),
                "top_design_id": top["design_id"],
                "top_target_strand": top["target_strand"],
                "top_spacer": top["spacer"],
                "top_pbs_length": int(top["pbs_length"]),
                "top_rt_overhang_length": int(top["rt_overhang_length"]),
                "top_rtt_length": int(top["rtt_length"]),
                "top_pam_disrupted": bool(top["pam_disrupted"]),
                "primer_product_size": int(primers.iloc[0]["product_size"]),
                "elapsed_seconds": float(manifest["total_elapsed_seconds"]),
                "pair_peak_memory_gib": float(tabpfn["peak_memory_allocated_bytes"])
                / (1024**3),
            }
        )
        manifest_summaries.append(
            {
                "source_task_row": task_row,
                "device": manifest["device"],
                "candidate_rows": expected,
                "knn_seconds": manifest["retrieval"]["elapsed_seconds"],
                "tabpfn_seconds": tabpfn["elapsed_seconds"],
                "actual_batch_sizes": batch_sizes,
                "score_range": manifest["score_range"],
                "manifest_sha256": sha256(output / "manifest.json"),
            }
        )

    if any(len(values) != 1 for values in shared_checksums.values()):
        raise RuntimeError("tasks did not use identical source, transformer, and model files")

    ranked_all = pd.concat(ranked_parts, ignore_index=True)
    primers_all = pd.concat(primer_parts, ignore_index=True)
    summary = pd.DataFrame(summaries)
    top10 = ranked_all.loc[ranked_all["rank"] <= 10].copy()
    shortlist = (
        ranked_all.sort_values(["source_task_row", "rank"], kind="mergesort")
        .drop_duplicates(["source_task_row", "spacer"], keep="first")
        .groupby("source_task_row", sort=True, group_keys=False)
        .head(3)
        .copy()
    )
    shortlist.insert(
        2,
        "shortlist_order",
        shortlist.groupby("source_task_row", sort=True).cumcount() + 1,
    )
    shortlist.insert(
        3,
        "selection_rule",
        "highest-ranked design per distinct spacer; top 3 spacers per task",
    )

    ranked_all.to_parquet(consolidated / "ranked_candidates_all.parquet", index=False)
    ranked_all.to_csv(consolidated / "ranked_candidates_all.csv", index=False)
    top10.to_csv(consolidated / "top10_candidates.csv", index=False)
    shortlist.to_csv(consolidated / "shortlist_top3_unique_spacers.csv", index=False)
    primers_all.to_csv(consolidated / "primers.csv", index=False)
    summary.to_csv(consolidated / "task_summary.csv", index=False)
    pd.DataFrame(columns=["source_task_row", "stage", "code", "detail"]).to_csv(
        consolidated / "errors.csv", index=False
    )

    qc = {
        "status": "passed",
        "baseline": BASELINE,
        "source_task_count": 4,
        "ranked_candidate_rows": len(ranked_all),
        "context_rows_per_query": 1000,
        "source_pool_rows": 360809,
        "pair_batch_size": 56,
        "batch_fallback_triggered": False,
        "primer_rows": len(primers_all),
        "error_rows": 0,
        "code_commit": "38b4a580ca16e150984060bfc1061147819e2e4d",
        "shared_checksums": {
            key: next(iter(values)) for key, values in shared_checksums.items()
        },
        "tasks": manifest_summaries,
    }
    (consolidated / "qc.json").write_text(
        json.dumps(qc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(summary.to_string(index=False))
    print(json.dumps(qc, ensure_ascii=False, indent=2))
    print("top10_sha256", sha256(consolidated / "top10_candidates.csv"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
