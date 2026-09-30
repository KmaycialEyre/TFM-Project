#!/usr/bin/env python3
"""Generate S10 Agent B YAML (and a sequence-free eligibility parquet).

Not a model run. Not a fit. Not S11 native execution. Does not copy Feat8,
FASTQ, xlsx, or weight files. Does not overwrite S09 data-scope rows.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent

DATE = "2026-09-30"
ELIG_VERSION = "ELIG.S10.model.v0"
PROTOCOL_ID = "PROT.S08.draft"
K_REPORT = [1, 3, 5]

B1 = "S01.ST.B1.exact_edit_candidate_selection"
B2 = "S01.ST.B2.matched_endpoint_precise_edit_prediction"
INS = "S01.ST.INS.relative_insertion_abundance"
B3 = "S01.ST.B3.cross_cell_editor_source_regime"
B4 = "S01.ST.B4.fixed_support_information_budget"
B5 = "S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime"
B6P = "S01.ST.B6.product_purity"
B6O = "S01.ST.B6.offtarget_risk"
B7 = "S01.ST.B7.scheme_or_ngRNA_selection"
R0 = "S01.ST.R0.native_replay_access_check"

PRIORITY = [
    "intrinsic_capability_limit",
    "data_missing",
    "endpoint_unidentifiable",
    "exposure_disqualified",
    "asset_unavailable",
    "adapter_input_bug",
    "adapter_output_gap",
    "executor_error",
    "native_abstention",
    "unknown",
]

PKG_TP53 = "BM.S09.cand.TP53.D16"
PKG_INS = "BM.S09.cand.INS.MinsePIE"
PKG_DIV = "BM.S09.cand.Diverse.B1"
PKG_CV = "SRC.S06.ClinVar.Feat8"

S09_SNAPSHOTS = {
    "s09_formal_readme": "S09_基准包构建与数据侧验收/README.md",
    "s09_packages": [
        "S09_基准包构建与数据侧验收/packages/BM.S09.cand.TP53.D16/v0/",
        "S09_基准包构建与数据侧验收/packages/BM.S09.cand.INS.MinsePIE/v0/",
        "S09_基准包构建与数据侧验收/packages/BM.S09.cand.Diverse.B1/v0/",
    ],
    "s09_does_not_copy_feat8": True,
    "feat8_sha256": "7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263",
    "feat8_bytes": 100178352,
    "feat8_copied": False,
    "s09_draft_snapshots_cited_not_copied": [
        "S09_基准包构建与数据侧验收/_drafts/A/snapshots/",
        "S09_基准包构建与数据侧验收/_drafts/B/snapshots/",
    ],
    "does_not_overwrite_s09_scope_data_rows": True,
}


YAML_HEADER = """# S10 Agent B 草稿。日期 2026-09-30。decision 仅提案/未验证。
# 只新建于 _drafts/B/。未改 S01–S09、指南、架构图、可行性审计、baselines、其他 workspace。
# 未读目录名含 v1.0 的旧版。未 git commit。未跑模型、未下载权重、未数值拟合。
# 未复制 Feat8 / FASTQ / xlsx / pt / pkl / sav，未把 S09 parquet 整包拷入。
# 静态匹配 ≠ 原生运行已通过。S_m 本步不取得。task_eligible 不得 true。
# C_task / C_end 未核定。k=[1,3,5]。delta=null。fit_executed=false。
"""


def dump_yaml(path: Path, obj) -> None:
    body = yaml.safe_dump(
        obj,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
        width=96,
    )
    path.write_text(YAML_HEADER + body, encoding="utf-8")



# ---------------------------------------------------------------------------
# Variant registry (S02 IDs only)
# ---------------------------------------------------------------------------

VARIANTS = [
    {
        "model_family_id": "DeepPrime",
        "model_variant_id": "DeepPrime.GuideRNA_existing",
        "role": "existing_scorer_efficiency",
        "generator": False,
        "b1": True,
        "b2": True,
        "ins": False,
        "needs_wt74": True,
        "weights_announced": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "DeepPrimeGuideRNA_ensemble_score",
                "output_kind": "ranking_score",
                "output_target": "precise_edit_efficiency_score",
                "unit": "native_score_exp_mean_minus_1_or_softplus_unfrozen",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "DeepPrime",
        "model_variant_id": "DeepPrime.DeepPrime_generate",
        "role": "generator",
        "generator": True,
        "b1": False,
        "b2": False,
        "ins": False,
        "needs_wt74": True,
        "weights_announced": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "DeepPrime_generate_candidate_table",
                "output_kind": "design_proposals",
                "output_target": "pegRNA_design_space",
                "unit": "design_table_plus_optional_score",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "DeepPrime",
        "model_variant_id": "DeepPrime.base_and_FT_family",
        "role": "existing_scorer_efficiency",
        "generator": False,
        "b1": True,
        "b2": True,
        "ins": False,
        "needs_wt74": True,
        "weights_announced": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "DeepPrime_base_or_FT_checkpoint_score",
                "output_kind": "ranking_score",
                "output_target": "precise_edit_efficiency_score",
                "unit": "native_score_transform_must_match_checkpoint",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "DeepPrime",
        "model_variant_id": "DeepPrime.Off_specified_site",
        "role": "offtarget_scorer",
        "generator": False,
        "b1": False,
        "b2": False,
        "ins": False,
        "needs_wt74": True,
        "weights_announced": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "DeepPrimeOff_specified_site_score",
                "output_kind": "ranking_score",
                "output_target": "predicted_off_target_editing_efficiency",
                "unit": "native_offtarget_score",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "PRIDICT",
        "model_variant_id": "PRIDICT.v1_intended_unintended_unedited",
        "role": "existing_scorer_three_class",
        "generator": False,
        "b1": True,
        "b2": True,
        "ins": False,
        "needs_p2_window": False,
        "window_unknown": True,
        "weights_announced": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "p_intended",
                "output_kind": "class_probability",
                "output_target": "intended_product_fraction",
                "unit": "probability_not_accepted_absolute_percent",
                "absolute_rate_without_calibration": False,
            },
            {
                "native_head": "p_unintended",
                "output_kind": "class_probability",
                "output_target": "unintended_product_fraction",
                "unit": "probability",
                "absolute_rate_without_calibration": False,
            },
            {
                "native_head": "p_no_edit",
                "output_kind": "class_probability",
                "output_target": "unedited_fraction",
                "unit": "probability",
                "absolute_rate_without_calibration": False,
            },
            {
                "native_head": "derived_purity_E_over_E_plus_I",
                "output_kind": "expected_fraction",
                "output_target": "product_purity",
                "unit": "derived_ratio",
                "absolute_rate_without_calibration": False,
                "derived": True,
                "emitted_this_step": False,
            },
        ],
    },
    {
        "model_family_id": "PRIDICT2",
        "model_variant_id": "PRIDICT2.deeppridict_existing_candidate",
        "role": "existing_scorer_efficiency",
        "generator": False,
        "b1": True,
        "b2": True,
        "ins": False,
        "needs_p2_window": True,
        "weights_announced": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "HEK293T_MMRminus_relative_score",
                "output_kind": "ranking_score",
                "output_target": "library_relative_precise_edit",
                "unit": "relative_score_not_absolute_percent",
                "absolute_rate_without_calibration": False,
            },
            {
                "native_head": "K562_MMRplus_relative_score",
                "output_kind": "ranking_score",
                "output_target": "library_relative_precise_edit",
                "unit": "relative_score_not_absolute_percent",
                "absolute_rate_without_calibration": False,
            },
        ],
    },
    {
        "model_family_id": "PRIDICT2",
        "model_variant_id": "PRIDICT2.pegRNA_design_generate",
        "role": "generator",
        "generator": True,
        "b1": False,
        "b2": False,
        "ins": False,
        "needs_p2_window": True,
        "weights_announced": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "pegRNA_design_generate",
                "output_kind": "design_proposals",
                "output_target": "pegRNA_ngRNA_optional_oligos",
                "unit": "design_table",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "DeepPE",
        "model_variant_id": "DeepPE.quantification_scripts",
        "role": "not_predictor",
        "generator": False,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_announced": False,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "quantification_scripts",
                "output_kind": "measurement_not_prediction",
                "output_target": "experimental_efficiency_quantification",
                "unit": "not_a_model_score",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "DeepPE",
        "model_variant_id": "DeepPE.DeepPE_score",
        "role": "existing_scorer_efficiency",
        "generator": False,
        "b1": True,
        "b2": True,
        "ins": False,
        "needs_deeppe_window": True,
        "weights_announced": False,
        "weights_unknown": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "DeepPE_prediction_score",
                "output_kind": "ranking_score",
                "output_target": "PE2_efficiency_score",
                "unit": "native_score",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "DeepPE",
        "model_variant_id": "DeepPE.PE_type",
        "role": "existing_scorer_ranking",
        "generator": False,
        "b1": True,
        "b2": False,
        "ins": False,
        "needs_deeppe_window": True,
        "weights_unknown": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "PE_type_prediction_score",
                "output_kind": "ranking_score",
                "output_target": "edit_type_ranking_score",
                "unit": "native_score",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "DeepPE",
        "model_variant_id": "DeepPE.PE_position",
        "role": "existing_scorer_ranking",
        "generator": False,
        "b1": True,
        "b2": False,
        "ins": False,
        "needs_deeppe_window": True,
        "weights_unknown": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "PE_position_prediction_score",
                "output_kind": "ranking_score",
                "output_target": "edit_position_ranking_score",
                "unit": "native_score",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "OptiPrime",
        "model_variant_id": "OptiPrime.PREDICT_PE",
        "role": "existing_scorer_efficiency",
        "generator": False,
        "b1": True,
        "b2": True,
        "ins": False,
        "weights_announced": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "predicted_editing_percent_100_c6_t",
                "output_kind": "expected_fraction",
                "output_target": "ode_endpoint_editing_percent",
                "unit": "percent_100_times_c6_t_not_corr_perc",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "OptiPrime",
        "model_variant_id": "OptiPrime.DESIGN_PE",
        "role": "generator",
        "generator": True,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_announced": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "DESIGN_PE_proposals",
                "output_kind": "design_proposals",
                "output_target": "scheme_proposals",
                "unit": "design_table_plus_predicted_percent",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "MinsePIE",
        "model_variant_id": "MinsePIE.relative_insertion",
        "role": "ins_only",
        "generator": False,
        "b1": False,
        "b2": False,
        "ins": True,
        "weights_announced": True,
        "cell_input": "mmr_encoded_if_known",
        "heads": [
            {
                "native_head": "zscore_relative_insertion",
                "output_kind": "ranking_score",
                "output_target": "relative_insertion_abundance",
                "unit": "zscore_not_absolute_efficiency",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "OPED",
        "model_variant_id": "OPED.predict_core",
        "role": "existing_scorer_ranking",
        "generator": False,
        "b1": True,
        "b2": False,
        "ins": False,
        "weights_announced": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "oped_editing_score",
                "output_kind": "ranking_score",
                "output_target": "pegRNA_ranking_score",
                "unit": "native_score_ranking_only",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "OPED",
        "model_variant_id": "OPED.design_or_web",
        "role": "generator",
        "generator": True,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_unknown": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "OPED_web_or_rule_designs",
                "output_kind": "design_proposals",
                "output_target": "ranked_pegRNA_combinations",
                "unit": "design_table",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "EasyPrime",
        "model_variant_id": "EasyPrime.PE2_score",
        "role": "existing_scorer_efficiency",
        "generator": False,
        "b1": True,
        "b2": True,
        "ins": False,
        "needs_rawx": True,
        "weights_announced": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "predicted_PE2_efficiency",
                "output_kind": "ranking_score",
                "output_target": "PE2_efficiency",
                "unit": "native_predicted_efficiency",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "EasyPrime",
        "model_variant_id": "EasyPrime.PE3_combo_and_generate",
        "role": "pe3_combo",
        "generator": True,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_announced": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "predicted_PE3_combo_efficiency",
                "output_kind": "ranking_score",
                "output_target": "PE3_pegRNA_ngRNA_combo",
                "unit": "native_predicted_efficiency",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "PrimeNet",
        "model_variant_id": "PrimeNet.with_epigenetics",
        "role": "existing_scorer_three_class",
        "generator": False,
        "b1": True,
        "b2": True,
        "ins": False,
        "needs_epigenetics": True,
        "weights_announced": True,
        "weights_corrupted_zip": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "valid_unedited_erroneous",
                "output_kind": "class_probability",
                "output_target": "three_class_editing_outcomes",
                "unit": "class_fractions_not_other_model_indices",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "PrimeNet",
        "model_variant_id": "PrimeNet.no_epigenetics",
        "role": "existing_scorer_efficiency",
        "generator": False,
        "b1": True,
        "b2": True,
        "ins": False,
        "needs_epigenetics": False,
        "weights_announced": True,
        "cell_input": "routing_only",
        "heads": [
            {
                "native_head": "PrimeNet_no_epigenetics_head",
                "output_kind": "ranking_score",
                "output_target": "editing_score_contract_unverified_vs_three_class",
                "unit": "unknown_until_head_verified",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "ePRIDICT",
        "model_variant_id": "ePRIDICT.light",
        "role": "chromatin_scorer",
        "generator": False,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_announced": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "epridict_score_light",
                "output_kind": "ranking_score",
                "output_target": "chromatin_editability",
                "unit": "epridict_score_and_genome_percentile",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "ePRIDICT",
        "model_variant_id": "ePRIDICT.full",
        "role": "chromatin_scorer",
        "generator": False,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_announced": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "epridict_score_full",
                "output_kind": "ranking_score",
                "output_target": "chromatin_editability",
                "unit": "epridict_score_full_tracks",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "PrimeDesign",
        "model_variant_id": "PrimeDesign.rule_generate",
        "role": "generator",
        "generator": True,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_announced": False,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "PrimeDesign_rule_generate",
                "output_kind": "design_proposals",
                "output_target": "pegRNA_ngRNA_designs",
                "unit": "design_table_CFD_is_not_PE_efficiency",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "SimpleFixedReference",
        "model_variant_id": "SimpleFixed.R_random_equal_prob_without_replacement",
        "role": "baseline_b1",
        "generator": False,
        "b1": True,
        "b2": False,
        "ins": False,
        "weights_announced": False,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "closed_form_random_best_at_k",
                "output_kind": "ranking_score",
                "output_target": "equal_probability_selection_reference",
                "unit": "analytic_expectation_not_PE_efficiency",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "SimpleFixedReference",
        "model_variant_id": "SimpleFixed.R_public_hash_order",
        "role": "baseline_b1",
        "generator": False,
        "b1": True,
        "b2": False,
        "ins": False,
        "weights_announced": False,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "frozen_public_hash_order",
                "output_kind": "ranking_score",
                "output_target": "within_group_order",
                "unit": "deterministic_order",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "SimpleFixedReference",
        "model_variant_id": "SimpleFixed.R_geometry_heuristic_v0",
        "role": "baseline_b1",
        "generator": False,
        "b1": True,
        "b2": False,
        "ins": False,
        "weights_announced": False,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "geometry_heuristic_v0",
                "output_kind": "ranking_score",
                "output_target": "within_group_geometry_score",
                "unit": "heuristic_score_interval_unfrozen",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "TFM",
        "model_variant_id": "TFM.unpublished_ordinary_baseline",
        "role": "unknown_capability",
        "generator": False,
        "b1": False,
        "b2": False,
        "ins": False,
        "capability_unknown": True,
        "weights_announced": False,
        "cell_input": "unknown_not_ignored",
        "heads": [
            {
                "native_head": "unknown",
                "output_kind": "unknown",
                "output_target": "unknown",
                "unit": "unknown",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "DeepPrime6",
        "model_variant_id": "DeepPrime6.candidate",
        "role": "unknown_capability",
        "generator": False,
        "b1": False,
        "b2": False,
        "ins": False,
        "capability_unknown": True,
        "weights_unknown": True,
        "cell_input": "unknown_not_ignored",
        "heads": [
            {
                "native_head": "unknown",
                "output_kind": "unknown",
                "output_target": "unknown",
                "unit": "unknown",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "DeepPrime7",
        "model_variant_id": "DeepPrime7.candidate",
        "role": "unknown_capability",
        "generator": False,
        "b1": False,
        "b2": False,
        "ins": False,
        "capability_unknown": True,
        "weights_unknown": True,
        "cell_input": "unknown_not_ignored",
        "heads": [
            {
                "native_head": "unknown",
                "output_kind": "unknown",
                "output_target": "unknown",
                "unit": "unknown",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "NYGenomePrimeEdit",
        "model_variant_id": "NYGenome.ClinVar_design_tool",
        "role": "generator",
        "generator": True,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_announced": False,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "NYGenome_ClinVar_design_catalog",
                "output_kind": "design_proposals",
                "output_target": "designed_unmeasured_pegRNA",
                "unit": "design_table_PBS13_RTT16_NGG_space",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "PrimeVar",
        "model_variant_id": "PrimeVar.design_database",
        "role": "generator",
        "generator": True,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_announced": False,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "PrimeVar_design_database",
                "output_kind": "design_proposals",
                "output_target": "designed_unmeasured_catalog",
                "unit": "design_entries_not_observations",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "PRIMEDel",
        "model_variant_id": "PRIMEDel.paired_guide_generate",
        "role": "generator",
        "generator": True,
        "b1": False,
        "b2": False,
        "ins": False,
        "weights_unknown": True,
        "cell_input": "none_unconditioned_ok",
        "heads": [
            {
                "native_head": "PRIMEDel_paired_design",
                "output_kind": "design_proposals",
                "output_target": "paired_prime_editing_design",
                "unit": "joint_design_not_two_single_guide_truths",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
    {
        "model_family_id": "PrimeNet",
        "model_variant_id": "PrimeNet.retrain_other_models_not_native",
        "role": "not_native_retrain",
        "generator": False,
        "b1": False,
        "b2": False,
        "ins": False,
        "capability_unknown": True,
        "weights_unknown": True,
        "cell_input": "unknown_not_ignored",
        "heads": [
            {
                "native_head": "retrained_third_party_directories",
                "output_kind": "unknown",
                "output_target": "not_original_DeepPE_PRIDICT_DeepPrime",
                "unit": "unknown",
                "absolute_rate_without_calibration": False,
            }
        ],
    },
]

PACKAGES = [
    {
        "candidate_package_id": PKG_TP53,
        "materialized": True,
        "source_family_id": "SF.TP53.GOULD2024",
        "tasks": [B1, B2],
        "endpoint_b1": "EC.TP53.D16.unfiltered_counts.v0",
        "endpoint_b2": "EC.TP53.D16.unfiltered_counts.v0",
        "n_groups_ge2": "clue_3740_not_accepted_N",
        "b1_groups_ready": False,
        "b2_layer1": "可直接纳入",
        "has_wt74": False,
        "has_p2_99nt": False,
        "has_deeppe_47nt": False,
        "query_independence_default": "共同未见未认证",
        "notes": "60 nt WT_sensor; DeepPrime 74 nt required_missing_wt74 not data_missing",
    },
    {
        "candidate_package_id": PKG_INS,
        "materialized": True,
        "source_family_id": "SF.MINSEPIE.KOEPPEL2023",
        "tasks": [INS],
        "endpoint_ins": "EC.MINSEPIE.RESULTS.percIns.v0",
        "b1_groups_ready": False,
        "query_independence_default": "来源内",
        "notes": "INS only; not B1/B2; do not affine into B2",
    },
    {
        "candidate_package_id": PKG_DIV,
        "materialized": True,
        "source_family_id": "SF.PRIDICT2.MATHIS2024",
        "tasks": [B1],
        "endpoint_b1": None,
        "n_groups_ge2": 0,
        "b1_groups_ready": False,
        "metric_defined": False,
        "package_kind": "explicit_block",
        "query_independence_default": "当前不合格",
        "notes": "conservative full window B1 n_groups=0; endpoint_unidentifiable",
    },
    {
        "candidate_package_id": PKG_CV,
        "materialized": False,
        "source_family_id": "SF.DEEPPRIME.YU2023",
        "tasks": [B1, B2],
        "endpoint_b1": "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0",
        "endpoint_b2": "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0",
        "n_groups_ge2": "unknown_not_certified",
        "b1_groups_ready": False,
        "b2_layer1": "可直接纳入",
        "has_wt74": True,
        "has_p2_99nt": False,
        "query_independence_default": "来源内",
        "notes": "S06 registered; not an S09 materialized package; Feat8 cited by hash only",
    },
]


def pick_primary(reasons: list[str], forbidden: set[str] | None = None) -> str | None:
    forbidden = forbidden or set()
    for r in PRIORITY:
        if r in reasons and r not in forbidden:
            return r
    return None


def task_capability(v: dict, task: str) -> str:
    if v.get("capability_unknown"):
        return "unknown"
    if task == B1:
        return "yes" if v.get("b1") else "no"
    if task == B2:
        return "yes" if v.get("b2") else "no"
    if task == INS:
        return "yes" if v.get("ins") else "no"
    return "no"


def decide_row(v: dict, pkg: dict, task: str) -> dict:
    vid = v["model_variant_id"]
    pid = pkg["candidate_package_id"]
    cap = task_capability(v, task)
    reasons_u: list[str] = []
    reasons_r: list[str] = []
    reasons_s: list[str] = []
    coexisting: list[str] = []
    input_reason = None
    adapter_gap = False
    forbidden_primary: list[str] = []
    note_parts: list[str] = []

    # --- U ---
    u_listing = "out_of_capability"
    in_u: bool | str
    if cap == "unknown":
        u_listing = "unknown"
        in_u = "unknown"
        reasons_u.append("unknown")
        note_parts.append("capability_unknown_keep_in_U_listing")
    elif pid == PKG_DIV and task == B1:
        if cap == "yes":
            u_listing = "out_of_instance"
            in_u = False
            reasons_u.append("endpoint_unidentifiable")
            note_parts.append("Diverse_B1_n_groups_0_not_engineering")
        else:
            u_listing = "out_of_capability"
            in_u = False
            reasons_u.append("intrinsic_capability_limit")
            coexisting.append("endpoint_unidentifiable")
            note_parts.append("no_B1_head_and_package_has_zero_groups")
    elif pid == PKG_CV and vid.startswith("PRIDICT2.") and task in (B1, B2):
        u_listing = "out_of_instance"
        in_u = False
        reasons_u.append("exposure_disqualified")
        note_parts.append("ClinVar_not_PRIDICT2_new_supervision_or_joint_unseen")
        note_parts.append("author_Test_Fold_does_not_create_verified_unseen")
    elif cap == "no":
        u_listing = "out_of_capability"
        in_u = False
        reasons_u.append("intrinsic_capability_limit")
        if v.get("generator") and task in (B1, B2, INS):
            note_parts.append("generator_not_existing_candidate_scorer")
        if vid == "MinsePIE.relative_insertion" and task in (B1, B2):
            note_parts.append("MinsePIE_INS_only_no_affine_into_B2")
        if vid == "DeepPE.quantification_scripts":
            note_parts.append("quantification_is_not_a_predictor")
    else:
        u_listing = "in_capability"
        in_u = True

    # --- R (only meaningful if in U) ---
    in_r = False
    if in_u is True:
        if pid == PKG_TP53 and v.get("needs_wt74"):
            input_reason = "required_missing_wt74"
            reasons_r.append("unknown")
            forbidden_primary.extend(["data_missing", "intrinsic_capability_limit"])
            note_parts.append("TP53_60nt_ignored_by_model_74nt_required_missing_not_data_missing")
            note_parts.append("do_not_exclude_DeepPrime_family_from_U")
        elif pid == PKG_TP53 and v.get("needs_p2_window"):
            input_reason = "required_missing_native_window"
            reasons_r.append("unknown")
            forbidden_primary.append("data_missing")
            note_parts.append("TP53_60nt_ignored_by_PRIDICT2_no_pad_to_99nt")
        elif pid == PKG_TP53 and v.get("window_unknown"):
            input_reason = "required_missing_native_window"
            reasons_r.append("unknown")
            forbidden_primary.append("data_missing")
            note_parts.append("PRIDICT_v1_window_file_level_unknown")
        elif pid == PKG_TP53 and v.get("needs_deeppe_window"):
            input_reason = "required_missing_native_window"
            reasons_r.append("unknown")
            forbidden_primary.extend(["data_missing", "intrinsic_capability_limit"])
            note_parts.append("DeepPE_47nt_cannot_borrow_60_74_or_99")
        elif pid == PKG_TP53 and v.get("needs_epigenetics"):
            reasons_r.append("data_missing")
            note_parts.append("DNase_methylation_at_physical_edit_locus_absent_sensor_coord_ignored")
        elif pid == PKG_TP53 and task == B1 and not pkg.get("b1_groups_ready"):
            reasons_r.append("unknown")
            note_parts.append("B1_groups_need_deterministic_recovery_not_accepted_N")
            if vid.startswith("SimpleFixed."):
                note_parts.append("SimpleFixed_does_not_need_74nt")
            if vid == "OptiPrime.PREDICT_PE":
                adapter_gap = True
                note_parts.append("Gould_PBS_RTT_recoverable_adapter_gap_is_engineering")
            if vid == "EasyPrime.PE2_score":
                adapter_gap = True
                note_parts.append("component_facts_may_exist_rawX_not_connected")
            if vid == "SimpleFixed.R_geometry_heuristic_v0":
                note_parts.append("geometry_from_recovered_sequence_S08_intervals_unfrozen")
        elif pid == PKG_TP53 and task == B2:
            if vid in (
                "DeepPrime.GuideRNA_existing",
                "DeepPrime.base_and_FT_family",
            ):
                # needs_wt74 already handled
                pass
            elif vid == "OptiPrime.PREDICT_PE":
                reasons_r.append("unknown")
                adapter_gap = True
                note_parts.append("100_c6_t_not_corr_perc_no_joint_MAE")
                note_parts.append("independence_共同未见未认证_not_verified_unseen")
                note_parts.append("weights_missing_do_not_shrink_R_but_R_not_ready_here")
            elif vid == "EasyPrime.PE2_score":
                reasons_r.append("unknown")
                adapter_gap = True
                note_parts.append("PE2_predicted_vs_corr_perc_denominators_differ")
                note_parts.append("independence_uncertified")
            elif vid == "PrimeNet.no_epigenetics":
                reasons_r.append("unknown")
                note_parts.append("output_contract_vs_three_class_unknown_window_unverified")
            elif vid == "OPED.predict_core":
                # ranking only should not be in U for B2; if here, treat as no
                reasons_r.append("unknown")
            else:
                reasons_r.append("unknown")
                note_parts.append("B2_matched_endpoint_or_independence_not_ready")
        elif pid == PKG_INS and vid == "MinsePIE.relative_insertion":
            in_r = True
            adapter_gap = True
            reasons_s.append("asset_unavailable")
            reasons_s.append("adapter_input_bug")
            note_parts.append("native_percIns_facts_encodable_sav_ViennaRNA_missing_not_capability_out")
        elif pid == PKG_CV and task == B2 and vid in (
            "DeepPrime.GuideRNA_existing",
            "DeepPrime.base_and_FT_family",
        ):
            in_r = True
            adapter_gap = True
            reasons_s.append("asset_unavailable")
            reasons_s.append("adapter_input_bug")
            note_parts.append("Feat8_WT74_PBS_RTT_source_facts_sufficient")
            note_parts.append("adapter_unwritten_is_engineering_not_data_missing")
            note_parts.append("Fold_Test_not_verified_unseen")
            note_parts.append("missing_weights_do_not_shrink_R")
        elif pid == PKG_CV and task == B1 and vid in (
            "DeepPrime.GuideRNA_existing",
            "DeepPrime.base_and_FT_family",
        ):
            reasons_r.append("unknown")
            adapter_gap = True
            note_parts.append("74nt_facts_sufficient_groups_not_certified")
            note_parts.append("adapter_gap_is_engineering")
        elif pid == PKG_CV and v.get("needs_p2_window"):
            # PRIDICT2 already out of U
            reasons_r.append("exposure_disqualified")
        elif pid == PKG_CV and v.get("needs_deeppe_window"):
            input_reason = "required_missing_native_window"
            reasons_r.append("unknown")
            forbidden_primary.append("data_missing")
            note_parts.append("cannot_borrow_Feat8_74nt_as_DeepPE_47nt")
        elif pid == PKG_CV and v.get("window_unknown"):
            input_reason = "required_missing_native_window"
            reasons_r.append("unknown")
            forbidden_primary.append("data_missing")
        elif pid == PKG_CV and v.get("needs_epigenetics"):
            reasons_r.append("data_missing")
            note_parts.append("Feat8_WT74_is_not_a_genome_locus_for_epigenetics")
        elif pid == PKG_CV and vid.startswith("SimpleFixed.") and task == B1:
            reasons_r.append("unknown")
            note_parts.append("ClinVar_B1_groups_not_certified")
        elif pid == PKG_CV and task == B2:
            reasons_r.append("unknown")
            if vid == "OptiPrime.PREDICT_PE":
                adapter_gap = True
                note_parts.append("OptiPrime_ClinVar_exposure_unknown_independence_uncertified")
            elif vid == "EasyPrime.PE2_score":
                adapter_gap = True
                note_parts.append("EasyPrime_member_level_exposure_unknown")
            else:
                note_parts.append("in_source_for_this_variant_not_certified")
        else:
            reasons_r.append("unknown")

        if in_r:
            pass
        elif reasons_r:
            in_r = False
        else:
            in_r = False
            reasons_r.append("unknown")

        if v.get("weights_announced") or v.get("weights_unknown") or v.get("weights_corrupted_zip"):
            if "asset_unavailable" not in reasons_s:
                coexisting.append("asset_unavailable")
            if in_r and "asset_unavailable" not in reasons_s:
                reasons_s.append("asset_unavailable")
        if adapter_gap:
            coexisting.append("adapter_gap_is_engineering")
            if in_r:
                if "adapter_input_bug" not in reasons_s:
                    reasons_s.append("adapter_input_bug")
        if v.get("needs_rawx") and in_u is True and pid != PKG_DIV:
            adapter_gap = True
            coexisting.append("adapter_gap_is_engineering")
            note_parts.append("rawX_blocked_is_not_source_table_ineligible")

    elif in_u == "unknown":
        in_r = False
        if pid == PKG_DIV:
            coexisting.append("endpoint_unidentifiable")
        if vid.startswith("TFM."):
            reasons_s.append("asset_unavailable")
            note_parts.append("public_unavailable_research_internal_unknown_remain_in_denominator")
            note_parts.append("unknown_read_is_not_ignored_by_model")
        else:
            reasons_u.append("unknown")
            note_parts.append("do_not_fill_DeepPrime_74nt_defaults")

    # --- S ---
    in_s = False
    s_status = "not_yet_run"

    if in_u is True and in_r:
        primary = pick_primary(reasons_s) or "asset_unavailable"
        if vid.startswith("SimpleFixed.") and "asset_unavailable" not in reasons_s:
            primary = pick_primary(reasons_s + ["unknown"]) or "unknown"
    elif in_u is True:
        primary = pick_primary(reasons_r, forbidden=set(forbidden_primary))
        if input_reason == "required_missing_wt74":
            # Known encoding failure, but not in the S08 primary_reason list.
            # Must not be written as data_missing or family-level intrinsic limit.
            primary = None
        elif primary is None and reasons_r:
            primary = pick_primary(reasons_r, forbidden=set(forbidden_primary) | {"data_missing"})
            if primary is None:
                primary = "unknown"
    elif in_u == "unknown":
        primary = pick_primary(reasons_u + reasons_s) or "unknown"
        if pid == PKG_DIV:
            # keep unknown capability listing; package reason coexists
            primary = "unknown"
    else:
        primary = pick_primary(reasons_u) or "unknown"

    # Safety: missing weights never become intrinsic
    if primary == "intrinsic_capability_limit" and (
        "asset_unavailable" in reasons_s or "asset_unavailable" in coexisting
    ):
        if cap == "yes" or in_u is True:
            primary = "asset_unavailable"

    # Safety: TP53 DeepPrime family stays in U
    if input_reason == "required_missing_wt74":
        assert in_u is True
        assert primary != "data_missing"
        assert primary != "intrinsic_capability_limit"

    # Safety: ClinVar PRIDICT2
    if pid == PKG_CV and vid.startswith("PRIDICT2.") and task in (B1, B2):
        assert primary == "exposure_disqualified"
        assert in_u is False

    # Safety: Diverse B1 ranking models
    if pid == PKG_DIV and cap == "yes" and task == B1:
        assert primary == "endpoint_unidentifiable"

    # Safety: MinsePIE not B2
    if vid == "MinsePIE.relative_insertion" and task == B2:
        assert in_u is False
        assert primary == "intrinsic_capability_limit"

    endpoint = None
    if task == B1:
        endpoint = pkg.get("endpoint_b1")
    elif task == B2:
        endpoint = pkg.get("endpoint_b2")
    elif task == INS:
        endpoint = pkg.get("endpoint_ins")

    elig_id = f"{ELIG_VERSION}.{vid}.{pid.split('.')[-1]}.{task.split('.')[-1]}"
    row = {
        "eligibility_id": elig_id,
        "eligibility_version": ELIG_VERSION,
        "scope": "model",
        "model_family_id": v["model_family_id"],
        "model_variant_id": vid,
        "candidate_package_id": pid,
        "package_materialized": pkg["materialized"],
        "source_family_id": pkg["source_family_id"],
        "scientific_task_id": task,
        "endpoint_contract_id": endpoint,
        "in_U": in_u,
        "u_listing": u_listing,
        "in_R": in_r,
        "in_S": in_s,
        "s_status": s_status,
        "primary_reason": primary,
        "input_reason": input_reason,
        "adapter_gap_is_engineering": adapter_gap,
        "reasons_blocking_U": reasons_u,
        "reasons_blocking_R": reasons_r,
        "reasons_blocking_S": reasons_s,
        "coexisting_reasons": sorted(set(coexisting)),
        "task_eligible": False,
        "accepted_benchmark": False,
        "C_task": "未核定",
        "C_end": "未核定",
        "verified_unseen_count": 0,
        "fit_executed": False,
        "batch_corrected": False,
        "native_run_claimed": False,
        "notes": "; ".join(note_parts),
        "s09_snapshot_ref": "S09_packages_and_feat8_hash_cited_not_copied",
        "does_not_overwrite_data_scope_row": True,
    }
    return row


def build_eligibility_rows() -> list[dict]:
    rows = []
    for v in VARIANTS:
        for pkg in PACKAGES:
            for task in pkg["tasks"]:
                rows.append(decide_row(v, pkg, task))
    return rows


def capability_paths_doc(rows: list[dict]) -> dict:
    paths = []
    for v in VARIANTS:
        for h in v["heads"]:
            derived = bool(h.get("derived"))
            path_tasks = []
            if v.get("b1"):
                path_tasks.append(
                    {
                        "scientific_task_id": B1,
                        "primary_metric": "gain_over_random_at_k",
                        "also_report": ["best_measured_at_k", "observed_regret_at_k"],
                        "k": K_REPORT,
                        "legal": True,
                        "note": "ranking_score_only_until_calibration; N_g<k not_applicable; forbid min(k,N)",
                    }
                )
            if v.get("b2") and not h.get("absolute_rate_without_calibration") is True:
                if h["output_kind"] in ("expected_fraction", "class_probability") or v["role"] in (
                    "existing_scorer_efficiency",
                    "existing_scorer_three_class",
                ):
                    path_tasks.append(
                        {
                            "scientific_task_id": B2,
                            "primary_metric": "MAE",
                            "display_unit": "percentage_points",
                            "legal": True,
                            "requires_matched_endpoint": True,
                            "note": "no_calibration_not_absolute_rate; different_denominators_not_interchangeable",
                        }
                    )
            if v.get("ins"):
                path_tasks.append(
                    {
                        "scientific_task_id": INS,
                        "primary_metric": "native_relative_error_or_ranking_in_INS_unit",
                        "legal": True,
                        "forbidden": ["B2_absolute_efficiency", "affine_into_B2"],
                    }
                )
            if v["role"] == "offtarget_scorer":
                path_tasks.append(
                    {
                        "scientific_task_id": B6O,
                        "primary_metric": "AP_or_PR_AUC_named_implementation",
                        "legal": True,
                        "note": "specified_site_not_genomewide_discovery; unmeasured_not_true_negative",
                    }
                )
            if v["role"] == "chromatin_scorer":
                path_tasks.append(
                    {
                        "scientific_task_id": B5,
                        "primary_metric": "scenario_metrics_not_pegRNA_MAE",
                        "legal": True,
                        "note": "not_a_pegRNA_efficiency_head; do_not_multiply_into_PRIDICT2",
                    }
                )
            if v.get("generator"):
                path_tasks.append(
                    {
                        "scientific_task_id": B7,
                        "primary_metric": "design_constraint_and_budget_outputs",
                        "legal": True,
                        "note": "generated_sequence_is_not_efficiency_truth; B1_original_request_not_satisfied_by_regeneration",
                    }
                )
            if h.get("native_head") == "derived_purity_E_over_E_plus_I":
                path_tasks = [
                    {
                        "scientific_task_id": B6P,
                        "primary_metric": "purity_error_on_E_over_E_plus_I",
                        "legal": "conditional",
                        "conditions": [
                            "same_read_denominator",
                            "E_and_I_mutually_exclusive",
                            "task_purity_defined_as_E_over_E_plus_I",
                        ],
                        "zero_denominator": {
                            "status": "abstain",
                            "reason_code": "derived_target_undefined",
                            "not_native_abstention": True,
                            "parents_retained": True,
                        },
                        "emitted_this_step": False,
                        "note": "S02 allows the formula; this step does not claim the model already emitted E and I on PE Arena",
                    }
                ]
            # B3-B5 without same-named API
            if v.get("b1") or v.get("b2"):
                path_tasks.append(
                    {
                        "scientific_task_id": B3,
                        "primary_metric": "same_as_underlying_B1_or_B2_on_scenario_slice",
                        "requires_same_named_API": False,
                        "unconditioned_cross_cell_ok": v.get("cell_input")
                        in ("none_unconditioned_ok", "routing_only", "mmr_encoded_if_known"),
                        "must_not_claim_background_was_modeled": v.get("cell_input")
                        == "none_unconditioned_ok",
                    }
                )
                path_tasks.append(
                    {
                        "scientific_task_id": B4,
                        "primary_metric": "same_underlying_heads",
                        "requires_same_named_API": False,
                        "note": "B4_is_not_a_third_track_or_new_head; no_frozen_support_members_this_step",
                    }
                )
                path_tasks.append(
                    {
                        "scientific_task_id": B5,
                        "primary_metric": "scenario_not_automatic_pegRNA_MAE",
                        "requires_same_named_API": False,
                        "note": "legal_unseen_cell_is_extrapolation; HAP1_not_primary_T",
                    }
                )
            path_tasks.append(
                {
                    "scientific_task_id": R0,
                    "primary_metric": "native_replay_access_check",
                    "legal": True,
                    "this_step_does_not_pass_native_run": True,
                }
            )
            paths.append(
                {
                    "model_family_id": v["model_family_id"],
                    "model_variant_id": v["model_variant_id"],
                    "role": v["role"],
                    "generator_vs_scorer": "generator" if v.get("generator") else "scorer_or_other",
                    "native_head": h["native_head"],
                    "output_kind": h["output_kind"],
                    "output_target": h["output_target"],
                    "unit": h["unit"],
                    "derived": derived,
                    "emitted_this_step": h.get("emitted_this_step", False),
                    "absolute_rate_without_calibration": False,
                    "paths": path_tasks,
                    "cannot": [
                        "treat_ranking_score_as_absolute_rate_without_calibration",
                        "swap_denominators",
                        "count_seeds_heads_or_calibrated_copies_as_majority_models",
                    ],
                }
            )
    return {
        "schema_version": "S10_draft_B",
        "step_id": "S10",
        "agent": "B",
        "date": DATE,
        "decision": "提案",
        "verification_status": "未验证",
        "document_type": "capability_paths",
        "task_eligible": False,
        "accepted_benchmark": False,
        "fit_executed": False,
        "batch_corrected": False,
        "native_run_claimed": False,
        "C_task": "未核定",
        "C_end": "未核定",
        "k": K_REPORT,
        "delta": None,
        "purity_derived_policy": {
            "formula": "E/(E+I)",
            "only_if": [
                "same_denominator",
                "exclusive_classes",
                "definition_matches_task",
            ],
            "zero_denominator": {
                "status": "abstain",
                "reason_code": "derived_target_undefined",
                "not_native_abstention": True,
            },
            "do_not_claim_already_emitted_unless_S02_or_native_docs_state_output": True,
            "this_step_pretends_emitted": False,
            "single_head_efficiency_cannot_mint_purity": True,
        },
        "b3_b5_policy": {
            "same_named_API_not_required": True,
            "no_cell_input_still_legal_unconditioned_extrapolation": True,
            "must_not_claim_that_background_was_modeled": True,
            "poor_performance_does_not_exit_U": True,
        },
        "generator_scorer_separation": True,
        "outer_generation_limits_are_not_scorer_incapability": True,
        "n_variants": len(VARIANTS),
        "paths": paths,
        "eligibility_row_count_reference": len(rows),
    }


def planned_keys_and_access(rows: list[dict]) -> tuple[dict, dict]:
    tasks = []
    keys = []
    for pkg in PACKAGES:
        for task in pkg["tasks"]:
            matching = [
                r
                for r in rows
                if r["candidate_package_id"] == pkg["candidate_package_id"]
                and r["scientific_task_id"] == task
            ]
            in_u_vars = [
                r["model_variant_id"]
                for r in matching
                if r["in_U"] is True
            ]
            unknown_vars = [
                r["model_variant_id"] for r in matching if r["in_U"] == "unknown"
            ]
            in_r_vars = [r["model_variant_id"] for r in matching if r["in_R"] is True]
            required_heads = []
            if task == B1:
                required_heads = ["ranking_score_on_existing_candidates"]
                complete_when = (
                    "every_planned_key_for_all_candidates_in_each_decision_group_has_ok_or_preregistered_evaluable_abstain; "
                    "N_g<k remains not_applicable; do not drop groups after seeing scores"
                )
            elif task == B2:
                required_heads = ["matched_endpoint_score_or_expected_fraction"]
                complete_when = (
                    "every_planned_key_for_all_candidates_on_the_frozen_B2_slice_has_ok_or_evaluable_abstain; "
                    "native_out_of_bounds_retained; NaN/Inf is failure not zero"
                )
            else:
                required_heads = ["relative_insertion_z_or_percIns_native"]
                complete_when = (
                    "every_planned_key_on_INS_native_percIns_slice_complete; "
                    "results_and_screendata_must_not_be_added; scaled_z_not_this_package"
                )
            failure = {
                "status_vocab": [
                    "ok",
                    "unsupported_input",
                    "missing_input",
                    "runtime_error",
                    "timeout",
                    "abstain",
                ],
                "score_on_failure": None,
                "forbid_fill_zero_efficiency": True,
                "primary_analysis": "required_outputs_complete",
                "failure_does_not_rewrite_R": True,
                "derived_zero_denominator": {
                    "status": "abstain",
                    "reason_code": "derived_target_undefined",
                    "not_native_abstention": True,
                },
            }
            tasks.append(
                {
                    "task_plan_id": f"TAP.S10.{pkg['candidate_package_id']}.{task.split('.')[-1]}",
                    "candidate_package_id": pkg["candidate_package_id"],
                    "scientific_task_id": task,
                    "endpoint_contract_id": matching[0]["endpoint_contract_id"] if matching else None,
                    "candidates_required": (
                        "all_measured_candidates_in_the_package_decision_groups_or_B2_slice; "
                        "do_not_materialize_full_library_sequences_in_this_draft"
                    ),
                    "required_heads": required_heads,
                    "variants_in_U": in_u_vars,
                    "variants_U_unknown": unknown_vars,
                    "variants_in_R": in_r_vars,
                    "variants_in_S": [],
                    "completeness": complete_when,
                    "failure_policy": failure,
                    "this_step_emits_real_prediction_rows": False,
                    "task_eligible": False,
                    "k": K_REPORT if task == B1 else None,
                    "delta": None,
                    "tau": "unset",
                }
            )
            keys.append(
                {
                    "planned_key_template": {
                        "run_id": "unassigned_until_S11",
                        "request_id": "from_task_manifest_when_materialized",
                        "model_variant_id": "scope_model_nonempty",
                        "output_kind": required_heads[0],
                        "output_target": "per_capability_paths",
                    },
                    "candidate_package_id": pkg["candidate_package_id"],
                    "scientific_task_id": task,
                    "unique_key": [
                        "run_id",
                        "request_id",
                        "model_variant_id",
                        "output_kind",
                        "output_target",
                    ],
                    "rows_this_step": 0,
                    "note": "plan_only_not_predictions_parquet",
                }
            )
    planned = {
        "schema_version": "S10_draft_B",
        "step_id": "S10",
        "agent": "B",
        "date": DATE,
        "decision": "提案",
        "verification_status": "未验证",
        "document_type": "planned_prediction_keys",
        "task_eligible": False,
        "accepted_benchmark": False,
        "fit_executed": False,
        "this_step_generates_real_prediction_rows": False,
        "primary_analysis": "required_outputs_complete",
        "forbid_fill_zero_efficiency": True,
        "keys": keys,
    }
    access = {
        "schema_version": "S10_draft_B",
        "step_id": "S10",
        "agent": "B",
        "date": DATE,
        "decision": "提案",
        "verification_status": "未验证",
        "document_type": "task_access_plan",
        "task_eligible": False,
        "C_task": "未核定",
        "C_end": "未核定",
        "formal_run_steps": ["S11", "S12", "S13", "S14"],
        "tasks": tasks,
        "common_panel": {
            "panel_id": "unassigned",
            "members": [],
            "empty": True,
            "reason": (
                "no_fixed_model_set_shares_the_same_edit_construct_condition_pool_endpoint_"
                "and_joint_independence_on_materialized_packages; "
                "in_R_rows_are_in_source_only_and_on_disjoint_endpoints"
            ),
            "narrow_panel_must_not_extrapolate_to_full_domain": True,
            "must_not_take_post_prediction_success_intersection": True,
        },
    }
    return planned, access


def information_ledger_doc() -> dict:
    entries = []

    def add(**kwargs):
        kwargs.setdefault("consumption_status", "static_expected")
        kwargs.setdefault("actual_consumption", "S11_unverified")
        entries.append(kwargs)

    add(
        model_variant_id="DeepPrime.GuideRNA_existing",
        field="WT_sensor_60nt",
        source="BM.S09.cand.TP53.D16",
        state="ignored_by_model",
        note="ignore_is_not_data_missing_and_is_not_74nt_recovered",
    )
    add(
        model_variant_id="DeepPrime.GuideRNA_existing",
        field="DeepPrime_WT74",
        source="BM.S09.cand.TP53.D16",
        state="required_missing",
        input_reason="required_missing_wt74",
        note="heuristic_74mer_is_not_WT74; hg38_fill_forbidden",
    )
    add(
        model_variant_id="DeepPrime.GuideRNA_existing",
        field="WT74_On_PBS_RTT",
        source="SRC.S06.ClinVar.Feat8",
        state="encoded",
        note="source_facts_sufficient; adapter_unwritten; not_a_native_run",
    )
    add(
        model_variant_id="DeepPrime.GuideRNA_existing",
        field="PF.F1.TM_PUBLIC",
        source="S07_public_contract",
        state="ignored_by_model",
        note="public_Tm_must_not_replace_NF.DP.Tm_native",
    )
    add(
        model_variant_id="DeepPrime.GuideRNA_existing",
        field="NF.DP.Tm1_PBS_to_deltaTm",
        source="native_contract",
        state="encoded",
        note="native_Tm_bundle; Tm4_historical_path_must_be_preserved_if_that_entry_is_used",
    )
    add(
        model_variant_id="DeepPrime.GuideRNA_existing",
        field="PF.F2.CELL_EDITOR",
        source="checkpoint_choice",
        state="routing_only",
        note="no_silent_swap_to_query_background_weights; unconditioned_if_no_matching_FT",
    )
    add(
        model_variant_id="DeepPrime.GuideRNA_existing",
        field="PRIDICT2_99nt_physical_or_train_window",
        source="BM.S09.cand.Diverse.B1",
        state="ignored_by_model",
        note="DeepPrime_needs_exactly_74nt; no_approved_99_to_74_slice; Diverse_B1_is_endpoint_unidentifiable",
    )
    add(
        model_variant_id="DeepPrime.base_and_FT_family",
        field="WT74_contract",
        source="same_as_GuideRNA",
        state="required_missing",
        input_reason="required_missing_wt74",
        note="FT_family_same_74nt_contract_on_TP53; family_stays_in_U",
    )
    add(
        model_variant_id="PRIDICT2.deeppridict_existing_candidate",
        field="declared_99nt_window",
        source="Diverse_not_this_B1_package_for_B2",
        state="encoded",
        note="one_request_encodes_one_declared_window; the_other_ignored; B1_package_has_zero_groups",
    )
    add(
        model_variant_id="PRIDICT2.deeppridict_existing_candidate",
        field="HEK_vs_K562_head",
        source="cell_axis",
        state="routing_only",
        note="routing_only_is_not_ComBat; not_two_independent_source_families",
    )
    add(
        model_variant_id="PRIDICT2.deeppridict_existing_candidate",
        field="TP53_WT_sensor_60nt",
        source="BM.S09.cand.TP53.D16",
        state="ignored_by_model",
        note="not_a_99nt_window; pad_forbidden",
    )
    add(
        model_variant_id="PRIDICT2.deeppridict_existing_candidate",
        field="ClinVar_PE_labels",
        source="SRC.S06.ClinVar.Feat8",
        state="required_missing",
        note="labels_are_seen_for_Model_B; cannot_encode_as_new_supervision; exposure_disqualified",
    )
    add(
        model_variant_id="MinsePIE.relative_insertion",
        field="insert_spacer_PBS_HA",
        source="BM.S09.cand.INS.MinsePIE",
        state="encoded",
        note="relative_target_only",
    )
    add(
        model_variant_id="MinsePIE.relative_insertion",
        field="mmr",
        source="cell_background",
        state="required_missing",
        note="unknown_mmr_must_not_fill_0; not_ignored",
    )
    add(
        model_variant_id="MinsePIE.relative_insertion",
        field="PF.F1.TM_PUBLIC",
        source="S07",
        state="ignored_by_model",
        note="must_not_replace_VF_RTT_z_or_loop1_intact",
    )
    add(
        model_variant_id="SimpleFixed.R_random_equal_prob_without_replacement",
        field="sequences",
        source="any",
        state="ignored_by_model",
        note="encodes_N_and_k_only",
    )
    add(
        model_variant_id="SimpleFixed.R_geometry_heuristic_v0",
        field="PBS_RTT_edit_length_homopolymer",
        source="BM.S09.cand.TP53.D16",
        state="encoded",
        note="public_F0_derived_not_native_Tm; PBS13_is_not_universal_optimum",
    )
    add(
        model_variant_id="ePRIDICT.light",
        field="spacer_PBS_RTT",
        source="any_efficiency_table",
        state="ignored_by_model",
        note="chromatin_scorer_ignores_guide_geometry; ignore_is_not_missing_design",
    )
    add(
        model_variant_id="ePRIDICT.light",
        field="actual_integration_or_hg38_edit_position",
        source="TRIP_or_endogenous",
        state="required_missing",
        note="LUT_unverified; sensor_source_coord_must_not_substitute",
    )
    add(
        model_variant_id="TFM.unpublished_ordinary_baseline",
        field="all_scientific_interfaces",
        source="any",
        state="required_missing",
        note="unknown_whether_read_MUST_NOT_be_ignored_by_model",
    )
    add(
        model_variant_id="DeepPrime6.candidate",
        field="all_scientific_interfaces",
        source="any",
        state="required_missing",
        note="do_not_fill_DeepPrime_74nt",
    )
    add(
        model_variant_id="DeepPrime7.candidate",
        field="all_scientific_interfaces",
        source="any",
        state="required_missing",
        note="not_the_PE7_primary_T_experiment_source",
    )
    add(
        model_variant_id="OptiPrime.PREDICT_PE",
        field="filename_lab_cell_shortcut",
        source="PREDICT_PE.py",
        state="required_missing",
        note="PE_Arena_forbids_filename_routing; CO_must_supply_reference_context_id",
    )
    add(
        model_variant_id="PrimeNet.with_epigenetics",
        field="unknown_epigenetic_tracks",
        source="any",
        state="required_missing",
        note="must_not_fill_0; sensor_genome_coord_ignored_by_model",
    )
    add(
        model_variant_id="EasyPrime.PE2_score",
        field="PE2_ngRNA_distance",
        source="PE2_contract",
        state="ignored_by_model",
        note="PE2_has_no_ngRNA_not_distance_0",
    )
    add(
        model_variant_id="DeepPrime.Off_specified_site",
        field="Cas-OFFinder_search_space",
        source="discovery_tools",
        state="ignored_by_model",
        note="searcher_is_not_this_variant_capability",
    )

    return {
        "schema_version": "S10_draft_B",
        "step_id": "S10",
        "agent": "B",
        "date": DATE,
        "decision": "提案",
        "verification_status": "未验证",
        "document_type": "information_ledger",
        "consumption_axis": "static_expected",
        "actual_consumption": "S11",
        "vocabulary": [
            "encoded",
            "routing_only",
            "ignored_by_model",
            "required_missing",
        ],
        "hard_rules": [
            "TFM_unknown_read_is_not_ignored_by_model",
            "public_Tm_does_not_replace_DeepPrime_native_Tm",
            "TP53_60nt_ignored_is_not_74nt_encoded",
            "ignore_does_not_delete_scientific_identity",
            "this_step_is_not_actual_consumption",
        ],
        "entries": entries,
    }


def summarize(rows: list[dict]) -> dict:
    def count(pred):
        return sum(1 for r in pred)

    n = len(rows)
    n_u_true = count(r for r in rows if r["in_U"] is True)
    n_u_unknown = count(r for r in rows if r["in_U"] == "unknown")
    n_u_false = count(r for r in rows if r["in_U"] is False)
    n_r = count(r for r in rows if r["in_R"] is True)
    n_s = count(r for r in rows if r["in_S"] is True)
    primaries = {}
    for r in rows:
        p = r["primary_reason"] if r["primary_reason"] is not None else None
        key = "null" if p is None else p
        primaries[key] = primaries.get(key, 0) + 1
    wt74 = [r for r in rows if r.get("input_reason") == "required_missing_wt74"]
    wt74_bad_data = [r for r in wt74 if r["primary_reason"] == "data_missing"]
    wt74_bad_intr = [r for r in wt74 if r["primary_reason"] == "intrinsic_capability_limit"]
    wt74_u = [r for r in wt74 if r["in_U"] is True]
    missing_w_as_intr = [
        r
        for r in rows
        if r["primary_reason"] == "intrinsic_capability_limit"
        and "asset_unavailable" in (r.get("reasons_blocking_S") or [])
        and r["in_U"] is True
    ]
    return {
        "n_variants_s02": len(VARIANTS),
        "n_packages": len(PACKAGES),
        "n_eligibility_rows": n,
        "in_U_true": n_u_true,
        "in_U_unknown": n_u_unknown,
        "in_U_false": n_u_false,
        "in_R_true": n_r,
        "in_S_true": n_s,
        "primary_reason_counts": primaries,
        "n_required_missing_wt74": len(wt74),
        "wt74_marked_data_missing": len(wt74_bad_data),
        "wt74_marked_intrinsic": len(wt74_bad_intr),
        "wt74_kept_in_U": len(wt74_u),
        "in_U_true_with_intrinsic_and_asset": len(missing_w_as_intr),
        "in_R_variant_package_task": [
            {
                "model_variant_id": r["model_variant_id"],
                "candidate_package_id": r["candidate_package_id"],
                "scientific_task_id": r["scientific_task_id"],
                "primary_reason": r["primary_reason"],
            }
            for r in rows
            if r["in_R"]
        ],
    }


def eligibility_doc(rows: list[dict], summary: dict) -> dict:
    return {
        "schema_version": "S10_draft_B",
        "step_id": "S10",
        "agent": "B",
        "date": DATE,
        "decision": "提案",
        "verification_status": "未验证",
        "document_type": "model_eligibility",
        "eligibility_version": ELIG_VERSION,
        "protocol_id": PROTOCOL_ID,
        "scope": "model",
        "model_variant_id_required_when_scope_model": True,
        "task_eligible": False,
        "accepted_benchmark": False,
        "fit_executed": False,
        "batch_corrected": False,
        "native_run_claimed": False,
        "C_task": "未核定",
        "C_end": "未核定",
        "k": K_REPORT,
        "delta": None,
        "majority_numeric_threshold": "unset",
        "tau": "unset",
        "verified_unseen_count": 0,
        "author_Test_Fold_does_not_create_verified_unseen": True,
        "S_m_obtained_this_step": False,
        "formal_run_is_S11_S14": True,
        "static_available_is_not_already_participating": True,
        "u_not_defined_by_platform_or_weights": True,
        "missing_weights_are_not_intrinsic_capability_limit": True,
        "adapter_unwritten_is_not_data_ineligible": True,
        "does_not_overwrite_s09_scope_data_rows": True,
        "s09_snapshots_cited": S09_SNAPSHOTS,
        "primary_reason_vocabulary": PRIORITY,
        "primary_reason_priority": PRIORITY,
        "primary_reason_only_when_true": True,
        "input_reason_required_missing_wt74_is_not_data_missing": True,
        "common_panel": {
            "panel_id": "unassigned",
            "empty": True,
            "members": [],
        },
        "hard_defaults": {
            "PBS": 13,
            "HAP1_is_not_primary_T": True,
            "two_kinds_of_zero_kept_separate": True,
            "Feat8_D16_Diverse_no_joint_MAE": True,
            "engineering_trial_is_not_formal_mother_set": True,
            "interface_match_is_not_scientific_compatibility": True,
            "key_name_match_is_not_native_reproduction": True,
            "personal_clone_is_not_frozen_warehouse": True,
            "seeds_heads_calibrated_copies_are_not_majority_models": True,
        },
        "summary": summary,
        "records": rows,
    }


def main() -> None:
    rows = build_eligibility_rows()
    for r in rows:
        if r["scope"] == "model":
            assert r["model_variant_id"], r
        assert r["task_eligible"] is False
        assert r["accepted_benchmark"] is False
        assert r["in_S"] is False
        assert r["s_status"] == "not_yet_run"
        assert r["C_task"] == "未核定"
        assert r["fit_executed"] is False
        assert r["batch_corrected"] is False
        assert r["verified_unseen_count"] == 0
        if r["primary_reason"] is not None:
            assert r["primary_reason"] in PRIORITY, r["primary_reason"]
        if r.get("input_reason") == "required_missing_wt74":
            assert r["in_U"] is True
            assert r["primary_reason"] != "data_missing"
            assert r["primary_reason"] != "intrinsic_capability_limit"

    summary = summarize(rows)
    assert summary["wt74_marked_data_missing"] == 0
    assert summary["wt74_marked_intrinsic"] == 0
    assert summary["in_S_true"] == 0
    assert summary["in_U_true_with_intrinsic_and_asset"] == 0

    cap = capability_paths_doc(rows)
    planned, access = planned_keys_and_access(rows)
    ledger = information_ledger_doc()
    elig = eligibility_doc(rows, summary)

    dump_yaml(HERE / "capability_paths.yaml", cap)
    dump_yaml(HERE / "model_eligibility.yaml", elig)
    dump_yaml(HERE / "planned_prediction_keys.yaml", planned)
    dump_yaml(HERE / "task_access_plan.yaml", access)
    dump_yaml(HERE / "information_ledger.yaml", ledger)

    df = pd.DataFrame(rows)
    # sequence-free compact table
    keep = [
        "eligibility_id",
        "eligibility_version",
        "scope",
        "model_family_id",
        "model_variant_id",
        "candidate_package_id",
        "package_materialized",
        "source_family_id",
        "scientific_task_id",
        "endpoint_contract_id",
        "in_U",
        "u_listing",
        "in_R",
        "in_S",
        "s_status",
        "primary_reason",
        "input_reason",
        "adapter_gap_is_engineering",
        "task_eligible",
        "accepted_benchmark",
        "C_task",
        "C_end",
        "verified_unseen_count",
        "fit_executed",
        "batch_corrected",
        "native_run_claimed",
        "notes",
    ]
    out = df[keep].copy()
    out["in_U"] = out["in_U"].map(lambda x: {True: "true", False: "false"}.get(x, str(x)))
    pq = HERE / "model_eligibility.parquet"
    out.to_parquet(pq, index=False)

    summary_path = HERE / "snapshots" / "eligibility_summary.yaml"
    dump_yaml(summary_path, summary)
    print("n_variants", summary["n_variants_s02"])
    print("n_rows", summary["n_eligibility_rows"])
    print("in_U_true", summary["in_U_true"])
    print("in_U_unknown", summary["in_U_unknown"])
    print("in_U_false", summary["in_U_false"])
    print("in_R_true", summary["in_R_true"])
    print("in_S_true", summary["in_S_true"])
    print("primary", summary["primary_reason_counts"])
    print("wt74", summary["n_required_missing_wt74"], "in_U", summary["wt74_kept_in_U"])
    print("in_R_rows", summary["in_R_variant_package_task"])
    print("wrote", pq)


if __name__ == "__main__":
    main()
