from __future__ import annotations

import json
from pathlib import Path

from openpyxl import load_workbook


path = Path("../pdfs/s41587-026-03261-7/supplementary_tables_3_5.xlsx")
workbook = load_workbook(path, read_only=True, data_only=False)

summary = []
for sheet in workbook.worksheets:
    preview = []
    nonempty_rows = 0
    for row_number, row in enumerate(sheet.iter_rows(values_only=True), start=1):
        values = list(row)
        if any(value is not None for value in values):
            nonempty_rows += 1
        if row_number <= 8:
            preview.append(values)
    summary.append(
        {
            "title": sheet.title,
            "max_row": sheet.max_row,
            "max_column": sheet.max_column,
            "nonempty_rows": nonempty_rows,
            "preview": preview,
        }
    )

print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
