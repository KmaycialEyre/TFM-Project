from __future__ import annotations

SEALED_CELL_LINES = frozenset({"DLD1", "dld1"})
SEALED_CANONICAL = "DLD1"

NEVER_MODEL_FEATURES = frozenset(
    {
        "source_study",
        "source_dataset_id",
        "source_sheet",
        "source_excel_row",
        "source_record_id",
        "publication_id",
        "observation_id",
        "design_id",
        "target_locus_id",
        "outcome_source_value",
        "editing_efficiency_fraction",
        "upstream_split",
        "upstream_fold",
        "upstream_model",
        "DeepSpCas9_score",
        "deepcas9",
        "PRIDICT_SCORE",
        "PRIDICT_score",
        "PRIDICT2_score",
        "cheap_efficiency_prior",
    }
)

RETRIEVAL_METADATA = frozenset(
    {
        "cell_line",
        "editor_system",
        "pam_family",
        "scaffold_class",
        "organism",
        "mmr_status",
        "assay_type",
        "target_context",
        "delivery_context",
        "source_study",
        "condition_id",
    }
)

AUDIT_METADATA = frozenset(
    {
        "source_study",
        "source_sheet",
        "source_excel_row",
        "source_record_id",
        "publication_id",
        "observation_id",
        "design_id",
        "target_locus_id",
        "normalization_status",
        "failure_stage",
        "failure_code",
        "feature_status",
        "lineage",
    }
)

F0_FEATURES = (
    "pbs_length",
    "rtt_length",
    "extension_length",
    "edit_position",
    "edit_length",
    "right_homology_arm_length",
    "edit_type_substitution",
    "edit_type_insertion",
    "edit_type_deletion",
    "gc_count_spacer",
    "gc_count_pbs",
    "gc_count_rtt",
    "gc_count_extension",
    "gc_fraction_spacer",
    "gc_fraction_pbs",
    "gc_fraction_rtt",
    "gc_fraction_extension",
)

CLAIM_IMPLEMENTED = "implemented"
CLAIM_VERIFIED = "verified"
CLAIM_HYPOTHESIS = "hypothesis"
CLAIM_NO_EVIDENCE = "no_evidence"

BACKEND_ENGINEERING = "engineering_not_tabpfn3"
BACKEND_TABPFN3 = "tabpfn3"
BACKEND_UNAVAILABLE = "unavailable"

PROTOCOL_ID = "unipe_domain_unification_v1"
RESULT_SCHEMA = "sunxiran.unipe_result.v1"

DEFAULT_SEEDS = (42, 43, 44, 45, 46)
DEFAULT_K_GRID = (0, 4, 16, 32, 64)
