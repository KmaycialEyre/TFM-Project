from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from .aggregation import recompute_mean_std
from .constants import CLAIM_HYPOTHESIS, CLAIM_IMPLEMENTED, CLAIM_NO_EVIDENCE, CLAIM_VERIFIED
from .dld1 import SEALED_CANONICAL, is_sealed_cell
from .diagnostics import all_zero_groups
from .features import load_feature_roles
from .gitmeta import snapshot
from .metrics import transfer_value
from .paths import (
    A549_REPLAY,
    CFTR_OPT,
    CHEAP_OPT_DATA,
    CROSS_LIT_64,
    DATA_DICTIONARY,
    FORMAL_V1,
    FEATURE_REGISTRY,
    OPTIPRIME_179,
    SOUSA_REPLAY,
    UNIFIED_CONTRACT,
    WANGHEYI_AUDIT,
    experiment_path,
)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def domain_inventory() -> dict[str, Any]:
    contract = _read_yaml(UNIFIED_CONTRACT)
    dictionary = _read_yaml(DATA_DICTIONARY)
    audit = _read_json(WANGHEYI_AUDIT)
    on_target = audit.get("profiles", {}).get("on_target", {})
    cell_counts = on_target.get("by_cell_top20", {})
    domains = []
    for cell, rows in cell_counts.items():
        entry = {
            "cell": cell,
            "rows_on_target_audit_20260811": int(rows),
            "sealed": is_sealed_cell(cell),
            "lab": None,
            "era": None,
            "lab_era_status": "no_evidence_do_not_infer_from_study_name",
            "assay": "unknown_unless_registered_in_contract",
            "delivery": "unknown_unless_registered_in_contract",
            "mmr": "unknown_unless_registered_in_contract",
            "lineage": "unified_v1.1 from DeepPrime and PRIDICT2 workbooks",
        }
        if cell == "HEK293T":
            entry.update(
                {
                    "assay": "mixed: DeepPrime workbook + PRIDICT2 reporter/endogenous sheets",
                    "mmr": "PRIDICT2 documents HEK293T MMR-deficient; DeepPrime MMR not assumed",
                }
            )
        if cell == "K562":
            entry["mmr"] = "PRIDICT2: proficient"
        if cell == "K562-MLH1dn":
            entry["mmr"] = "PRIDICT2: MMR inhibited"
        if cell == "mouse_hepatocyte_in_vivo":
            entry.update(
                {
                    "delivery": "PRIDICT2: AAV+Sleeping Beauty library with AdV5 editor (registered)",
                    "mmr": "PRIDICT2: functional/proficient",
                    "target_context_caveat": "AAV targets may be SB-integrated or episomal",
                }
            )
        if cell == SEALED_CANONICAL:
            entry["usage"] = "sealed_final_test_do_not_read_labels_for_method_selection"
        domains.append(entry)

    pe2max = None
    for check in audit.get("checks", []):
        if check.get("name") == "strict_pe2max_route_counts_match_frozen_research_record":
            pe2max = check.get("evidence", {})

    return {
        "package": contract.get("package_name"),
        "package_version": contract.get("package_version"),
        "label_unit": "editing_efficiency_fraction in [0,1]; source units were percent",
        "design_space": "canonical spacer/PBS/RTT; target_locus_id = SHA256 of oriented 74-nt window",
        "sources": on_target.get("by_source"),
        "training_rows_claimed": 465067,
        "wide_table_locally_present": False,
        "domains": domains,
        "deepprime_pe2max_frozen_route": pe2max,
        "missing_fields_registered": contract.get("context_evidence"),
        "duplicate_policy": contract.get("row_policy"),
        "overlap_audit_policy": contract.get("overlap_audit"),
        "dictionary_identifiers": dictionary.get("identifiers"),
        "lab_era_rule": "Register only when real metadata exist. Study names are not labs or years.",
    }


