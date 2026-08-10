#!/usr/bin/env python3
"""Extract the PRIDICT2 diverse-library HEK293T training source."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tfm_pe.data.pridict2_prepare import (
    forbidden_prediction_columns,
    prepare_pridict2_hek293t,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    table = prepare_pridict2_hek293t(args.workbook)

    forbidden = forbidden_prediction_columns(table.columns.tolist())
    if forbidden:
        raise ValueError(f"Model-output columns leaked into table: {forbidden}")

    output_path = output_dir / "pridict2_diverse_library_HEK293T.parquet"
    audit_path = output_dir / "data_audit.json"
    table.to_parquet(output_path, index=False)

    audit = {
        "source_workbook": str(args.workbook),
        "source_sheet": "2",
        "output": str(output_path),
        "rows": len(table),
        "columns": len(table.columns),
        "cell_lines": table["cell_line"].value_counts().to_dict(),
        "editor_systems": table["editor_system"].value_counts().to_dict(),
        "unique_target_groups": int(table["target_locus_id"].nunique()),
        "unique_designs": int(table["design_id"].nunique()),
        "label_min": float(table["editing_efficiency"].min()),
        "label_max": float(table["editing_efficiency"].max()),
        "forbidden_prediction_columns": forbidden,
        "training_role": "optional_additional_HEK293T_source",
        "not_part_of_strict_PE2max_four_cell_comparison": True,
    }
    audit_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
