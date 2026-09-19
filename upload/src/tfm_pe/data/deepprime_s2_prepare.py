#!/usr/bin/env python3
"""Normalize the four-cell DeepPrime PE2max track without label leakage."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

from tfm_pe.data.split_policy import SplitPolicy
from tfm_pe.paths import DATA_ROOT, WANGHEYI_WORKSPACE, repository_relative

DEFAULT_INPUT = DATA_ROOT / "deepprime/raw/1-s2.0-S0092867423003318-mmc2.xlsx"
DEFAULT_OUTPUT = DATA_ROOT / "deepprime/processed/pe2max"
POLICY_PATH = WANGHEYI_WORKSPACE / "configs/splits.yaml"

CELL_ORDER = ("HEK293T", "A549", "HeLa", "DLD1")

RENAME = {
    "Data set name": "upstream_split",
    "Trained model": "upstream_model",
    "Wide target sequence\n(Target 74bps = 4bp neighboring sequence + 20 bp protospacer + 3 bp NGG + 47 bp neighboring sequence)": "wide_target_sequence",
    "Edited target sequence\n(Target 74bps = RT-PBS corresponding region and masked by 'x')": "edited_target_sequence",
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
    "Measured_PE_efficiency": "editing_efficiency",
    "Fold": "upstream_fold",
}


def stable_id(prefix: str, values: list[object]) -> str:
    payload = "\x1f".join(str(value) for value in values).encode("utf-8")
    return f"{prefix}_{hashlib.sha256(payload).hexdigest()[:20]}"


def read_summary(path: Path) -> pd.DataFrame:
    summary = pd.read_excel(path, sheet_name="Summary", header=4)
    summary = summary.loc[summary["Index"].notna()].copy()
    summary["Index"] = summary["Index"].astype(int)
    summary["Total dataset size"] = summary["Total dataset size"].astype(int)
    return summary


def load_cell_sheet(path: Path, row: pd.Series) -> pd.DataFrame:
    expected_rows = int(row["Total dataset size"])
    frame = pd.read_excel(
        path,
        sheet_name=str(int(row["Index"])),
        header=3,
        nrows=expected_rows,
    ).rename(columns=RENAME)
    if len(frame) != expected_rows:
        raise ValueError(
            f"{row['Cell line']} expected {expected_rows} rows, found {len(frame)}"
        )
    required = {
        "wide_target_sequence",
        "edited_target_sequence",
        "PBS_length",
        "RTT_length",
        "edit_position",
        "edit_length",
        "editing_efficiency",
    }
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns in Dataset{row['Index']}: {missing}")
    if frame["editing_efficiency"].isna().any():
        raise ValueError(f"Missing outcomes in Dataset{row['Index']}")

    cell = str(row["Cell line"])
    dataset_id = str(row["ID"])
    frame.insert(0, "source_dataset_id", f"DeepPrime_TableS2_{dataset_id}")
    frame.insert(1, "source_row_id", [f"row_{index + 1}" for index in range(len(frame))])
    frame.insert(2, "cell_line", cell)
    frame.insert(3, "editor_system", "PE2max")
    frame.insert(4, "scaffold", str(row["Scaffold"]))
    frame["target_locus_id"] = frame["wide_target_sequence"].map(
        lambda value: stable_id("target", [value])
    )
    frame["design_id"] = frame.apply(
        lambda record: stable_id(
            "design",
            [
                record["wide_target_sequence"],
                record["edited_target_sequence"],
                record["PBS_length"],
                record["RTT_length"],
                record["edit_position"],
                record["edit_length"],
            ],
        ),
        axis=1,
    )
    return frame


def overlap_report(frames: dict[str, pd.DataFrame]) -> dict:
    train_targets = set(frames["HEK293T"]["target_locus_id"]) | set(
        frames["A549"]["target_locus_id"]
    )
    train_designs = set(frames["HEK293T"]["design_id"]) | set(frames["A549"]["design_id"])
    all_targets = [set(frames[cell]["target_locus_id"]) for cell in CELL_ORDER]
    all_designs = [set(frames[cell]["design_id"]) for cell in CELL_ORDER]
    held_out = {}
    for cell in ("HeLa", "DLD1"):
        frame = frames[cell]
        held_out[cell] = {
            "rows": len(frame),
            "unique_targets": int(frame["target_locus_id"].nunique()),
            "unique_designs": int(frame["design_id"].nunique()),
            "rows_with_target_unseen_in_training": int(
                (~frame["target_locus_id"].isin(train_targets)).sum()
            ),
            "targets_unseen_in_training": len(set(frame["target_locus_id"]) - train_targets),
            "rows_with_design_unseen_in_training": int(
                (~frame["design_id"].isin(train_designs)).sum()
            ),
        }
    return {
        "interpretation": (
            "Primary external track measures cross-cell transfer on a largely shared design "
            "library. Novel-target generalization must be evaluated by grouped CV within the "
            "training cells; the held-out cells contain too few unseen targets for a stable claim."
        ),
        "common_to_all_four_cells": {
            "targets": len(set.intersection(*all_targets)),
            "designs": len(set.intersection(*all_designs)),
        },
        "held_out_relative_to_training_cells": held_out,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    policy = SplitPolicy.from_yaml(POLICY_PATH)
    summary = read_summary(args.input)
    selected = summary.loc[
        summary["Cell line"].isin(CELL_ORDER) & summary["PE system"].eq("PE2max")
    ].copy()
    if set(selected["Cell line"]) != set(CELL_ORDER):
        raise ValueError("DeepPrime Table S2 lacks one or more required PE2max cell datasets")

    summary_by_cell = selected.set_index("Cell line")
    frames = {
        cell: load_cell_sheet(args.input, summary_by_cell.loc[cell]) for cell in CELL_ORDER
    }
    combined = pd.concat([frames[cell] for cell in CELL_ORDER], ignore_index=True)
    combined["split"] = policy.assign_split(combined)
    if combined["split"].eq("excluded").any():
        raise ValueError("A selected four-cell PE2max row was unexpectedly excluded")

    train = combined.loc[combined["split"].eq("train")].copy()
    validation = combined.loc[combined["split"].eq("cross_cell_validation")].copy()
    test = combined.loc[combined["split"].eq("sealed_test")].copy()
    policy.assert_fit_frame(train, purpose="prepared training table")
    policy.assert_group_column(train)
    policy.assert_source_rows_disjoint(train, validation, test)

    args.output.mkdir(parents=True, exist_ok=True)
    combined.to_parquet(args.output / "all_four_cells_lineage.parquet", index=False)
    train.to_parquet(args.output / "train_HEK293T_A549.parquet", index=False)
    validation.to_parquet(args.output / "cross_cell_validation_HeLa.parquet", index=False)
    test.to_parquet(args.output / "SEALED_TEST_DLD1.parquet", index=False)

    manifest_columns = [
        "source_dataset_id",
        "source_row_id",
        "cell_line",
        "editor_system",
        "target_locus_id",
        "design_id",
        "split",
        "upstream_split",
        "upstream_fold",
    ]
    combined[manifest_columns].to_csv(args.output / "split_manifest.csv", index=False)

    report = {
        "input": repository_relative(args.input),
        "policy": repository_relative(POLICY_PATH),
        "outcome_column": "editing_efficiency",
        "outcome_statistics": "intentionally_not_computed_for_sealed_test",
        "splits": {
            "train": {
                "cells": list(policy.train_cells),
                "rows": len(train),
                "unique_targets": int(train["target_locus_id"].nunique()),
            },
            "cross_cell_validation": {
                "cell": policy.validation_cell,
                "rows": len(validation),
                "unique_targets": int(validation["target_locus_id"].nunique()),
            },
            "sealed_test": {
                "cell": policy.test_cell,
                "rows": len(test),
                "unique_targets": int(test["target_locus_id"].nunique()),
                "model_results_viewed": False,
            },
        },
        "overlap": overlap_report(frames),
    }
    (args.output / "data_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