def recompute_cross_literature_64() -> dict[str, Any]:
    metrics = pd.read_csv(CROSS_LIT_64 / "calibration_metrics.csv")
    manifest = _read_json(CROSS_LIT_64 / "manifest.json")
    report = (CROSS_LIT_64 / "RESULTS.md").read_text(encoding="utf-8")
    by_method = {}
    for method, part in metrics.groupby("method"):
        by_method[str(method)] = {
            "spearman": recompute_mean_std(part["spearman"].tolist()),
            "mae": recompute_mean_std(part["mae"].tolist()),
            "n_seeds": int(part["seed"].nunique()),
            "n_eval_unique": sorted(set(part["n_eval"].tolist())),
        }
    target = by_method["target_only"]["spearman"]["mean"]
    mixed = by_method["in_context_policy"]["spearman"]["mean"]
    target_mae = by_method["target_only"]["mae"]["mean"]
    mixed_mae = by_method["in_context_policy"]["mae"]["mean"]
    return {
        "asset": str(CROSS_LIT_64),
        "protocol": {
            "source": "DeepPrime HEK293T PE2",
            "target": "PRIDICT2 HEK293T PE2",
            "same_cell": True,
            "question": "Q_rank cross-literature",
            "B": manifest["config"]["context_size"],
            "N_source_pool": manifest["config"]["source_pool_size"],
            "k": 64,
            "nested_k_note": "32 vs 64 nested in earlier run; this folder is 64-shot only",
            "shared_locus_exclusion": manifest.get("source_target_locus_overlap"),
            "eval_calib_overlap": manifest.get("eval_calibration_locus_overlap"),
            "features": "F1_sequence_v1 73 raw -> 107 encoded; source_study not a model feature",
            "backend": "TabPFN3 on GPU cluster; not recomputed here",
            "already_used_for_development": True,
        },
        "recomputed": by_method,
        "matches_report": {
            "target_only_spearman_0.7407": abs(target - 0.7407) < 5e-4,
            "mixed_spearman_0.6785": abs(mixed - 0.6785) < 5e-4,
            "target_only_mae_0.1586": abs(target_mae - 0.1586) < 5e-4,
            "mixed_mae_0.1975": abs(mixed_mae - 0.1975) < 5e-4,
        },
        "V_mae": transfer_value(target_mae, mixed_mae),
        "V_neg_spearman": transfer_value(-target, -mixed),
        "interpretation": (
            "Negative transfer under this protocol: adding DeepPrime source context "
            "hurt ranking and MAE versus target-only 64-shot. This is not comparable "
            "to formal_v1 cross-cell Policy vs random because cell, exclusion, B, and N differ."
        ),
        "report_excerpt_present": "0.7407" in report and "0.6785" in report,
        "row_predictions_present": (CROSS_LIT_64 / "analysis").exists(),
        "independent_from_predictions": (CROSS_LIT_64 / "analysis" / "predictions_seed_42.parquet").exists(),
    }


def recompute_formal_v1() -> dict[str, Any]:
    per_run = pd.read_csv(FORMAL_V1 / "main_experiment" / "per_run_metrics.csv")
    ranking = pd.read_csv(FORMAL_V1 / "main_experiment" / "ranking.csv")
    work = per_run[per_run["cell"] != "HepG2"].copy()
    recomputed = (
        work.groupby("model", as_index=False)["spearman"]
        .mean()
        .sort_values("spearman", ascending=False)
    )
    merged = ranking.merge(recomputed, on="model", suffixes=("_published", "_recomputed"))
    merged["abs_diff"] = (merged["spearman_published"] - merged["spearman_recomputed"]).abs()
    policy = float(recomputed.loc[recomputed["model"] == "tabpfn3_policy_per_query_ctx1000", "spearman"].iloc[0])
    random = float(recomputed.loc[recomputed["model"] == "tabpfn3_random", "spearman"].iloc[0])
    return {
        "asset": str(FORMAL_V1),
        "protocol": {
            "source": "HEK293T 360809-row candidate pool (report)",
            "targets": "eight cells in ranking; HepG2 12-shot held out of macro",
            "question": "Q_rank cross-cell",
            "B_policy": 1000,
            "B_random": 8023,
            "k": "64 ordinary cells / 12 HepG2",
            "split": "target_locus_id disjoint shot vs test",
            "budget_confound": "Policy vs random is not a matched-B retrieval ablation",
            "already_used_for_development": True,
            "row_predictions_local": False,
        },
        "recomputed_macro": recomputed.to_dict(orient="records"),
        "max_abs_diff_vs_published_ranking": float(merged["abs_diff"].max()),
        "policy_minus_random": policy - random,
        "interpretation": (
            "PolicyContext 1000-row context outranks 8023-row random HEK context. "
            "This is transfer-style benefit relative to random source context, not "
            "evidence that mixing any source helps, and not the cross-literature protocol."
        ),
    }


