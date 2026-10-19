"""Canonical pegRNA table schema and DeepPrime workbook adapter."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd

LABEL_COLUMN = "editing_efficiency"
TARGET_74_COLUMN = "wide_target_sequence"
EDITED_74_COLUMN = "edited_target_sequence"
TARGET_47_COLUMN = "target_sequence_47"
PBS_SEQUENCE_COLUMN = "pbs_sequence"
RTT_SEQUENCE_COLUMN = "rtt_sequence"

DEEPPRIME_FEATURES = (
    "PBS_length",
    "RTT_length",
    "extension_length",
    "edit_position",
    "edit_length",
    "right_homology_arm_length",
    "edit_type_substitution",
    "edit_type_insertion",
    "edit_type_deletion",
    "Tm1",
    "Tm2",
    "Tm2new",
    "Tm3",
    "Tm4",
    "TmD",
    "GC_count_PBS",
    "GC_count_RTT",
    "GC_count_extension",
    "GC_fraction_PBS_percent",
    "GC_fraction_RTT_percent",
    "GC_fraction_extension_percent",
    "MFE_extension",
    "MFE_spacer",
    "DeepSpCas9_score",
)

DEEPPRIME_REQUIRED_COLUMNS = (
    TARGET_74_COLUMN,
    EDITED_74_COLUMN,
    *DEEPPRIME_FEATURES,
)

DEEPPRIME_OFFICIAL_FEATURE_NAMES = (
    "PBSlen",
    "RTlen",
    "RT-PBSlen",
    "Edit_pos",
    "Edit_len",
    "RHA_len",
    "type_sub",
    "type_ins",
    "type_del",
    "Tm1",
    "Tm2",
    "Tm2new",
    "Tm3",
    "Tm4",
    "TmD",
    "nGCcnt1",
    "nGCcnt2",
    "nGCcnt3",
    "fGCcont1",
    "fGCcont2",
    "fGCcont3",
    "MFE3",
    "MFE4",
    "DeepSpCas9_score",
)

DEEPPRIME_TO_OFFICIAL = dict(zip(DEEPPRIME_FEATURES, DEEPPRIME_OFFICIAL_FEATURE_NAMES))

DEEPPRIME_RENAME = {
    "Wide target sequence\n(Target 74bps = 4bp neighboring sequence + 20 bp protospacer + 3 bp NGG + 47 bp neighboring sequence)": TARGET_74_COLUMN,
    "Edited target sequence\n(Target 74bps = RT-PBS corresponding region and masked by 'x')": EDITED_74_COLUMN,
    "PBSlen": "PBS_length",
    "RTlen": "RTT_length",
    "RT-PBSlen": "extension_length",
    "Edit_pos": "edit_position",
    "Edit_len": "edit_length",
    "RHA_len": "right_homology_arm_length",
    "type_sub": "edit_type_substitution",
    "type_ins": "edit_type_insertion",
    "type_del": "edit_type_deletion",
    "nGCcnt1": "GC_count_PBS",
    "nGCcnt2": "GC_count_RTT",
    "nGCcnt3": "GC_count_extension",
    "fGCcont1": "GC_fraction_PBS_percent",
    "fGCcont2": "GC_fraction_RTT_percent",
    "fGCcont3": "GC_fraction_extension_percent",
    "MFE3": "MFE_extension",
    "MFE4": "MFE_spacer",
    "Measured_PE_efficiency": LABEL_COLUMN,
    "Data set name": "official_split",
    "Trained model": "official_trained_model",
    "Fold": "official_fold",
}


def read_table(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        return pd.read_parquet(path)
    if suffix in {".csv", ".gz"}:
        return pd.read_csv(path)
    if suffix in {".tsv", ".txt"}:
        return pd.read_csv(path, sep="\t")
    raise ValueError(f"unsupported table format: {path}")


def write_table(frame: pd.DataFrame, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        frame.to_parquet(path, index=False)
    elif suffix in {".csv", ".gz"}:
        frame.to_csv(path, index=False)
    elif suffix in {".tsv", ".txt"}:
        frame.to_csv(path, sep="\t", index=False)
    else:
        raise ValueError(f"unsupported table format: {path}")


def load_deepprime_sheet(workbook: str | Path, sheet: int) -> pd.DataFrame:
    """Load one public DeepPrime supplementary sheet without changing root metadata."""

    excel = pd.ExcelFile(Path(workbook))
    return _load_deepprime_sheet(excel, _deepprime_summary(excel), int(sheet))


def load_deepprime_sheets(workbook: str | Path, sheets: Iterable[int]) -> pd.DataFrame:
    selected = tuple(map(int, sheets))
    if not selected:
        raise ValueError("at least one DeepPrime sheet is required")
    excel = pd.ExcelFile(Path(workbook))
    summary = _deepprime_summary(excel)
    frames = [_load_deepprime_sheet(excel, summary, sheet) for sheet in selected]
    return pd.concat(frames, ignore_index=True)


def _deepprime_summary(excel: pd.ExcelFile) -> pd.DataFrame:
    summary = pd.read_excel(excel, sheet_name="Summary", header=4)
    summary = summary.loc[summary["Index"].notna()].copy()
    summary["Index"] = summary["Index"].astype(int)
    return summary.set_index("Index", drop=False)


def _load_deepprime_sheet(
    excel: pd.ExcelFile,
    summary: pd.DataFrame,
    sheet: int,
) -> pd.DataFrame:
    if sheet not in summary.index:
        raise ValueError(f"sheet {sheet} is absent from DeepPrime summary")
    row = summary.loc[sheet]
    expected = int(row["Total dataset size"])
    frame = pd.read_excel(excel, sheet_name=str(sheet), header=3, nrows=expected)
    frame = frame.rename(columns=DEEPPRIME_RENAME)
    required = {*DEEPPRIME_REQUIRED_COLUMNS, LABEL_COLUMN}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"DeepPrime sheet {sheet} is missing columns: {missing}")
    if len(frame) != expected:
        raise ValueError(f"DeepPrime sheet {sheet}: expected {expected} rows, found {len(frame)}")

    numeric_columns = (*DEEPPRIME_FEATURES, LABEL_COLUMN)
    numeric = frame.loc[:, numeric_columns].apply(pd.to_numeric, errors="coerce")
    if numeric.isna().any().any():
        bad = numeric.columns[numeric.isna().any()].tolist()
        raise ValueError(f"DeepPrime sheet {sheet} has invalid numeric columns: {bad}")
    frame.loc[:, numeric_columns] = numeric
    for column in (TARGET_74_COLUMN, EDITED_74_COLUMN):
        frame[column] = frame[column].astype(str).str.upper()
    for column in ("official_split", "official_trained_model", "official_fold"):
        if column in frame:
            frame[column] = frame[column].astype("string").fillna("")
    _validate_deepprime_sequences(frame)

    frame.insert(0, "source_sheet", int(sheet))
    frame.insert(1, "source_dataset", str(row["ID"]))
    frame.insert(2, "source_row", np.arange(len(frame), dtype=np.int64))
    frame.insert(3, "cell_line", str(row["Cell line"]))
    frame.insert(4, "editor_system", str(row["PE system"]))
    frame.insert(
        0,
        "example_id",
        [
            _stable_id(sheet, source_row, target)
            for source_row, target in enumerate(frame[TARGET_74_COLUMN])
        ],
    )
    frame["target_locus_id"] = frame[TARGET_74_COLUMN].map(
        lambda value: f"target_{hashlib.sha256(value.encode('ascii')).hexdigest()[:20]}"
    )
    keep = (
        "example_id",
        "source_sheet",
        "source_dataset",
        "source_row",
        "cell_line",
        "editor_system",
        "target_locus_id",
        "official_split",
        "official_trained_model",
        "official_fold",
        TARGET_74_COLUMN,
        EDITED_74_COLUMN,
        *DEEPPRIME_FEATURES,
        LABEL_COLUMN,
    )
    return frame.loc[:, [column for column in keep if column in frame.columns]].copy()


def as_official_deepprime_features(frame: pd.DataFrame) -> pd.DataFrame:
    missing = [column for column in DEEPPRIME_FEATURES if column not in frame]
    if missing:
        raise ValueError(f"missing DeepPrime numeric features: {missing}")
    return frame.loc[:, DEEPPRIME_FEATURES].rename(columns=DEEPPRIME_TO_OFFICIAL)


def add_extension_sequence_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Recover DeepPrime's explicit PBS/RTT strings and OPED's 47-bp target.

    DeepPrime constructs ``Edited74`` as ``X padding + PBS + RTT + X padding``.
    Its 74-bp target begins with the 47-bp layout used by OPED: 4-bp flank,
    20-bp protospacer, 3-bp PAM and 20-bp downstream flank.
    """

    required = (TARGET_74_COLUMN, EDITED_74_COLUMN, "PBS_length", "RTT_length")
    missing = [column for column in required if column not in frame]
    if missing:
        raise ValueError(f"cannot recover PBS/RTT sequences; missing columns: {missing}")
    output = frame.copy()
    pbs_values: list[str] = []
    rtt_values: list[str] = []
    target_values: list[str] = []
    for _, row in output.iterrows():
        masked = str(row[EDITED_74_COLUMN]).upper()
        extension = masked.replace("X", "")
        pbs_length = int(row["PBS_length"])
        rtt_length = int(row["RTT_length"])
        if len(extension) != pbs_length + rtt_length:
            raise ValueError(
                "DeepPrime masked extension length disagrees with PBS_length + RTT_length"
            )
        pbs_values.append(extension[:pbs_length])
        rtt_values.append(extension[pbs_length:])
        target_values.append(str(row[TARGET_74_COLUMN]).upper()[:47])
    output[PBS_SEQUENCE_COLUMN] = pbs_values
    output[RTT_SEQUENCE_COLUMN] = rtt_values
    output[TARGET_47_COLUMN] = target_values
    return output


def _validate_deepprime_sequences(frame: pd.DataFrame) -> None:
    for column in (TARGET_74_COLUMN, EDITED_74_COLUMN):
        lengths = frame[column].str.len()
        if not lengths.eq(74).all():
            examples = lengths.loc[~lengths.eq(74)].head().tolist()
            raise ValueError(f"{column} must contain 74 bases; invalid lengths: {examples}")
        invalid = frame[column].str.replace(r"[ACGTNX]", "", regex=True).str.len().gt(0)
        if invalid.any():
            raise ValueError(f"{column} contains characters outside A/C/G/T/N/X")


def _stable_id(sheet: int, row: int, sequence: str) -> str:
    value = f"{sheet}:{row}:{sequence}".encode("ascii")
    return f"dp_{hashlib.sha256(value).hexdigest()[:20]}"
