#!/usr/bin/env python3
"""Build the strict four-cell PE2max split from DeepPrime Table S2."""

from __future__ import annotations

from pathlib import Path

from tfm_pe.data import deepprime_s2_prepare as prepare
from tfm_pe.paths import DATA_ROOT, WANGHEYI_WORKSPACE

ORIGINAL_READ_SUMMARY = prepare.read_summary
ORIGINAL_LOAD_CELL_SHEET = prepare.load_cell_sheet


def read_strict_summary(path: Path):
    """Exclude similarly named off-target sub-pools from the main track."""

    summary = ORIGINAL_READ_SUMMARY(path)
    return summary.loc[
        summary["Library"].eq("Library-Small") & summary["Scaffold"].eq("Optimized")
    ].copy()


def load_cell_sheet_preserving_metadata(path: Path, row):
    """Restore indexed metadata and make the mixed fold/test field explicit text."""

    if "Cell line" not in row.index:
        row = row.copy()
        row["Cell line"] = row.name
    frame = ORIGINAL_LOAD_CELL_SHEET(path, row)
    frame["upstream_fold"] = frame["upstream_fold"].astype("string")
    return frame


def main() -> int:
    prepare.DEFAULT_INPUT = DATA_ROOT / "deepprime/raw/1-s2.0-S0092867423003318-mmc2.xlsx"
    prepare.DEFAULT_OUTPUT = DATA_ROOT / "deepprime/processed/pe2max"
    prepare.POLICY_PATH = WANGHEYI_WORKSPACE / "configs/splits.yaml"
    prepare.read_summary = read_strict_summary
    prepare.load_cell_sheet = load_cell_sheet_preserving_metadata
    return prepare.main()


if __name__ == "__main__":
    raise SystemExit(main())