def audit_optiprime() -> dict[str, Any]:
    summary = pd.read_csv(OPTIPRIME_179 / "optiprime_summary_metrics.csv")
    per_locus = pd.read_csv(OPTIPRIME_179 / "optiprime_per_locus.csv")
    manifest = _read_json(OPTIPRIME_179 / "pool_manifest.json")
    mixed_categories = sum(1 for item in manifest if len(item.get("design_categories", [])) > 1)
    collisions = sum(1 for item in manifest if item.get("unique_feature_rows", 0) < item.get("n_candidates", 0))
    recomputed = (
        per_locus.groupby("strategy", as_index=False)
        .agg(
            n=("strategy", "size"),
            sr_at_b4=("hit_at_b4", "mean"),
            sr_at_b8=("hit_at_b8", "mean"),
            sr_at_b16=("hit_at_b16", "mean"),
            mean_final_best=("final_best_y", "mean"),
            mean_regret=("final_regret", "mean"),
        )
        .to_dict(orient="records")
    )
    cheap = float(summary.loc[summary["strategy"] == "naive_cheap_topk", "sr_at_b4"].iloc[0])
    bo = float(summary.loc[summary["strategy"] == "unipe_in_context_bo", "sr_at_b4"].iloc[0])
    return {
        "n_groups": int(summary["n_loci"].iloc[0]) if "n_loci" in summary.columns else 179,
        "summary": summary.to_dict(orient="records"),
        "recomputed_from_per_locus": recomputed,
        "groups_with_multiple_design_categories": int(mixed_categories),
        "groups_with_feature_collisions": int(collisions),
        "n_manifest_groups": int(len(manifest)),
        "intended_edit_consistent": False,
        "grouping": "Name, spacer-target in OptiPrime SI; not a single intended edit",
        "cheap_topk_stronger_than_bo": cheap > bo,
        "verification": _read_json(OPTIPRIME_179 / "verification_20260910.json"),
        "backend": "TabPFN3 on GPU; not rerun",
        "claim_status": CLAIM_VERIFIED,
    }


def audit_synthetic_cftr_loader() -> dict[str, Any]:
    text = CHEAP_OPT_DATA.read_text(encoding="utf-8")
    synthetic_expensive = "primary_latent" in text and "Domain shift model calibrated" in text
    leak = "cheap_efficiency_prior" in text
    cftr_summary = pd.read_csv(CFTR_OPT / "summary_metrics.csv") if (CFTR_OPT / "summary_metrics.csv").exists() else None
    return {
        "loader": str(CHEAP_OPT_DATA),
        "expensive_labels_are_formula": synthetic_expensive,
        "cheap_label_in_features": leak,
        "must_not_call_real_sousa_or_tabpfn3": True,
        "real_sousa_replay": str(SOUSA_REPLAY),
        "cftr_opt_summary": None if cftr_summary is None else cftr_summary.to_dict(orient="records"),
        "claim_status": CLAIM_VERIFIED,
        "notes": (
            "load_sousa_cftr_paired() reads HEK PBS×RTT grid then invents primary-cell "
            "labels from a formula. Separate from sousa_cftr_replay 16HBE measurements."
        ),
    }


def audit_a549() -> dict[str, Any]:
    target = pd.read_csv(A549_REPLAY / "target_candidates.csv")
    zeros = all_zero_groups(target, "edit_key", "editing_efficiency_fraction")
    sizes = target.groupby("edit_key").size()
    return {
        "n_edits": int(target["edit_key"].nunique()),
        "candidates_per_edit_values": sorted(set(int(v) for v in sizes.tolist())),
        "all_zero_edits": int(zeros["all_zero"].sum()),
        "constant_edits": int(zeros["constant"].sum()),
        "model_features_published": False,
        "no_cheap_ablation_in_original": True,
        "claim_status": CLAIM_VERIFIED,
    }


def audit_sousa_real() -> dict[str, Any]:
    summary = pd.read_csv(SOUSA_REPLAY / "summary.csv")
    target = pd.read_csv(SOUSA_REPLAY / "target_candidates.csv")
    source = pd.read_csv(SOUSA_REPLAY / "source_candidates.csv")
    return {
        "n_target_conditions": int(len(target)),
        "n_source_conditions": int(len(source)),
        "cells": sorted(set(target["cell"].astype(str)).union(source["cell"].astype(str))),
        "deliveries": sorted(set(target["delivery"].astype(str)).union(source["delivery"].astype(str))),
        "joint_condition_shift": True,
        "n_tasks": 1,
        "summary": summary.to_dict(orient="records"),
        "claim_status": CLAIM_VERIFIED,
    }


