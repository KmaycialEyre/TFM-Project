"""Self-contained DeepPrime Table S2 loader for this experiment only."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

FEATURES = (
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
LABEL = "editing_efficiency"
BASE_SHEETS = (3, 14)
QUERY_SHEET = 18
# DLD1 (sheet 10), large ClinVar tables, and off-target libraries are absent.
# Every method that selects a context sees this same superset, including the
# two original PE2max sheets used by the historical reproduction.
ADDITIONAL_SOURCE_SHEETS = (4, 5, 6, 7, 8, 9, 13, 15, 16, 17, 19)
CANDIDATE_SOURCE_SHEETS = tuple(sorted((*BASE_SHEETS, *ADDITIONAL_SOURCE_SHEETS)))

RENAME = {
    "Wide target sequence\n(Target 74bps = 4bp neighboring sequence + 20 bp protospacer + 3 bp NGG + 47 bp neighboring sequence)": "wide_target_sequence",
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
    "Measured_PE_efficiency": LABEL,
}


@dataclass(frozen=True)
class CrossCellTables:
    base_train: pd.DataFrame
    query_hela: pd.DataFrame
    candidate_source: pd.DataFrame


def prepare_tables(
    workbook: str | Path,
    output_dir: str | Path,
    *,
    candidate_source_cap: int,
    random_state: int,
) -> CrossCellTables:
    """Read only allowed sheets, validate them, and write ignored local caches."""

    workbook = Path(workbook)
    output = Path(output_dir)
    excel = pd.ExcelFile(workbook)
    summary = pd.read_excel(excel, sheet_name="Summary", header=4)
    summary = summary.loc[summary["Index"].notna()].copy()
    summary["Index"] = summary["Index"].astype(int)
    summary["Total dataset size"] = summary["Total dataset size"].astype(int)
    summary = summary.set_index("Index", drop=False)
    allowed = set(CANDIDATE_SOURCE_SHEETS) | {QUERY_SHEET}
    selected = summary.loc[sorted(allowed)]
    if not selected["Library"].eq("Library-Small").all():
        raise ValueError("one of the selected sheets is not Library-Small")
    if not selected["Scaffold"].eq("Optimized").all():
        raise ValueError("one of the selected sheets does not use the optimized scaffold")

    loaded = {sheet: _load_sheet(excel, summary.loc[sheet]) for sheet in sorted(allowed)}
    base = pd.concat([loaded[sheet] for sheet in BASE_SHEETS], ignore_index=True)
    query = loaded[QUERY_SHEET].reset_index(drop=True)
    candidate_all = pd.concat(
        [loaded[sheet] for sheet in CANDIDATE_SOURCE_SHEETS],
        ignore_index=True,
    )
    candidate = _stratified_source_cap(
        candidate_all,
        cap=candidate_source_cap,
        random_state=random_state,
    )

    if set(base["cell_line"]) != {"HEK293T", "A549"}:
        raise ValueError("base training cells differ from HEK293T+A549")
    if set(query["cell_line"]) != {"HeLa"}:
        raise ValueError("query sheet is not exclusively HeLa")
    if "DLD1" in set(pd.concat([base, query, candidate])["cell_line"]):
        raise RuntimeError("the sealed DLD1 cell entered an experiment table")
    if set(candidate["source_sheet"]) != set(CANDIDATE_SOURCE_SHEETS):
        raise RuntimeError("the unified candidate pool is missing an allowed source sheet")

    output.mkdir(parents=True, exist_ok=True)
    base.to_parquet(output / "base_train.parquet", index=False)
    query.to_parquet(output / "query_hela.parquet", index=False)
    candidate.to_parquet(output / "candidate_source.parquet", index=False)
    audit = {
        "sealed_test_opened": False,
        "features": list(FEATURES),
        "rows": {
            "base_train": len(base),
            "query_hela": len(query),
            "candidate_source_before_cap": len(candidate_all),
            "candidate_source_after_cap": len(candidate),
        },
        "base_sheets": list(BASE_SHEETS),
        "query_sheet": QUERY_SHEET,
        "candidate_source_sheets": list(CANDIDATE_SOURCE_SHEETS),
        "candidate_source_counts": {
            str(key): int(value)
            for key, value in candidate["source_sheet"].value_counts().sort_index().items()
        },
    }
    (output / "data_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return CrossCellTables(base, query, candidate)


def load_prepared_tables(output_dir: str | Path) -> CrossCellTables:
    output = Path(output_dir)
    return CrossCellTables(
        pd.read_parquet(output / "base_train.parquet"),
        pd.read_parquet(output / "query_hela.parquet"),
        pd.read_parquet(output / "candidate_source.parquet"),
    )


def arrays(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    return (
        frame.loc[:, FEATURES].to_numpy(dtype=np.float32),
        frame[LABEL].to_numpy(dtype=np.float64),
    )


def _load_sheet(excel: pd.ExcelFile, row: pd.Series) -> pd.DataFrame:
    sheet = int(row["Index"])
    expected = int(row["Total dataset size"])
    frame = pd.read_excel(
        excel,
        sheet_name=str(sheet),
        header=3,
        nrows=expected,
    ).rename(columns=RENAME)
    missing = sorted((set(FEATURES) | {LABEL, "wide_target_sequence"}) - set(frame))
    if missing:
        raise ValueError(f"sheet {sheet} is missing columns: {missing}")
    if len(frame) != expected:
        raise ValueError(f"sheet {sheet}: expected {expected} rows, found {len(frame)}")
    numeric = frame.loc[:, (*FEATURES, LABEL)].apply(pd.to_numeric, errors="coerce")
    if numeric.isna().any().any():
        bad = numeric.columns[numeric.isna().any()].tolist()
        raise ValueError(f"sheet {sheet} contains missing/non-numeric values in {bad}")
    frame.loc[:, (*FEATURES, LABEL)] = numeric
    frame.insert(0, "source_sheet", sheet)
    frame.insert(1, "source_dataset", str(row["ID"]))
    frame.insert(2, "cell_line", str(row["Cell line"]))
    frame.insert(3, "editor_system", str(row["PE system"]))
    frame.insert(4, "source_row", np.arange(len(frame), dtype=np.int64))
    frame["target_locus_id"] = frame["wide_target_sequence"].map(_stable_target_id)
    return frame.loc[
        :,
        (
            "source_sheet",
            "source_dataset",
            "source_row",
            "cell_line",
            "editor_system",
            "target_locus_id",
            *FEATURES,
            LABEL,
        ),
    ].copy()


def _stable_target_id(value: object) -> str:
    digest = hashlib.sha256(str(value).encode("utf-8")).hexdigest()[:20]
    return f"target_{digest}"


def _stratified_source_cap(
    frame: pd.DataFrame,
    *,
    cap: int,
    random_state: int,
) -> pd.DataFrame:
    if cap < 1:
        raise ValueError("candidate source cap must be positive")
    if len(frame) <= cap:
        return frame.reset_index(drop=True)
    rng = np.random.default_rng(random_state)
    groups = {
        int(sheet): indices.to_numpy(dtype=np.int64)
        for sheet, indices in frame.groupby("source_sheet", sort=True).groups.items()
    }
    selected: list[int] = []
    pools = {key: rng.permutation(value) for key, value in groups.items()}
    cursor = {key: 0 for key in pools}
    keys = sorted(pools)
    while len(selected) < cap:
        progressed = False
        for key in keys:
            if cursor[key] >= len(pools[key]):
                continue
            selected.append(int(pools[key][cursor[key]]))
            cursor[key] += 1
            progressed = True
            if len(selected) == cap:
                break
        if not progressed:
            raise RuntimeError("source pools exhausted before reaching cap")
    return frame.iloc[np.sort(np.asarray(selected, dtype=np.int64))].reset_index(drop=True)
