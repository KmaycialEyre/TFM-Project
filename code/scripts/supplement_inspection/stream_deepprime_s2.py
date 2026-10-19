from __future__ import annotations

import json
from pathlib import Path

from openpyxl import load_workbook


path = Path("../../data/raw/DeepPrime/1-s2.0-S0092867423003318-mmc2.xlsx")
workbook = load_workbook(path, read_only=True, data_only=True)

summary = []
for sheet in workbook.worksheets:
    preview = []
    for row_number, row in enumerate(sheet.iter_rows(values_only=True), start=1):
        preview.append(list(row))
        if row_number >= 8:
            break
    summary.append(
        {
            "title": sheet.title,
            "max_row": sheet.max_row,
            "max_column": sheet.max_column,
            "preview": preview,
        }
    )

print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