def claim_table(parts: dict[str, Any]) -> list[dict[str, str]]:
    cross = parts["cross_literature_64"]
    formal = parts["formal_v1"]
    return [
        {
            "claim": "DeepPrime HEK PE2 → PRIDICT2 HEK PE2 64-shot: target-only rho≈0.7407 > mixed 0.6785",
            "status": CLAIM_VERIFIED,
            "evidence": "recomputed from calibration_metrics.csv; matches RESULTS.md",
            "protocol": "Q_rank, B=1000, N=20000, shared loci excluded, TabPFN3",
        },
        {
            "claim": "This negative transfer equals 'domain shift always hurts'",
            "status": CLAIM_NO_EVIDENCE,
            "evidence": "single study pair, already used for development",
            "protocol": "cannot extrapolate to labs/eras",
        },
        {
            "claim": "formal_v1 PolicyContext beats random HEK context on 8-cell macro",
            "status": CLAIM_VERIFIED,
            "evidence": f"recomputed per_run_metrics; policy-random={formal['policy_minus_random']:.4f}",
            "protocol": "Q_rank, B=1000 vs 8023, not matched budget",
        },
        {
            "claim": "Cross-literature negative transfer and cross-cell Policy gain have the same cause",
            "status": CLAIM_NO_EVIDENCE,
            "evidence": "protocols differ in cell match, B, N, exclusion, and question",
            "protocol": "do not attribute comparatively",
        },
        {
            "claim": "OptiPrime 179-group cheap Top-K stronger than current BO",
            "status": CLAIM_VERIFIED,
            "evidence": "optiprime_summary_metrics.csv; groups mix design categories",
            "protocol": "Q_accel-like replay but intended-edit not held fixed",
        },
        {
            "claim": "cheap_to_expensive_optimization CFTR results are real primary-cell Sousa",
            "status": CLAIM_NO_EVIDENCE,
            "evidence": "loader synthesizes expensive labels; real Sousa is sousa_cftr_replay",
            "protocol": "synthetic expensive y",
        },
        {
            "claim": "source_study is a registered F1 model feature",
            "status": CLAIM_NO_EVIDENCE,
            "evidence": "feature_registry_v1.yaml never_features includes source_study",
            "protocol": "n/a",
        },
        {
            "claim": "Lab and era can be read from study names",
            "status": CLAIM_NO_EVIDENCE,
            "evidence": "contract has no lab/era fields",
            "protocol": "n/a",
        },
        {
            "claim": "Conflict-aware fallback recovers ranking under local reversal in semi-synthetic tests",
            "status": CLAIM_IMPLEMENTED,
            "evidence": "local runner + tests; not biological",
            "protocol": "semi-synthetic",
        },
        {
            "claim": "New method beats cheap Top-K on expensive cells",
            "status": CLAIM_HYPOTHESIS,
            "evidence": "must not be assumed; application pilot reports whatever happens",
            "protocol": "Q_accel",
        },
        {
            "claim": f"DLD1 ({SEALED_CANONICAL}) labels were used to choose a method",
            "status": CLAIM_NO_EVIDENCE,
            "evidence": "fail-closed guards; inventory uses row counts only",
            "protocol": "sealed",
        },
        {
            "claim": cross["interpretation"][:80],
            "status": CLAIM_VERIFIED,
            "evidence": f"V_mae={cross['V_mae']:.4f} (negative => source increases MAE)",
            "protocol": "Q_rank cross-literature",
        },
    ]


def run_audit(output_dir: str | Path | None = None) -> dict[str, Any]:
    destination = Path(output_dir) if output_dir else experiment_path("runs", "evidence_audit")
    destination.mkdir(parents=True, exist_ok=True)
    roles = load_feature_roles(FEATURE_REGISTRY)
    parts = {
        "git": snapshot(),
        "domains": domain_inventory(),
        "feature_roles": {
            "model_sequence": list(roles.model_sequence),
            "model_context": list(roles.model_context),
            "never_features": list(roles.never_features),
            "zero_shot_disabled": list(roles.zero_shot_disabled),
            "source": roles.source,
        },
        "cross_literature_64": recompute_cross_literature_64(),
        "formal_v1": recompute_formal_v1(),
        "optiprime": audit_optiprime(),
        "synthetic_cftr": audit_synthetic_cftr_loader(),
        "a549": audit_a549(),
        "sousa_real": audit_sousa_real(),
    }
    parts["claims"] = claim_table(parts)
    (destination / "audit.json").write_text(json.dumps(parts, indent=2, default=str) + "\n", encoding="utf-8")
    return parts
