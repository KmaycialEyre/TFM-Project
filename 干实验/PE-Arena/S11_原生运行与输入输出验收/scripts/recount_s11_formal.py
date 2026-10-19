#!/usr/bin/env python3
"""S11 Agent C read-only recount.

Reads formal YAML and S09 packages in place. Does not write S01–S10 or _drafts/.
Does not copy Feat8, xlsx, weights, FASTQ, or S09 parquet.
Does not run models, fits, or downloads.
"""
from __future__ import annotations

import hashlib
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
import yaml

if any(arg in {"--write-drafts", "--overwrite-s01-s10", "--run-model"} for arg in sys.argv[1:]):
    raise SystemExit("refuse: this script is read-only recount")

ARENA = Path("/Users/kmaycial/Downloads/agent/TFM Project/PE arena")
S09 = ARENA / "S09_基准包构建与数据侧验收"
S11 = ARENA / "S11_原生运行与输入输出验收"
DRAFTS_A = S11 / '_drafts/A'
DRAFTS_B = S11 / '_drafts/B'
S02_REGISTRY = ARENA / 'S02_数据来源与模型注册/model_registry.yaml'


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_empty_score(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def load_yaml(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def main() -> int:
    draft_hashes = {}
    for root in (DRAFTS_A, DRAFTS_B):
        for path in sorted(root.rglob("*")):
            if path.is_file():
                rel = str(path.relative_to(S11))
                draft_hashes[rel] = {"sha256": sha256(path), "bytes": path.stat().st_size}

    cases = load_yaml(S11 / "reference_cases.yaml")
    consumption = load_yaml(S11 / "information_consumption.yaml")
    contract = load_yaml(S11 / "prediction_contract.yaml")
    policy = load_yaml(S11 / "run_status_policy.yaml")
    attempts = load_yaml(S11 / "attempted_runs.yaml")
    registry = load_yaml(S02_REGISTRY)

    n_cases = len(cases["cases"])
    case_ids = [row["case_id"] for row in cases["cases"]]
    n_ledger = len(consumption["entries"])
    family_rows = [row for row in attempts["runs"] if str(row["attempt_id"]).endswith(".family")]
    extra_rows = [row for row in attempts["runs"] if not str(row["attempt_id"]).endswith(".family")]
    status_all = Counter(row["status"] for row in attempts["runs"])
    status_family = Counter(row["status"] for row in family_rows)
    ok_nonempty = [
        row["attempt_id"]
        for row in attempts["runs"]
        if row.get("status") == "ok" and not is_empty_score(row.get("score"))
    ]
    nonempty_any_status = [
        row["attempt_id"]
        for row in attempts["runs"]
        if not is_empty_score(row.get("score"))
    ]
    s02_families = {model["model_family_id"] for model in registry["models"]}
    s02_variants = {model["model_variant_id"] for model in registry["models"]}

    st = pd.read_parquet(S09 / "packages/BM.S09.cand.TP53.D16/v0/sealed_truth.parquet")
    peg2 = st[st["observation_id"] == "obs.TP53.D16.R1.unfiltered.peg_2"].iloc[0]
    aligned = int(peg2["aligned"])
    correct = int(peg2["correct_edit"])
    wt = int(peg2["WT"]) if "WT" in peg2.index and pd.notna(peg2["WT"]) else None
    byproduct = int(peg2["byproduct_all"]) if "byproduct_all" in peg2.index and pd.notna(peg2["byproduct_all"]) else None
    corr = None
    for col in ("corr_perc_recomputed", "corr_perc_native", "corr_perc"):
        if col in peg2.index and pd.notna(peg2[col]):
            corr = float(peg2[col])
            break

    mi = pd.read_parquet(S09 / "packages/BM.S09.cand.TP53.D16/v0/model_inputs.parquet")
    truth_like = [
        c
        for c in mi.columns
        if str(c).lower() in {
            "aligned",
            "correct_edit",
            "corr_perc",
            "corr_perc_native",
            "corr_perc_recomputed",
            "efficiency",
            "percins",
        }
    ]
    wt74_status = None
    if "deepprime_wt74_status" in mi.columns:
        vc = mi["deepprime_wt74_status"].astype(str).value_counts().to_dict()
        wt74_status = {str(k): int(v) for k, v in vc.items()}
    wt74_nonempty = 0
    if "wt74_sequence" in mi.columns:
        wt74_nonempty = int(mi["wt74_sequence"].notna().sum())
        if wt74_nonempty:
            nonempty_seq = mi["wt74_sequence"].dropna().astype(str).str.strip()
            wt74_nonempty = int((nonempty_seq != "").sum())

    print("draft_files", len(draft_hashes))
    print("n_cases", n_cases)
    print("case_ids", ",".join(case_ids))
    print("n_ledger_entries", n_ledger)
    print("n_family_attempt_rows", len(family_rows))
    print("n_extra_interaction_rows", len(extra_rows))
    print("status_all", dict(status_all))
    print("status_family", dict(status_family))
    print("ok_nonempty_attempt_ids", ok_nonempty)
    print("ok_nonempty_count", len(ok_nonempty))
    print("nonempty_score_any_status", nonempty_any_status)
    print("declared_ok_nonempty_A", cases.get("this_step_status_ok_nonempty_model_score_count"))
    print("declared_ok_nonempty_B", attempts.get("this_step_real_ok_nonempty_score_count"))
    print("s02_families", len(s02_families))
    print("s02_variants", len(s02_variants))
    print("task_eligible", contract.get("task_eligible"), cases.get("task_eligible"), attempts.get("task_eligible"))
    print("fit_executed", contract.get("fit_executed"), cases.get("fit_executed"), attempts.get("fit_executed"))
    print("C_task", contract.get("C_task"), attempts.get("C_task"))
    print("C_end", contract.get("C_end"), attempts.get("C_end"))
    print("peg2_aligned", aligned)
    print("peg2_correct", correct)
    print("peg2_WT", wt)
    print("peg2_byproduct", byproduct)
    print("peg2_corr_perc", corr)
    print("model_inputs_truth_like_cols", truth_like)
    print("deepprime_wt74_status", wt74_status)
    print("wt74_sequence_nonempty", wt74_nonempty)
    print("policy_wt74", policy["tp53_deepprime_wt74"])
    print("consumption_evidence", consumption.get("consumption_evidence"))
    print("public_Tm_replaced", consumption.get("public_Tm_replaced_native_Tm"))
    print("RECOUNT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
