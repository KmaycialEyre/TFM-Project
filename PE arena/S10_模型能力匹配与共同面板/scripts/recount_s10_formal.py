#!/usr/bin/env python3
"""S10 Agent C read-only recount.

Reads S09 packages in place and S10 YAML. Does not write S01–S09 or _drafts/.
Does not copy Feat8, xlsx, weights, FASTQ, or S09 full-library parquet.
Does not run models, fits, DataSAIL, or downloads.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
import yaml

if any(arg in {"--write-drafts", "--overwrite-s09", "--run-model"} for arg in sys.argv[1:]):
    raise SystemExit("refuse: this script is read-only recount")

ARENA = Path("/Users/kmaycial/Downloads/agent/TFM Project/PE arena")
S09 = ARENA / "S09_基准包构建与数据侧验收"
S10 = ARENA / "S10_模型能力匹配与共同面板"
DRAFTS_A = S10 / "_drafts" / "A"
DRAFTS_B = S10 / "_drafts" / "B"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ng_stats(sub: pd.DataFrame) -> tuple[dict, pd.Series]:
    ng = sub.groupby("decision_unit_id")["candidate_id"].nunique()
    stats = {
        "n_groups": int(len(ng)),
        "N_g_eq_0": int((ng == 0).sum()),
        "N_g_eq_1": int((ng == 1).sum()),
        "N_g_ge_2": int((ng >= 2).sum()),
        "N_g_ge_1": int((ng >= 1).sum()),
        "N_g_ge_3": int((ng >= 3).sum()),
        "N_g_ge_5": int((ng >= 5).sum()),
        "N_g_lt_3": int((ng < 3).sum()),
        "N_g_lt_5": int((ng < 5).sum()),
        "k1": {"N_g_ge_k": int((ng >= 1).sum()), "N_g_lt_k": int((ng < 1).sum())},
        "k3": {"N_g_ge_k": int((ng >= 3).sum()), "N_g_lt_k": int((ng < 3).sum())},
        "k5": {"N_g_ge_k": int((ng >= 5).sum()), "N_g_lt_k": int((ng < 5).sum())},
    }
    return stats, ng


def norm(value) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    return str(value)


def main() -> None:
    draft_hashes = {}
    for root in (DRAFTS_A, DRAFTS_B):
        for path in sorted(root.rglob("*")):
            if path.is_file():
                rel = str(path.relative_to(S10))
                draft_hashes[rel] = {"sha256": sha256(path), "bytes": path.stat().st_size}

    elig_paths = {
        "TP53": S09 / "packages/BM.S09.cand.TP53.D16/v0/eligibility.parquet",
        "INS": S09 / "packages/BM.S09.cand.INS.MinsePIE/v0/eligibility.parquet",
        "Diverse": S09 / "packages/BM.S09.cand.Diverse.B1/v0/eligibility.parquet",
    }
    s09_scope = {}
    s09_elig_hashes = {}
    for name, path in elig_paths.items():
        s09_elig_hashes[name] = {"sha256": sha256(path), "bytes": path.stat().st_size}
        frame = pd.read_parquet(path)
        scope_counts = (
            frame["scope"].astype(str).value_counts(dropna=False).to_dict()
            if "scope" in frame.columns
            else {}
        )
        s09_scope[name] = {
            "n": int(len(frame)),
            "scope_counts": {str(key): int(val) for key, val in scope_counts.items()},
            "n_scope_model": (
                int((frame["scope"].astype(str) == "model").sum())
                if "scope" in frame.columns
                else None
            ),
            "n_task_eligible_true": (
                int(frame["task_eligible"].eq(True).sum())
                if "task_eligible" in frame.columns
                else None
            ),
        }

    tm = pd.read_parquet(S09 / "packages/BM.S09.cand.TP53.D16/v0/task_manifest.parquet")
    b1 = tm[tm["scientific_task_id"] == "S01.ST.B1.exact_edit_candidate_selection"]
    unf = b1[b1["processing_version"] == "unfiltered"]
    backsub = b1[b1["processing_version"] == "backsub"]
    unf_stats, unf_ng = ng_stats(unf)
    bs_stats, _ = ng_stats(backsub)
    both_stats, _ = ng_stats(b1)

    st = pd.read_parquet(
        S09 / "packages/BM.S09.cand.TP53.D16/v0/sealed_truth.parquet",
        columns=[
            "decision_unit_id",
            "candidate_id",
            "processing_version",
            "replicate_id",
            "aligned",
        ],
    )
    st_r1u = st[(st["processing_version"] == "unfiltered") & (st["replicate_id"] == "R1")]
    b1_unf_pairs = unf[["decision_unit_id", "candidate_id"]].drop_duplicates()
    meas = st_r1u[st_r1u["aligned"] > 0][["decision_unit_id", "candidate_id"]].drop_duplicates()
    meas = meas.merge(b1_unf_pairs, on=["decision_unit_id", "candidate_id"], how="inner")
    ng_prime = meas.groupby("decision_unit_id")["candidate_id"].nunique()
    ng_prime = ng_prime.reindex(unf_ng.index).fillna(0).astype(int)
    aligned_stats = {
        "n_decision_units_index": int(len(ng_prime)),
        "N_g_prime_eq_0": int((ng_prime == 0).sum()),
        "N_g_prime_eq_1": int((ng_prime == 1).sum()),
        "N_g_prime_ge_2": int((ng_prime >= 2).sum()),
        "N_g_prime_ge_3": int((ng_prime >= 3).sum()),
        "N_g_prime_ge_5": int((ng_prime >= 5).sum()),
        "k1": {
            "N_g_ge_k": int((ng_prime >= 1).sum()),
            "N_g_lt_k": int((ng_prime < 1).sum()),
        },
        "k3": {
            "N_g_ge_k": int((ng_prime >= 3).sum()),
            "N_g_lt_k": int((ng_prime < 3).sum()),
        },
        "k5": {
            "N_g_ge_k": int((ng_prime >= 5).sum()),
            "N_g_lt_k": int((ng_prime < 5).sum()),
        },
        "multi_candidate_became_single": int(((unf_ng >= 2) & (ng_prime == 1)).sum()),
        "multi_candidate_became_zero": int(((unf_ng >= 2) & (ng_prime == 0)).sum()),
        "multi_candidate_stayed_ge2": int(((unf_ng >= 2) & (ng_prime >= 2)).sum()),
    }

    mi = pd.read_parquet(S09 / "packages/BM.S09.cand.TP53.D16/v0/model_inputs.parquet")
    wt: dict = {"n": int(len(mi)), "columns_pbs_like": [c for c in mi.columns if "PBS" in c or "pbs" in c]}
    if "deepprime_wt74_status" in mi.columns:
        wt["deepprime_wt74_status_counts"] = {
            str(key): int(val)
            for key, val in mi["deepprime_wt74_status"].value_counts(dropna=False).items()
        }
    if "heuristic_74nt_written" in mi.columns:
        wt["heuristic_74nt_written_false"] = int((mi["heuristic_74nt_written"] == False).sum())
    if "public_Tm_injected" in mi.columns:
        wt["public_Tm_injected_false"] = int((mi["public_Tm_injected"] == False).sum())
    if "wt74_sequence" in mi.columns:
        series = mi["wt74_sequence"]
        nonempty = (
            series.notna()
            & (series.astype(str).str.strip() != "")
            & (series.astype(str) != "None")
        )
        wt["wt74_sequence_nonempty"] = int(nonempty.sum())
    if "WT_sensor" in mi.columns:
        ws = mi["WT_sensor"]
        lens = ws.map(lambda x: len(x) if isinstance(x, str) else 0)
        wt["WT_sensor_len60"] = int((lens == 60).sum())
        none_mask = ws.map(
            lambda x: x is None
            or (isinstance(x, float) and pd.isna(x))
            or (isinstance(x, str) and x == "None")
        )
        if "in_design" in mi.columns:
            wt["WT_sensor_None_and_in_design_false"] = int(
                (none_mask & (mi["in_design"] == False)).sum()
            )
            if "processing" in mi.columns:
                wt["WT_sensor_None_and_in_design_false_unfiltered"] = int(
                    (
                        none_mask
                        & (mi["in_design"] == False)
                        & (mi["processing"] == "unfiltered")
                    ).sum()
                )

    pbs13 = None
    pbs_col = None
    for candidate in ("PBS_length", "pbs_length", "PBS_len"):
        if candidate in mi.columns:
            pbs_col = candidate
            break
    if pbs_col is None:
        for col in mi.columns:
            if col.lower() in ("pbs_length", "pbs_len"):
                pbs_col = col
                break
    if pbs_col is not None and "decision_unit_id" in mi.columns:
        keep = mi[mi[pbs_col] == 13][["decision_unit_id", "candidate_id"]].drop_duplicates()
        keep = keep.merge(b1_unf_pairs, on=["decision_unit_id", "candidate_id"], how="inner")
        ng_pbs = keep.groupby("decision_unit_id")["candidate_id"].nunique()
        ng_pbs = ng_pbs.reindex(unf_ng.index).fillna(0).astype(int)
        pbs13 = {
            "column": pbs_col,
            "N_g_prime_ge_2": int((ng_pbs >= 2).sum()),
            "multi_candidate_became_single": int(((unf_ng >= 2) & (ng_pbs == 1)).sum()),
            "multi_candidate_became_zero": int(((unf_ng >= 2) & (ng_pbs == 0)).sum()),
            "k1": {"N_g_ge_k": int((ng_pbs >= 1).sum()), "N_g_lt_k": int((ng_pbs < 1).sum())},
            "k3": {"N_g_ge_k": int((ng_pbs >= 3).sum()), "N_g_lt_k": int((ng_pbs < 3).sum())},
            "k5": {"N_g_ge_k": int((ng_pbs >= 5).sum()), "N_g_lt_k": int((ng_pbs < 5).sum())},
        }

    div_tm = pd.read_parquet(S09 / "packages/BM.S09.cand.Diverse.B1/v0/task_manifest.parquet")
    diverse = {"n_task_manifest": int(len(div_tm))}
    for col in div_tm.columns:
        if "group" in col.lower() or col in ("n_candidates_in_group", "n_groups_ge2"):
            diverse[col] = [json.loads(json.dumps(v, default=str)) for v in div_tm[col].tolist()]

    ins_st = pd.read_parquet(S09 / "packages/BM.S09.cand.INS.MinsePIE/v0/sealed_truth.parquet")
    minsepie = {"n": int(len(ins_st))}
    grain = "processing_version" if "processing_version" in ins_st.columns else "view"
    if grain in ins_st.columns:
        minsepie[grain] = {
            str(key): int(val) for key, val in ins_st[grain].value_counts().items()
        }
        if "decision_unit_id" in ins_st.columns:
            results = set(ins_st.loc[ins_st[grain] == "results", "decision_unit_id"])
            screen = set(ins_st.loc[ins_st[grain] == "screendata", "decision_unit_id"])
            minsepie["unique_du"] = int(ins_st["decision_unit_id"].nunique())
            minsepie["du_overlap"] = int(len(results & screen))
            minsepie["n_results"] = int((ins_st[grain] == "results").sum())
            minsepie["n_screendata"] = int((ins_st[grain] == "screendata").sum())

    with (DRAFTS_B / "model_eligibility.yaml").open(encoding="utf-8") as handle:
        elig = yaml.safe_load(handle)
    recs = elig["records"]
    in_r_true = [row for row in recs if row.get("in_R") is True]
    data_missing = [row for row in recs if row.get("primary_reason") == "data_missing"]
    exposure = [row for row in recs if row.get("primary_reason") == "exposure_disqualified"]
    wt74 = [row for row in recs if row.get("input_reason") == "required_missing_wt74"]
    tp53_dp = [
        row
        for row in recs
        if row.get("candidate_package_id") == "BM.S09.cand.TP53.D16"
        and row.get("model_variant_id")
        in ("DeepPrime.GuideRNA_existing", "DeepPrime.base_and_FT_family")
    ]
    variants = sorted({row.get("model_variant_id") for row in recs})
    diverse_b1 = [row for row in recs if row.get("candidate_package_id") == "BM.S09.cand.Diverse.B1"]

    with (DRAFTS_B / "information_ledger.yaml").open(encoding="utf-8") as handle:
        ledger = yaml.safe_load(handle)
    with (DRAFTS_A / "panel_definitions.yaml").open(encoding="utf-8") as handle:
        panels = yaml.safe_load(handle)
    common = next(
        panel for panel in panels["panels"] if panel["panel_id"] == "PAN.S10.common.prequalified.v0"
    )
    with (DRAFTS_B / "planned_prediction_keys.yaml").open(encoding="utf-8") as handle:
        planned = yaml.safe_load(handle)

    result = {
        "n_draft_files": len(draft_hashes),
        "draft_hashes": draft_hashes,
        "s09_elig_hashes": s09_elig_hashes,
        "s09_scope": s09_scope,
        "tp53_b1_unfiltered": unf_stats,
        "tp53_b1_backsub": bs_stats,
        "tp53_b1_both_diagnostic": both_stats,
        "aligned_gt0_r1_unfiltered": aligned_stats,
        "model_inputs": wt,
        "optiprime_pbs13": pbs13,
        "diverse": diverse,
        "minsepie": minsepie,
        "eligibility": {
            "n": len(recs),
            "in_U": dict(Counter(norm(row.get("in_U")) for row in recs)),
            "in_R": dict(Counter(norm(row.get("in_R")) for row in recs)),
            "in_S": dict(Counter(norm(row.get("in_S")) for row in recs)),
            "scope": dict(Counter(str(row.get("scope")) for row in recs)),
            "task_eligible": dict(Counter(norm(row.get("task_eligible")) for row in recs)),
            "C_task": dict(Counter(str(row.get("C_task")) for row in recs)),
            "C_end": dict(Counter(str(row.get("C_end")) for row in recs)),
            "native_run_claimed": dict(
                Counter(norm(row.get("native_run_claimed")) for row in recs)
            ),
            "verified_unseen_count": {
                str(key): int(val)
                for key, val in Counter(row.get("verified_unseen_count") for row in recs).items()
            },
            "eligibility_version": dict(
                Counter(row.get("eligibility_version") for row in recs)
            ),
            "n_variants": len(variants),
            "variants": variants,
            "primary_reason": dict(Counter(norm(row.get("primary_reason")) for row in recs)),
            "input_reason": dict(Counter(norm(row.get("input_reason")) for row in recs)),
            "fit_executed": dict(Counter(norm(row.get("fit_executed")) for row in recs)),
            "batch_corrected": dict(Counter(norm(row.get("batch_corrected")) for row in recs)),
            "in_R_true_rows": [
                {
                    "eligibility_id": row["eligibility_id"],
                    "model_variant_id": row["model_variant_id"],
                    "candidate_package_id": row["candidate_package_id"],
                    "scientific_task_id": row["scientific_task_id"],
                    "package_materialized": row.get("package_materialized"),
                    "primary_reason": row.get("primary_reason"),
                    "input_reason": row.get("input_reason"),
                    "in_U": row.get("in_U"),
                    "in_S": row.get("in_S"),
                    "task_eligible": row.get("task_eligible"),
                    "native_run_claimed": row.get("native_run_claimed"),
                }
                for row in in_r_true
            ],
            "tp53_deepprime_guide_or_ft": [
                {
                    "eligibility_id": row["eligibility_id"],
                    "in_U": row.get("in_U"),
                    "in_R": row.get("in_R"),
                    "input_reason": row.get("input_reason"),
                    "primary_reason": row.get("primary_reason"),
                }
                for row in tp53_dp
            ],
            "data_missing_rows": [
                {
                    "eligibility_id": row["eligibility_id"],
                    "model_variant_id": row["model_variant_id"],
                    "candidate_package_id": row["candidate_package_id"],
                    "scientific_task_id": row["scientific_task_id"],
                    "notes": row.get("notes"),
                }
                for row in data_missing
            ],
            "exposure_disqualified_rows": [
                {
                    "eligibility_id": row["eligibility_id"],
                    "model_variant_id": row["model_variant_id"],
                    "candidate_package_id": row["candidate_package_id"],
                    "scientific_task_id": row["scientific_task_id"],
                }
                for row in exposure
            ],
            "diverse_b1_primary_reason": dict(
                Counter(norm(row.get("primary_reason")) for row in diverse_b1)
            ),
            "n_required_missing_wt74": len(wt74),
            "wt74_primary_reasons": dict(
                Counter(norm(row.get("primary_reason")) for row in wt74)
            ),
            "wt74_in_U": dict(Counter(norm(row.get("in_U")) for row in wt74)),
            "header_summary": elig.get("summary"),
            "header_common_panel": elig.get("common_panel"),
        },
        "ledger_B_states": dict(Counter(entry.get("state") for entry in ledger["entries"])),
        "ledger_B_n": len(ledger["entries"]),
        "ledger_B_vocab": ledger.get("vocabulary"),
        "common_panel_A": {
            "panel_id": common["panel_id"],
            "status": common["status"],
            "n_prequalified_objects": common["n_prequalified_objects"],
        },
        "planned_keys_rows_this_step": [
            key.get("rows_this_step") for key in planned.get("keys", [])
        ],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
