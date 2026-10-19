"""Prepare the PRIDICT2 diverse-library HEK293T data without model-score leakage."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

ID_COLUMNS = [
    "Name",
    "group",
    "testset_fold",
    "wide_initial_target",
    "wide_mutated_target",
]

SEQUENCE_COLUMNS = [
    "spacer",
    "PBS",
    "RTT",
    "RTToverhang",
    "Extension_seq",
]

NUMERIC_FEATURE_COLUMNS = [
    "Correction_Length",
    "Editing_Position",
    "PBSlength",
    "RTToverhanglength",
    "RTTlength",
    "protospacermt",
    "extensionmt",
    "RTmt",
    "RToverhangmt",
    "PBSmt",
    "original_base_mt",
    "edited_base_mt",
    "original_base_mt_nan",
    "edited_base_mt_nan",
    "RToverhangmatches",
    "PolyT_Proto_Extension",
    "Spacer_GC_content",
    "Extension_GC_content",
    "RT_GC_content",
    "PBS_GC_content",
    "original_GC_content",
    "edited_GC_content",
    "Spacer_GC_count",
    "Extension_GC_count",
    "RT_GC_count",
    "PBS_GC_count",
    "original_GC_count",
    "edited_GC_count",
    "MFE_protospacer",
    "MFE_protospacer_scaffold",
    "MFE_protospacer_extension_scaffold",
    "MFE_extension_tevopreQ1",
    "MFE_protospacer_extension_scaffold_tevopreQ1",
    "MFE_extension",
    "MFE_extension_scaffold",
    "MFE_rt",
    "MFE_pbs",
    "deepcas9",
]

CATEGORICAL_FEATURE_COLUMNS = [
    "Correction_Type",
    "PAMbefore",
    "PAMafter",
    "PAMchange",
    "beforeafteredit",
    "basebefore",
    "baseafter",
    "nickbasebefore",
    "nickbaseafter",
    "nickbasebeforeafter",
    "flapbasebefore",
    "flapbaseafter",
    "basebeforeafter",
]

POSITIONAL_COLUMNS = [f"spacerbase_{i}" for i in range(1, 20)]

LABEL_COLUMN = "HEKaverageedited"


def stable_id(prefix: str, value: object) -> str:
    digest = hashlib.sha256(str(value).encode("utf-8")).hexdigest()[:16]
    return f"{prefix}_{digest}"


def prepare_pridict2_hek293t(workbook: Path) -> pd.DataFrame:
    """Return a HEK293T-only table with an explicit, leakage-safe whitelist."""
    source = pd.read_excel(workbook, sheet_name="2")
    expected = set(
        ID_COLUMNS
        + SEQUENCE_COLUMNS
        + NUMERIC_FEATURE_COLUMNS
        + CATEGORICAL_FEATURE_COLUMNS
        + POSITIONAL_COLUMNS
        + [LABEL_COLUMN]
    )
    missing = sorted(expected - set(source.columns))
    if missing:
        raise ValueError(f"PRIDICT2 sheet 2 is missing expected columns: {missing}")

    selected = source.loc[source[LABEL_COLUMN].notna(), sorted(expected)].copy()
    selected = selected.rename(columns={LABEL_COLUMN: "editing_efficiency"})
    selected["cell_line"] = "HEK293T"
    selected["editor_system"] = "PE2"
    selected["assay_type"] = "integrated_reporter"
    selected["source_dataset_id"] = "PRIDICT2_diverse_library"
    selected["source_row_id"] = selected.index.map(lambda x: f"pridict2_s2_row_{x + 2}")
    selected["target_locus_id"] = selected["group"].map(
        lambda x: stable_id("pridict2_group", x)
    )
    selected["design_id"] = (
        selected["spacer"].fillna("")
        + "|"
        + selected["Extension_seq"].fillna("")
    ).map(lambda x: stable_id("pridict2_design", x))

    selected["editing_efficiency"] = pd.to_numeric(
        selected["editing_efficiency"], errors="raise"
    )
    if not selected["editing_efficiency"].between(0, 100).all():
        raise ValueError("PRIDICT2 HEK293T labels must be percentages in [0, 100]")
    if selected["source_row_id"].duplicated().any():
        raise ValueError("source_row_id must be unique")
    return selected.reset_index(drop=True)


def forbidden_prediction_columns(columns: list[str]) -> list[str]:
    """Detect model outputs that must never enter a trainable feature matrix."""
    markers = ("score", "prediction", "base_90k", "base_390k")
    return [column for column in columns if any(m in column.lower() for m in markers)]
