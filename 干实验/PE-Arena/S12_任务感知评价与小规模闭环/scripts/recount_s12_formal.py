#!/usr/bin/env python3
"""S12 Agent C read-only recount.

Reads formal YAML and S09 packages in place. Does not write S01–S11 or _drafts/.
Does not copy Feat8, xlsx, weights, FASTQ, or S09 parquet.
Does not run models, fits, or downloads.
"""
from __future__ import annotations

import hashlib
import math
import sys
from pathlib import Path

import pandas as pd
import yaml

if any(arg in {"--write-drafts", "--overwrite-s01-s11", "--run-model"} for arg in sys.argv[1:]):
    raise SystemExit("refuse: this script is read-only recount")

ARENA = Path("/Users/kmaycial/Downloads/agent/TFM Project/PE arena")
S09 = ARENA / "S09_基准包构建与数据侧验收"
S12 = ARENA / "S12_任务感知评价与小规模闭环"
DRAFTS_A = S12 / '_drafts/A'
DRAFTS_B = S12 / '_drafts/B'
DU = "du.TP53.6fe4c6a6e78512a0.ctx.A549.D16.no_nutlin.unfiltered"
PKG = S09 / "packages/BM.S09.cand.TP53.D16/v0"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_yaml(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def main() -> int:
    draft_hashes = {}
    for root in (DRAFTS_A, DRAFTS_B):
        for path in sorted(root.rglob("*")):
            if path.is_file():
                rel = str(path.relative_to(S12))
                draft_hashes[rel] = {"sha256": sha256(path), "bytes": path.stat().st_size}

    panel = load_yaml(S12 / "small_panel.yaml")
    results = load_yaml(S12 / "reference_results.yaml")
    registry = load_yaml(S12 / "tfm_registry.yaml")
    audit = load_yaml(S12 / 'audits/S12_step_audit.yaml')

    tm = pd.read_parquet(PKG / "task_manifest.parquet")
    st = pd.read_parquet(PKG / "sealed_truth.parquet")
    mi = pd.read_parquet(PKG / "model_inputs.parquet")
    el = pd.read_parquet(PKG / "eligibility.parquet")

    g = tm[tm["decision_unit_id"] == DU]
    n_rows = int(len(g))
    n_g = int(g["candidate_id"].nunique())
    n_obs = int(g["observation_id"].nunique())
    n_req = int(g["request_id"].nunique())
    n_meas = int(g["measurement_id"].nunique())
    tasks = sorted(g["scientific_task_id"].dropna().unique().tolist())

    peg2 = st[st["observation_id"] == "obs.TP53.D16.R1.unfiltered.peg_2"].iloc[0]
    aligned = int(peg2["aligned"])
    correct = int(peg2["correct_edit"])
    wt = int(peg2["WT"])
    byproduct = int(peg2["byproduct_all"])
    corr = float(peg2["corr_perc_native"])
    corr_from_counts = 100.0 * correct / aligned

    if "decision_unit_id" in mi.columns:
        mig = mi[mi["decision_unit_id"] == DU]
    else:
        mig = mi[mi["request_id"].isin(g["request_id"].unique())]
    truth_like = [
        c
        for c in mi.columns
        if str(c).lower()
        in {
            "aligned",
            "correct_edit",
            "corr_perc",
            "corr_perc_native",
            "corr_perc_recomputed",
            "efficiency",
            "percins",
        }
    ]
    wt74_nonempty = 0
    if "wt74_sequence" in mig.columns:
        nonempty_seq = mig["wt74_sequence"].dropna().astype(str).str.strip()
        wt74_nonempty = int((nonempty_seq != "").sum())

    eg = el[el["decision_unit_id"] == DU] if "decision_unit_id" in el.columns else el.iloc[0:0]
    task_eligible_any = bool(eg["task_eligible"].any()) if "task_eligible" in eg.columns and len(eg) else False

    cases = {row["id"]: row for row in results["cases"]}
    hand = cases["hand_example_2_5_20_40"]
    tied = cases["tied_success_0_100"]
    locus = cases["locus_vs_row_mae"]
    rmse = cases["rmse_aggregates"]
    missing = cases["synthetic_missing_input_group"]
    minse = cases["minsepie_and_incompatible_mae"]

    n_claims = len(audit.get("claims", []))
    decisions = {row.get("decision") for row in audit.get("claims", [])}

    print("draft_files", len(draft_hashes))
    print("decision_unit", DU)
    print("N_g", n_g)
    print("n_task_manifest_rows", n_rows)
    print("n_unique_candidate_id", n_g)
    print("n_unique_observation_id", n_obs)
    print("n_unique_measurement_id", n_meas)
    print("n_unique_request_id", n_req)
    print("scientific_tasks", tasks)
    print("declared_N_g", panel["identity_counts"]["N_g"])
    print("declared_valid_point_predictions", panel["predictions"]["actual_valid_point_predictions"])
    print("declared_metric_status", panel["metric_status"])
    print("task_eligible_panel", panel.get("task_eligible"))
    print("task_eligible_any_eligibility", task_eligible_any)
    print("fit_executed", panel.get("fit_executed"), results.get("fit_executed"), registry.get("fit_executed"))
    print("C_task", panel["hard_defaults"]["C_task"], results.get("C_task"), registry.get("C_task"))
    print("C_end", panel["hard_defaults"]["C_end"], results.get("C_end"), registry.get("C_end"))
    print("peg2_aligned", aligned)
    print("peg2_correct", correct)
    print("peg2_WT", wt)
    print("peg2_byproduct", byproduct)
    print("peg2_identity", aligned == wt + correct + byproduct)
    print("peg2_corr_perc", corr)
    print("peg2_corr_from_counts", corr_from_counts)
    print("model_inputs_rows", int(len(mig)))
    print("model_inputs_truth_like_cols", truth_like)
    print("wt74_sequence_nonempty", wt74_nonempty)
    print("valid_point_predictions", 0)
    print("metric_status_real_group", panel["metric_status"])
    print("hand_best", hand["best_measured_at_k"])
    print("hand_regret", hand["observed_regret_percentage_points"])
    print("hand_random", hand["E_random_best_closed_form"])
    print("hand_gain", hand["gain_over_random_percentage_points"])
    print("tied_success", tied["expected_success_at_k"])
    print("locus_mae", locus["locus_equal_weight_MAE_percentage_points"])
    print("row_mae_string", locus["row_equal_weight_MAE_fraction_string"])
    print("mean_group_rmse", rmse["mean_group_RMSE_percentage_points"])
    print("pooled_rmse", rmse["pooled_equal_group_weight_RMSE_percentage_points"])
    print("pooled_approx_ok", abs(float(rmse["pooled_equal_group_weight_RMSE_percentage_points"]) - (50.0 / math.sqrt(2.0))) <= 1e-9)
    print("synth_missing_N_g", missing["N_g"])
    print("synth_missing_status", missing["metric_status"])
    print("synth_missing_value", missing["primary_value"])
    print("synth_missing_shrunk", missing["pool_shrunk"])
    print("synth_missing_ranking", missing["ranking_produced"])
    print("minsepie_rejected", all(item["metric_status"] == "invalid_contract" for item in minse["rejected"]))
    print("script_passed", results.get("script_passed"))
    print("tfm_scored", results.get("tfm_scored_this_step"), registry.get("tfm_scored_this_step"))
    print("leaderboard", results.get("scientific_leaderboard_generated"))
    print("audit_status", audit.get("status"))
    print("n_claims", n_claims)
    print("claim_decisions", sorted(decisions))
    print("human_examples_not_tp53", audit.get("human_examples_are_not_this_tp53_group_performance"))
    print("real_group_has_no_scores", audit.get("real_group_has_no_scores"))

    assert n_g == 9
    assert n_rows == 54
    assert n_obs == 27
    assert n_meas == 3
    assert n_req == 10
    assert panel["identity_counts"]["N_g"] == 9
    assert panel["predictions"]["actual_valid_point_predictions"] == 0
    assert panel["metric_status"] == "incomplete"
    assert panel.get("task_eligible") is False
    assert task_eligible_any is False
    assert aligned == 1431 and correct == 23
    assert abs(corr - 1.607267645003494) <= 1e-12
    assert not truth_like
    assert wt74_nonempty == 0
    assert hand["best_measured_at_k"] == 20.0
    assert hand["observed_regret_percentage_points"] == 20.0
    assert hand["E_random_best_closed_form"] == 27.5
    assert hand["gain_over_random_percentage_points"] == -7.5
    assert tied["expected_success_at_k"] == 0.5
    assert locus["locus_equal_weight_MAE_percentage_points"] == 25.0
    assert locus["row_equal_weight_MAE_fraction_string"] == "50/101"
    assert rmse["mean_group_RMSE_percentage_points"] == 25.0
    assert missing["metric_status"] == "incomplete"
    assert missing["primary_value"] is None
    assert missing["pool_shrunk"] is False
    assert missing["ranking_produced"] is False
    assert results.get("script_passed") is True
    assert results.get("tfm_scored_this_step") is False
    assert results.get("scientific_leaderboard_generated") is False
    assert audit.get("status") == "提案"
    assert n_claims >= 8
    assert decisions <= {"提案", "未验证"}
    print("RECOUNT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
