from __future__ import annotations

from collections import Counter
import json
from pathlib import Path

from openpyxl import load_workbook


path = Path("../pdfs/s41587-026-03261-7/supplementary_tables_3_5.xlsx")
workbook = load_workbook(path, read_only=True, data_only=True)


def records(sheet_name: str):
    sheet = workbook[sheet_name]
    rows = sheet.iter_rows(values_only=True)
    headers = [str(value) if value is not None else "" for value in next(rows)]
    return headers, [dict(zip(headers, row)) for row in rows]


mmr_headers, mmr = records("Supp Table 4 LibMMR")
cv_headers, cv = records("Supp Table 5 LibCV")
endo_headers, endo = records("Supp Table 3 Endo_gRNAs")

conditions = [
    "HEK293T_PE2_editing",
    "HEK293T_PE4_editing",
    "HeLa_PE2_editing",
    "HeLa_PE4_editing",
]


def nonnull_counts(rows, columns):
    return {column: sum(row[column] is not None for row in rows) for column in columns}


def missing_counts(rows, columns):
    return {column: sum(row[column] is None for row in rows) for column in columns}


def unique_nonnull(rows, column):
    return len({row[column] for row in rows if row[column] is not None})


mmr_target_col = "Designed target (ps-pam-edit)"
cv_target_col = "unedited_target"
all_target_sequences = {
    row[mmr_target_col] for row in mmr if row[mmr_target_col] is not None
} | {
    row[cv_target_col] for row in cv if row[cv_target_col] is not None
}

mmr_condition_counts = nonnull_counts(mmr, conditions)
cv_condition_counts = nonnull_counts(cv, conditions)
combined_condition_counts = {
    condition: mmr_condition_counts[condition] + cv_condition_counts[condition]
    for condition in conditions
}

summary = {
    "workbook": {
        "sheet_names": workbook.sheetnames,
        "has_split_column": {
            "LibMMR": any("split" in header.lower() for header in mmr_headers),
            "LibCV": any("split" in header.lower() for header in cv_headers),
            "Endo_gRNAs": any("split" in header.lower() for header in endo_headers),
        },
    },
    "LibMMR": {
        "rows": len(mmr),
        "columns": len(mmr_headers),
        "unique_ids": unique_nonnull(mmr, "ID"),
        "unique_peg_names": unique_nonnull(mmr, "Name"),
        "unique_spacers": unique_nonnull(mmr, "Designed 5G pegRNA spacer"),
        "unique_unedited_targets": unique_nonnull(mmr, mmr_target_col),
        "design_categories": Counter(row["Design category"] for row in mmr),
        "editing_nonnull": mmr_condition_counts,
        "editing_missing": missing_counts(mmr, conditions),
        "rows_with_all_four_editing": sum(
            all(row[condition] is not None for condition in conditions) for row in mmr
        ),
        "rows_with_any_editing": sum(
            any(row[condition] is not None for condition in conditions) for row in mmr
        ),
    },
    "LibCV": {
        "rows": len(cv),
        "columns": len(cv_headers),
        "unique_indices": unique_nonnull(cv, "index"),
        "unique_mutations": unique_nonnull(cv, "mutation_name"),
        "unique_genes": unique_nonnull(cv, "gene"),
        "unique_spacers": unique_nonnull(cv, "spacer"),
        "unique_unedited_targets": unique_nonnull(cv, cv_target_col),
        "designs_per_mutation": {
            "min": min(Counter(row["mutation_name"] for row in cv).values()),
            "max": max(Counter(row["mutation_name"] for row in cv).values()),
            "distribution": Counter(Counter(row["mutation_name"] for row in cv).values()),
        },
        "editing_nonnull": cv_condition_counts,
        "editing_missing": missing_counts(cv, conditions),
        "rows_with_all_four_editing": sum(
            all(row[condition] is not None for condition in conditions) for row in cv
        ),
        "rows_with_any_editing": sum(
            any(row[condition] is not None for condition in conditions) for row in cv
        ),
    },
    "combined": {
        "library_rows": len(mmr) + len(cv),
        "editing_nonnull_by_condition": combined_condition_counts,
        "editing_nonnull_total": sum(combined_condition_counts.values()),
        "unique_unedited_target_sequences": len(all_target_sequences),
    },
    "Endo_gRNAs": {
        "rows": len(endo),
        "columns": len(endo_headers),
        "unique_figure_labels": unique_nonnull(endo, "Figure label / description"),
        "unique_peg_spacers": unique_nonnull(endo, "(e)pegRNA spacer"),
        "unique_nsg_spacers": unique_nonnull(endo, "nsgRNA spacer"),
    },
}

print(json.dumps(summary, ensure_ascii=False, indent=2, default=dict))
