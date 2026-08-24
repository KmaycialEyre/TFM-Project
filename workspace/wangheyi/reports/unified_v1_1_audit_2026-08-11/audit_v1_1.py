"""Independent audit of prime_editing_unified v1.1.

The package's own verifier is deliberately treated as one input, not as the
audit conclusion.  This script rechecks workbook mirrors, hashes, identifiers,
foreign keys, sequence identities, labels, feature inheritance, context joins,
and cross-source overlap reports.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from collections.abc import Iterable, Iterator
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import yaml
from openpyxl import load_workbook

CONTEXT_COLUMNS = [
    "cell_line",
    "editor_system",
    "pam_family",
    "scaffold_class",
    "organism",
    "mmr_status",
    "assay_type",
    "target_context",
    "delivery_context",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--project-config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--skip-full-raw-mirror",
        action="store_true",
        help="Skip the expensive cell-for-cell XLSX to raw_mirror comparison.",
    )
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def display_path(path: Path) -> str:
    """Use repository-relative paths in shareable audit artifacts when possible."""

    resolved = path.resolve()
    try:
        return str(resolved.relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(resolved)


def stable_hash(prefix: str, payload: Any) -> str:
    encoded = json.dumps(
        payload,
        ensure_ascii=True,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return f"{prefix}_{hashlib.sha256(encoded).hexdigest()}"


def reverse_complement(sequence: str) -> str:
    return sequence.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def raw_string(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, (list, tuple, dict)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def unique_headers(values: Iterable[Any]) -> list[str]:
    headers = list(values)
    while headers and headers[-1] is None:
        headers.pop()
    result: list[str] = []
    counts: dict[str, int] = {}
    for index, value in enumerate(headers, start=1):
        base = str(value).strip() if value is not None else f"unnamed_{index:03d}"
        base = base or f"unnamed_{index:03d}"
        counts[base] = counts.get(base, 0) + 1
        result.append(base if counts[base] == 1 else f"{base}__{counts[base]}")
    return result


def parquet_rows(path: Path) -> Iterator[dict[str, Any]]:
    for batch in pq.ParquetFile(path).iter_batches(batch_size=2048):
        yield from batch.to_pylist()


def json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [json_safe(item) for item in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return None if not math.isfinite(float(value)) else float(value)
    if isinstance(value, (pd.Timestamp, datetime, date, time)):
        return value.isoformat()
    if pd.isna(value) if not isinstance(value, (str, bytes)) else False:
        return None
    return value


class Audit:
    def __init__(self, package: Path, project_config: Path) -> None:
        self.package = package.resolve()
        self.project_config = project_config.resolve()
        self.manifest = json.loads((self.package / "manifest.json").read_text())
        self.contract = yaml.safe_load((self.package / "data_contract_v1.yaml").read_text())
        self.dictionary = yaml.safe_load((self.package / "data_dictionary_v1.yaml").read_text())
        self.registry = yaml.safe_load((self.package / "feature_registry_v1.yaml").read_text())
        self.checks: list[dict[str, Any]] = []
        self.metrics: dict[str, Any] = {}
        self.profiles: dict[str, Any] = {}

    def check(
        self,
        category: str,
        name: str,
        passed: bool,
        *,
        severity: str = "high",
        evidence: Any = None,
    ) -> None:
        self.checks.append(
            {
                "category": category,
                "name": name,
                "passed": bool(passed),
                "severity_if_failed": severity,
                "evidence": json_safe(evidence),
            }
        )

    def audit_manifest_and_versions(self) -> None:
        print("[1/8] Manifest, file inventory, hashes, and version metadata", flush=True)
        declared = set(self.manifest["output_files"])
        actual = {
            str(path.relative_to(self.package))
            for path in self.package.rglob("*")
            if path.is_file()
        }
        self.check(
            "manifest",
            "declared_file_set_matches_package",
            actual == declared | {"manifest.json"},
            evidence={
                "declared_output_files": len(declared),
                "actual_files": len(actual),
                "missing": sorted(declared - actual),
                "unexpected": sorted(actual - declared - {"manifest.json"}),
            },
        )
        bad_hashes: list[dict[str, Any]] = []
        for relative, expected in self.manifest["output_files"].items():
            path = self.package / relative
            if not path.is_file():
                bad_hashes.append({"path": relative, "reason": "missing"})
                continue
            observed = {"bytes": path.stat().st_size, "sha256": sha256_file(path)}
            if observed != expected:
                bad_hashes.append({"path": relative, "expected": expected, "observed": observed})
        self.check(
            "manifest",
            "all_declared_files_match_size_and_sha256",
            not bad_hashes,
            evidence={"checked": len(declared), "mismatches": bad_hashes},
        )

        input_checks: dict[str, Any] = {}
        for source, definition in self.contract["inputs"].items():
            source_path = Path(definition["default_path"])
            if not source_path.is_absolute():
                source_path = Path.cwd() / source_path
            observed = {
                "exists": source_path.is_file(),
                "bytes": source_path.stat().st_size if source_path.is_file() else None,
                "sha256": sha256_file(source_path) if source_path.is_file() else None,
            }
            expected = {
                "bytes": int(definition["bytes"]),
                "sha256": definition["sha256"],
            }
            input_checks[source] = {
                "path": display_path(source_path),
                **observed,
                "expected": expected,
            }
            self.check(
                "provenance",
                f"{source}_workbook_matches_contract",
                observed["exists"]
                and observed["bytes"] == expected["bytes"]
                and observed["sha256"] == expected["sha256"],
                evidence=input_checks[source],
            )
        self.profiles["inputs"] = input_checks

        config_comparisons: dict[str, Any] = {}
        for name in (
            "data_contract_v1.yaml",
            "data_dictionary_v1.yaml",
            "feature_registry_v1.yaml",
        ):
            package_hash = sha256_file(self.package / name)
            project_hash = sha256_file(self.project_config / name)
            config_comparisons[name] = {
                "package_sha256": package_hash,
                "project_sha256": project_hash,
                "equal": package_hash == project_hash,
            }
        self.check(
            "provenance",
            "embedded_configs_match_project_configs",
            all(item["equal"] for item in config_comparisons.values()),
            evidence=config_comparisons,
        )

        manifest_version = self.manifest.get("package_version")
        contract_version = self.contract.get("package_version")
        dictionary_package = self.dictionary.get("package")
        expected_dictionary_package = f"{self.manifest.get('package_name')}/{manifest_version}"
        self.check(
            "metadata",
            "package_version_is_consistent_across_manifest_contract_dictionary",
            manifest_version == contract_version
            and dictionary_package == expected_dictionary_package,
            severity="medium",
            evidence={
                "manifest.package_version": manifest_version,
                "contract.package_version": contract_version,
                "dictionary.package": dictionary_package,
                "expected_dictionary.package": expected_dictionary_package,
            },
        )

    def _raw_mirror_source(
        self,
        source: str,
        workbook_path: Path,
        workbook_sha256: str,
    ) -> dict[str, Any]:
        workbook = load_workbook(workbook_path, read_only=True, data_only=True)
        stats: dict[str, Any] = {
            "sheets": 0,
            "rows": 0,
            "cells": 0,
            "mismatched_rows": 0,
            "examples": [],
        }
        try:
            if source == "deepprime":
                summary = workbook["Summary"]
                summary_headers = unique_headers(
                    cell.value for cell in next(summary.iter_rows(min_row=5, max_row=5))
                )
                row_limits: dict[str, int] = {}
                for values in summary.iter_rows(
                    min_row=6,
                    max_col=len(summary_headers),
                    values_only=True,
                ):
                    if values[0] is None:
                        continue
                    record = dict(zip(summary_headers, values, strict=True))
                    row_limits[str(int(record["Index"]))] = int(record["Total dataset size"])
                specs = {
                    "Summary": (5, 6, 5 + len(row_limits)),
                    **{sheet: (4, 5, 4 + rows) for sheet, rows in row_limits.items()},
                }
            else:
                specs = {
                    sheet: (
                        (4, 5, workbook[sheet].max_row)
                        if sheet == "Overview"
                        else (1, 2, workbook[sheet].max_row)
                    )
                    for sheet in workbook.sheetnames
                }

            for sheet in workbook.sheetnames:
                header_row, first_row, final_row = specs[sheet]
                worksheet = workbook[sheet]
                header_cells = next(worksheet.iter_rows(min_row=header_row, max_row=header_row))
                headers = unique_headers(cell.value for cell in header_cells)
                raw_path = self.package / "raw_mirror" / f"{source}__{sheet}.parquet"
                schema_names = pq.read_schema(raw_path).names
                expected_schema = ["__source_record_id", "__source_excel_row", *headers]
                schema_ok = schema_names == expected_schema
                raw_iterator = parquet_rows(raw_path)
                source_rows = 0
                mismatch_rows = 0
                for excel_row, values in enumerate(
                    worksheet.iter_rows(
                        min_row=first_row,
                        max_row=final_row,
                        max_col=len(headers),
                        values_only=True,
                    ),
                    start=first_row,
                ):
                    if all(value is None for value in values):
                        continue
                    source_rows += 1
                    try:
                        mirror = next(raw_iterator)
                    except StopIteration:
                        mismatch_rows += 1
                        if len(stats["examples"]) < 8:
                            stats["examples"].append(
                                {
                                    "sheet": sheet,
                                    "excel_row": excel_row,
                                    "reason": "mirror_ended_early",
                                }
                            )
                        continue
                    expected_id = stable_hash(
                        "source",
                        {
                            "workbook_sha256": workbook_sha256,
                            "sheet": sheet,
                            "excel_row": excel_row,
                        },
                    )
                    row_mismatch = (
                        mirror["__source_excel_row"] != excel_row
                        or mirror["__source_record_id"] != expected_id
                    )
                    for column, value in zip(headers, values, strict=True):
                        if mirror[column] != raw_string(value):
                            row_mismatch = True
                            if len(stats["examples"]) < 8:
                                stats["examples"].append(
                                    {
                                        "sheet": sheet,
                                        "excel_row": excel_row,
                                        "column": column,
                                        "workbook": raw_string(value),
                                        "mirror": mirror[column],
                                    }
                                )
                            break
                    mismatch_rows += int(row_mismatch)
                    stats["cells"] += len(headers)
                mirror_has_extra = next(raw_iterator, None) is not None
                mismatch_rows += int(mirror_has_extra)
                observed_rows = pq.ParquetFile(raw_path).metadata.num_rows
                sheet_ok = (
                    schema_ok
                    and source_rows == observed_rows
                    and mismatch_rows == 0
                    and not mirror_has_extra
                )
                self.check(
                    "raw_mirror",
                    f"{source}:{sheet}:cell_for_cell_match",
                    sheet_ok,
                    evidence={
                        "source_rows": source_rows,
                        "mirror_rows": observed_rows,
                        "columns": len(headers),
                        "schema_match": schema_ok,
                        "mismatched_rows": mismatch_rows,
                    },
                )
                stats["sheets"] += 1
                stats["rows"] += source_rows
                stats["mismatched_rows"] += mismatch_rows
                print(
                    f"  raw_mirror {source}:{sheet} rows={source_rows} mismatches={mismatch_rows}",
                    flush=True,
                )
        finally:
            workbook.close()
        return stats

    def audit_raw_mirror(self, skip: bool) -> None:
        print("[2/8] Raw workbook mirrors", flush=True)
        if skip:
            self.profiles["raw_mirror_full_check"] = {"skipped": True}
            self.check(
                "raw_mirror",
                "cell_for_cell_workbook_comparison_executed",
                False,
                severity="medium",
                evidence="Skipped by command-line option",
            )
            return
        source_profiles: dict[str, Any] = {}
        for source in ("deepprime", "pridict2"):
            definition = self.contract["inputs"][source]
            workbook_path = Path(definition["default_path"])
            if not workbook_path.is_absolute():
                workbook_path = Path.cwd() / workbook_path
            source_profiles[source] = self._raw_mirror_source(
                source, workbook_path, definition["sha256"]
            )
        self.profiles["raw_mirror_full_check"] = source_profiles

    def _source_anomaly_report(self) -> dict[str, Any]:
        return json.loads((self.package / "reports" / "source_anomalies.json").read_text())

    def _source_anomaly_evidence(
        self,
        supporting: pd.DataFrame,
        anomaly_id: str,
    ) -> dict[str, Any]:
        definition = next(
            item for item in self.contract["known_source_anomalies"] if item["id"] == anomaly_id
        )
        source_row = supporting[
            supporting["source_study"].eq(definition["source_study"])
            & supporting["sheet"].eq(str(definition["sheet"]))
        ]
        if definition["anomaly_type"] == "formula_error_cells":
            observed_fields = {
                "error_cells": "expected_error_cells",
                "formula_cells": "expected_formula_cells",
                "formula_cells_missing_cached_value": (
                    "expected_formula_cells_missing_cached_value"
                ),
            }
        else:
            observed_fields = {
                "exact_duplicate_rows": "expected_duplicate_rows",
                "exact_duplicate_groups": "expected_duplicate_groups",
            }
        observed = {
            field: int(source_row.iloc[0][field]) if len(source_row) == 1 else None
            for field in observed_fields
        }
        expected = {
            field: int(definition[contract_field])
            for field, contract_field in observed_fields.items()
        }
        same_type = [
            item
            for item in self.contract["known_source_anomalies"]
            if item["anomaly_type"] == definition["anomaly_type"]
        ]
        catalog_totals = {field: int(supporting[field].sum()) for field in observed_fields}
        registered_totals = {
            field: sum(int(item[contract_field]) for item in same_type)
            for field, contract_field in observed_fields.items()
        }
        report = self._source_anomaly_report()
        report_items = {item["anomaly_id"]: item for item in report.get("registered_anomalies", [])}
        report_item = report_items.get(anomaly_id)
        contract_ids = {item["id"] for item in self.contract["known_source_anomalies"]}
        return {
            "definition": definition,
            "catalog_rows_found": len(source_row),
            "observed": observed,
            "expected": expected,
            "catalog_totals_for_type": catalog_totals,
            "registered_totals_for_type": registered_totals,
            "report_item": report_item,
            "report_status": report.get("status"),
            "report_registered_ids": sorted(report_items),
            "contract_registered_ids": sorted(contract_ids),
            "report_unregistered_anomalies": report.get("unregistered_anomalies"),
        }

    def _registered_source_anomaly_ok(
        self,
        supporting: pd.DataFrame,
        anomaly_id: str,
    ) -> bool:
        evidence = self._source_anomaly_evidence(supporting, anomaly_id)
        report_item = evidence["report_item"]
        return bool(
            evidence["catalog_rows_found"] == 1
            and evidence["observed"] == evidence["expected"]
            and evidence["catalog_totals_for_type"] == evidence["registered_totals_for_type"]
            and report_item
            and report_item.get("passed") is True
            and report_item.get("observed") == evidence["observed"]
            and report_item.get("expected") == evidence["expected"]
            and report_item.get("downstream_policy") == evidence["definition"]["downstream_policy"]
            and evidence["report_status"] == "pass"
            and evidence["report_registered_ids"] == evidence["contract_registered_ids"]
            and not evidence["report_unregistered_anomalies"]
        )

    def audit_entities_and_tasks(self) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        print("[3/8] Canonical entities, identifiers, foreign keys, and labels", flush=True)
        designs = pd.read_parquet(self.package / "tables" / "designs.parquet")
        target_loci = pd.read_parquet(self.package / "tables" / "target_loci.parquet")
        lineage = pd.read_parquet(self.package / "tables" / "lineage.parquet")
        on_target = pd.read_parquet(self.package / "tasks" / "pegRNA_on_target.parquet")

        required_design = [
            "design_id",
            "spacer",
            "pbs",
            "rtt",
            "extension",
            "pam_before",
            "pam_after",
            "edit_type",
            "edit_position",
            "edit_length",
            "right_homology_arm_length",
            "rtt_original",
        ]
        self.check(
            "designs",
            "design_id_unique_and_required_fields_complete",
            not designs["design_id"].duplicated().any()
            and not designs[required_design].isna().any(axis=None),
            evidence={
                "rows": len(designs),
                "duplicate_design_ids": int(designs["design_id"].duplicated().sum()),
                "required_null_cells": int(designs[required_design].isna().sum().sum()),
            },
        )
        dna_columns = [
            "spacer",
            "pbs",
            "rtt",
            "extension",
            "pam_before",
            "pam_after",
            "rtt_original",
        ]
        dna_ok = all(designs[column].str.fullmatch("[ACGT]+").all() for column in dna_columns)
        structural_ok = (
            dna_ok
            and designs["spacer"].str.len().eq(20).all()
            and designs["pam_before"].str.len().eq(3).all()
            and designs["pam_after"].str.len().eq(3).all()
            and designs["extension"].eq(designs["rtt"] + designs["pbs"]).all()
            and designs["edit_type"].isin(["substitution", "insertion", "deletion"]).all()
            and designs["edit_position"].ge(1).all()
            and designs["edit_position"].le(designs["rtt"].str.len()).all()
            and designs["edit_length"].gt(0).all()
        )
        expected_rha = np.where(
            designs["edit_type"].eq("deletion"),
            designs["rtt"].str.len() - designs["edit_position"] + 1,
            designs["rtt"].str.len() - designs["edit_position"] - designs["edit_length"] + 1,
        )
        structural_ok = structural_ok and np.array_equal(
            expected_rha.astype(np.int64), designs["right_homology_arm_length"].to_numpy()
        )
        self.check(
            "designs",
            "sequence_alphabet_lengths_extension_edit_and_rha_invariants",
            bool(structural_ok),
            evidence={"rows": len(designs)},
        )

        id_columns = [
            "spacer",
            "pbs",
            "rtt",
            "rtt_original",
            "pam_before",
            "pam_after",
            "edit_type",
            "edit_position",
            "edit_length",
        ]
        recomputed_design_ids = [
            stable_hash("design", row) for row in designs[id_columns].to_dict(orient="records")
        ]
        design_id_mismatches = int(
            np.count_nonzero(designs["design_id"].to_numpy() != np.array(recomputed_design_ids))
        )
        self.check(
            "identifiers",
            "all_design_ids_recompute_from_canonical_payload",
            design_id_mismatches == 0,
            evidence={"checked": len(designs), "mismatches": design_id_mismatches},
        )

        target_ids = [
            stable_hash("target", {"oriented_74nt_window": window})
            for window in target_loci["oriented_74nt_window"]
        ]
        target_id_mismatches = int(
            np.count_nonzero(target_loci["target_locus_id"].to_numpy() != np.array(target_ids))
        )
        target_ok = (
            not target_loci["target_locus_id"].duplicated().any()
            and target_loci["oriented_74nt_window"].str.fullmatch("[ACGT]{74}").all()
            and target_id_mismatches == 0
        )
        self.check(
            "identifiers",
            "target_locus_ids_unique_and_recomputed",
            target_ok,
            evidence={"checked": len(target_loci), "id_mismatches": target_id_mismatches},
        )

        lineage_set = set(lineage["source_record_id"])
        design_set = set(designs["design_id"])
        target_set = set(target_loci["target_locus_id"])
        observation_ids = [
            stable_hash(
                "observation",
                {
                    "source_record_id": row.source_record_id,
                    "outcome_column": row.outcome_source_column,
                },
            )
            for row in on_target[["source_record_id", "outcome_source_column"]].itertuples(
                index=False
            )
        ]
        obs_id_mismatches = int(
            np.count_nonzero(on_target["observation_id"].to_numpy() != np.array(observation_ids))
        )
        condition_ids = [
            stable_hash("condition", row)
            for row in on_target[CONTEXT_COLUMNS].to_dict(orient="records")
        ]
        condition_id_mismatches = int(
            np.count_nonzero(on_target["condition_id"].to_numpy() != np.array(condition_ids))
        )
        nonnull_designs = on_target["design_id"].dropna()
        nonnull_targets = on_target["target_locus_id"].dropna()
        self.check(
            "tasks_on_target",
            "observation_and_condition_ids_recompute",
            not on_target["observation_id"].duplicated().any()
            and obs_id_mismatches == 0
            and condition_id_mismatches == 0,
            evidence={
                "rows": len(on_target),
                "duplicate_observation_ids": int(on_target["observation_id"].duplicated().sum()),
                "observation_id_mismatches": obs_id_mismatches,
                "condition_id_mismatches": condition_id_mismatches,
            },
        )
        self.check(
            "tasks_on_target",
            "lineage_design_and_target_foreign_keys_resolve",
            set(on_target["source_record_id"]) <= lineage_set
            and set(nonnull_designs) <= design_set
            and set(nonnull_targets) <= target_set,
            evidence={
                "source_orphans": len(set(on_target["source_record_id"]) - lineage_set),
                "design_orphans": len(set(nonnull_designs) - design_set),
                "target_orphans": len(set(nonnull_targets) - target_set),
                "null_design_rows": int(on_target["design_id"].isna().sum()),
                "null_target_rows": int(on_target["target_locus_id"].isna().sum()),
            },
        )

        source_value = on_target["outcome_source_value"]
        fraction = on_target["editing_efficiency_fraction"]
        valid_source = source_value.between(0, 100, inclusive="both")
        label_equal = np.isclose(
            fraction[valid_source].to_numpy(dtype=float),
            source_value[valid_source].to_numpy(dtype=float) / 100.0,
            rtol=0,
            atol=1e-12,
            equal_nan=False,
        ).all()
        invalid_label_rows = ~valid_source | source_value.isna()
        invalid_label_policy_ok = fraction[invalid_label_rows].isna().all()
        allowed_statuses = {"ok", "quarantined", "complete_with_source_unknown_fields"}
        quarantine_mask = on_target["normalization_status"].eq("quarantined")
        quarantine_fields_ok = (
            on_target.loc[quarantine_mask, ["failure_stage", "failure_code"]].notna().all(axis=None)
        )
        self.check(
            "tasks_on_target",
            "label_units_ranges_fraction_conversion_and_quarantine_semantics",
            on_target["outcome_source_unit"].eq("percent").all()
            and fraction.dropna().between(0, 1).all()
            and bool(label_equal)
            and bool(invalid_label_policy_ok)
            and set(on_target["normalization_status"]) <= allowed_statuses
            and bool(quarantine_fields_ok),
            evidence={
                "fraction_non_null": int(fraction.notna().sum()),
                "source_value_out_of_range_or_null": int(invalid_label_rows.sum()),
                "status_counts": on_target["normalization_status"]
                .value_counts(dropna=False)
                .to_dict(),
                "failure_code_counts": on_target["failure_code"]
                .value_counts(dropna=False)
                .to_dict(),
            },
        )

        # Verify every canonical design against at least one observed target window.
        pairs = (
            on_target.dropna(subset=["design_id", "target_locus_id"])[
                ["design_id", "target_locus_id"]
            ]
            .drop_duplicates()
            .merge(designs, on="design_id", validate="many_to_one")
            .merge(target_loci, on="target_locus_id", validate="many_to_one")
        )
        sequence_failures = Counter()
        for row in pairs.itertuples(index=False):
            window = row.oriented_74nt_window
            original_length = len(row.rtt)
            if row.edit_type == "insertion":
                original_length -= row.edit_length
            elif row.edit_type == "deletion":
                original_length += row.edit_length
            original_target_rtt = window[21 : 21 + original_length]
            edited_target_rtt = reverse_complement(row.rtt)
            edited_window = window[:21] + edited_target_rtt + window[21 + original_length :]
            edit_index = 21 + row.edit_position - 1
            original_span = 0 if row.edit_type == "insertion" else row.edit_length
            local = {
                "base_before_edit": window[edit_index - 1] if edit_index - 1 >= 0 else None,
                "base_after_edit": window[edit_index + original_span]
                if edit_index + original_span < len(window)
                else None,
                "base_before_nick": window[20],
                "base_after_nick": window[21],
            }
            sequence_failures["rtt_original"] += int(
                reverse_complement(original_target_rtt) != row.rtt_original
            )
            sequence_failures["pam_before"] += int(window[24:27] != row.pam_before)
            sequence_failures["pam_after"] += int(edited_window[24:27] != row.pam_after)
            for field, value in local.items():
                sequence_failures[field] += int(value != getattr(row, field))
        self.check(
            "canonicalization",
            "all_design_target_pairs_reproduce_rtt_pam_and_local_context",
            sum(sequence_failures.values()) == 0,
            evidence={"design_target_pairs": len(pairs), "failures": dict(sequence_failures)},
        )

        mismatch = pd.read_parquet(self.package / "tasks" / "mismatch_off_target.parquet")
        mismatch_numeric = [
            column for column in mismatch.columns if pd.api.types.is_numeric_dtype(mismatch[column])
        ]
        finite_ok = all(
            np.isfinite(mismatch[column].dropna().to_numpy(dtype=float)).all()
            for column in mismatch_numeric
        )
        source_unknown = mismatch["failure_code"].eq("source_declared_unknown_mismatch_metadata")
        self.check(
            "tasks_mismatch",
            "grain_lineage_numeric_finiteness_and_declared_unknown_policy",
            not mismatch["source_record_id"].duplicated().any()
            and set(mismatch["source_record_id"]) <= lineage_set
            and finite_ok
            and int(source_unknown.sum())
            == int(self.contract["mismatch_missingness"]["expected_source_unknown_rows"])
            and mismatch.loc[source_unknown, "mismatch_count"].isna().all()
            and mismatch.loc[source_unknown, "normalization_status"]
            .eq("complete_with_source_unknown_fields")
            .all(),
            evidence={
                "rows": len(mismatch),
                "status_counts": mismatch["normalization_status"]
                .value_counts(dropna=False)
                .to_dict(),
                "source_unknown_rows": int(source_unknown.sum()),
            },
        )
        self.check(
            "tasks_mismatch",
            "mismatch_task_has_explicit_linkage_boundary_and_source_group_keys",
            {
                "design_id",
                "target_locus_id",
                "source_group",
                "source_target_group_id",
                "linkage_status",
                "linkage_failure_code",
            }
            <= set(mismatch.columns)
            and mismatch["design_id"].isna().all()
            and mismatch["target_locus_id"].isna().all()
            and mismatch["source_group"].notna().all()
            and mismatch["source_target_group_id"].notna().all()
            and mismatch["linkage_status"].eq("source_group_only").all()
            and mismatch["linkage_failure_code"]
            .eq("canonical_sequence_fields_absent_from_source_sheet")
            .all()
            and mismatch["source_target_group_id"].nunique()
            == int(self.contract["mismatch_linkage"]["expected_source_target_groups"])
            and all(
                group_id
                == stable_hash(
                    "source_target_group",
                    {
                        "source_study": "DeepPrime",
                        "source_group": source_group,
                        "target_number": target_number,
                    },
                )
                for source_group, target_number, group_id in mismatch[
                    ["source_group", "target_number", "source_target_group_id"]
                ].itertuples(index=False, name=None)
            ),
            severity="medium",
            evidence={
                "rows": len(mismatch),
                "canonical_design_ids_non_null": int(mismatch["design_id"].notna().sum()),
                "canonical_target_locus_ids_non_null": int(
                    mismatch["target_locus_id"].notna().sum()
                ),
                "source_target_groups": int(mismatch["source_target_group_id"].nunique()),
                "expected_source_target_groups": int(
                    self.contract["mismatch_linkage"]["expected_source_target_groups"]
                ),
                "boundary": "Use source_target_group_id only for grouped splitting within mismatch_off_target; do not join it to canonical F0/F1 entities.",
            },
        )

        chromatin = pd.read_parquet(self.package / "tasks" / "chromatin_context.parquet")
        chromatin_ids = [
            stable_hash(
                "observation",
                {
                    "source_record_id": record_id,
                    "outcome_column": "PE_editing_efficiency",
                },
            )
            for record_id in chromatin["source_record_id"]
        ]
        chromatin_id_mismatches = int(
            np.count_nonzero(chromatin["observation_id"].to_numpy() != np.array(chromatin_ids))
        )
        pe = chromatin["PE_editing_efficiency"]
        pe_fraction = chromatin["editing_efficiency_fraction"]
        pe_valid = pe.between(0, 100, inclusive="both")
        chromatin_fraction_ok = np.isclose(
            pe_fraction[pe_valid].to_numpy(dtype=float),
            pe[pe_valid].to_numpy(dtype=float) / 100.0,
            rtol=0,
            atol=1e-12,
            equal_nan=False,
        ).all()
        numeric_chromatin = chromatin.select_dtypes(include=[np.number])
        chromatin_values = numeric_chromatin.to_numpy(dtype=float)
        finite_chromatin = np.isfinite(chromatin_values[~np.isnan(chromatin_values)]).all()
        self.check(
            "tasks_chromatin",
            "grain_identifier_label_and_numeric_validity",
            not chromatin["source_record_id"].duplicated().any()
            and not chromatin["observation_id"].duplicated().any()
            and set(chromatin["source_record_id"]) <= lineage_set
            and chromatin_id_mismatches == 0
            and bool(chromatin_fraction_ok)
            and bool(finite_chromatin),
            evidence={
                "rows": len(chromatin),
                "columns": len(chromatin.columns),
                "pe_label_non_null": int(pe.notna().sum()),
                "observation_id_mismatches": chromatin_id_mismatches,
            },
        )

        supporting = pd.read_parquet(self.package / "tasks" / "supporting_metadata_catalog.parquet")
        catalog_summary = (
            supporting.groupby("source_study")[
                [
                    "rows",
                    "formula_cells",
                    "formula_cells_with_cached_value",
                    "formula_cells_missing_cached_value",
                    "error_cells",
                    "exact_duplicate_rows",
                    "exact_duplicate_groups",
                ]
            ]
            .sum()
            .to_dict(orient="index")
        )
        self.check(
            "source_workbooks",
            "all_formula_cells_have_cached_values",
            int(supporting["formula_cells_missing_cached_value"].sum()) == 0,
            evidence=catalog_summary,
        )
        self.check(
            "source_workbooks",
            "registered_source_error_cells_match_contract_and_are_excluded",
            self._registered_source_anomaly_ok(
                supporting,
                "pridict2_sheet2_beforeafteredit_name_errors",
            ),
            severity="low",
            evidence={
                "registered_anomaly": self._source_anomaly_evidence(
                    supporting,
                    "pridict2_sheet2_beforeafteredit_name_errors",
                ),
                "source_report": self._source_anomaly_report(),
            },
        )
        self.check(
            "source_workbooks",
            "registered_duplicate_source_rows_match_contract_and_are_retained_safely",
            self._registered_source_anomaly_ok(
                supporting,
                "deepprime_sheet1_exact_duplicate_rows",
            ),
            severity="low",
            evidence={
                "registered_anomaly": self._source_anomaly_evidence(
                    supporting,
                    "deepprime_sheet1_exact_duplicate_rows",
                ),
                "source_report": self._source_anomaly_report(),
            },
        )

        self.profiles["on_target"] = {
            "rows": len(on_target),
            "by_source": on_target["source_study"].value_counts().to_dict(),
            "by_status": on_target["normalization_status"].value_counts(dropna=False).to_dict(),
            "by_cell_top20": on_target["cell_line"].value_counts(dropna=False).head(20).to_dict(),
            "label_fraction_quantiles": on_target.groupby("source_study")[
                "editing_efficiency_fraction"
            ]
            .quantile([0, 0.01, 0.25, 0.5, 0.75, 0.99, 1])
            .unstack()
            .to_dict(orient="index"),
        }
        self.profiles["mismatch"] = {
            "rows": len(mismatch),
            "relative_efficiency_ranges": {
                column: {
                    "min": mismatch[column].min(skipna=True),
                    "max": mismatch[column].max(skipna=True),
                    "nulls": int(mismatch[column].isna().sum()),
                }
                for column in mismatch.columns
                if column.startswith("relative_")
            },
        }
        self.profiles["chromatin"] = {
            "rows": len(chromatin),
            "columns": len(chromatin.columns),
            "pe_label_non_null": int(pe.notna().sum()),
            "pe_label_quantiles": pe.quantile([0, 0.01, 0.25, 0.5, 0.75, 0.99, 1]).to_dict(),
        }
        self.profiles["supporting_catalog"] = catalog_summary
        return designs, target_loci, on_target

    def _feature_columns(self, feature_set: str) -> list[str]:
        definition = self.registry["feature_sets"][feature_set]
        inherited: list[str] = []
        if definition.get("inherits"):
            inherited = self._feature_columns(definition["inherits"])
        return inherited + list(definition["features"])

    def audit_features(self, designs: pd.DataFrame, on_target: pd.DataFrame) -> None:
        print(
            "[4/8] Feature schemas, leakage exclusions, inheritance, and context joins", flush=True
        )
        f0_columns = self._feature_columns("F0_core_v1")
        f1_columns = self._feature_columns("F1_sequence_v1")
        context_feature_columns = self._feature_columns("F1_context_v1")
        f0 = pd.read_parquet(self.package / "features" / "f0_core_v1.parquet")
        f1 = pd.read_parquet(self.package / "features" / "f1_sequence_v1.parquet")

        expected_keys = set(designs["design_id"])
        key_ok = (
            not f0["design_id"].duplicated().any()
            and not f1["design_id"].duplicated().any()
            and set(f0["design_id"]) == expected_keys
            and set(f1["design_id"]) == expected_keys
        )
        schemas_ok = [
            column
            for column in f0.columns
            if column not in {"design_id", "feature_status", "feature_failure_codes"}
        ] == f0_columns and [
            column
            for column in f1.columns
            if column not in {"design_id", "feature_status", "feature_failure_codes"}
        ] == f1_columns
        self.check(
            "features",
            "f0_f1_keys_and_registered_column_order_exact",
            key_ok and schemas_ok,
            evidence={
                "designs": len(designs),
                "f0_rows": len(f0),
                "f1_rows": len(f1),
                "f0_width": len(f0_columns),
                "f1_width": len(f1_columns),
            },
        )

        never = {name.lower() for name in self.registry["never_features"]}
        forbidden_tokens = {
            "source",
            "publication",
            "sheet",
            "excel",
            "outcome",
            "label",
            "prediction",
            "score",
            "upstream",
            "split",
            "fold",
            "model",
        }
        leaked = sorted(
            feature
            for feature in context_feature_columns
            if feature.lower() in never or set(feature.lower().split("_")) & forbidden_tokens
        )
        self.check(
            "features",
            "registered_features_exclude_ids_labels_predictions_and_upstream_splits",
            not leaked,
            evidence={"leaked_columns": leaked},
        )

        f0_sorted = f0.sort_values("design_id").reset_index(drop=True)
        f1_sorted = f1.sort_values("design_id").reset_index(drop=True)
        f0_inheritance_ok = f0_sorted["design_id"].equals(f1_sorted["design_id"]) and f0_sorted[
            f0_columns
        ].equals(f1_sorted[f0_columns])
        self.check(
            "features",
            "f1_sequence_inherits_f0_values_exactly",
            f0_inheritance_ok,
            evidence={"rows_compared": len(f0_sorted), "columns_compared": len(f0_columns)},
        )

        f1_by_design = f1.set_index("design_id")
        on_target_context_hash = pd.Series(
            pd.util.hash_pandas_object(on_target[CONTEXT_COLUMNS], index=False).to_numpy(),
            index=on_target["observation_id"],
        )
        context_path = self.package / "features" / "f1_context_v1.parquet"
        context_keys = pd.read_parquet(context_path, columns=["observation_id", "design_id"])
        context_key_ok = (
            not context_keys["observation_id"].duplicated().any()
            and set(context_keys["observation_id"]) == set(on_target["observation_id"])
            and context_keys.set_index("observation_id")["design_id"]
            .sort_index()
            .equals(on_target.set_index("observation_id")["design_id"].sort_index())
        )
        feature_mismatches = 0
        context_mismatches = 0
        checked_feature_rows = 0
        checked_context_rows = 0
        scan_columns = ["observation_id", "design_id", *f1_columns, *CONTEXT_COLUMNS]
        for batch in pq.ParquetFile(context_path).iter_batches(
            columns=scan_columns, batch_size=20000
        ):
            frame = batch.to_pandas()
            nonnull = frame["design_id"].notna()
            observed_features = frame.loc[nonnull, f1_columns].reset_index(drop=True)
            expected_features = f1_by_design.reindex(frame.loc[nonnull, "design_id"])[
                f1_columns
            ].reset_index(drop=True)
            row_mismatch = np.zeros(len(observed_features), dtype=bool)
            for column in f1_columns:
                if pd.api.types.is_numeric_dtype(expected_features[column]):
                    row_mismatch |= ~np.isclose(
                        observed_features[column].to_numpy(dtype=float),
                        expected_features[column].to_numpy(dtype=float),
                        rtol=0,
                        atol=0,
                        equal_nan=True,
                    )
                else:
                    row_mismatch |= (
                        observed_features[column].fillna("<NULL>").astype(str).to_numpy()
                        != expected_features[column].fillna("<NULL>").astype(str).to_numpy()
                    )
            feature_mismatches += int(row_mismatch.sum())
            checked_feature_rows += int(nonnull.sum())
            observed_context_hash = pd.util.hash_pandas_object(
                frame[CONTEXT_COLUMNS], index=False
            ).to_numpy()
            expected_context_hash = on_target_context_hash.reindex(
                frame["observation_id"]
            ).to_numpy()
            context_mismatches += int(
                np.count_nonzero(observed_context_hash != expected_context_hash)
            )
            checked_context_rows += len(frame)
        self.check(
            "features",
            "f1_context_keys_inherited_sequence_features_and_context_values_exact",
            context_key_ok and feature_mismatches == 0 and context_mismatches == 0,
            evidence={
                "rows": len(context_keys),
                "feature_rows_compared": checked_feature_rows,
                "sequence_feature_columns": len(f1_columns),
                "feature_hash_mismatches": feature_mismatches,
                "context_rows_compared": checked_context_rows,
                "context_hash_mismatches": context_mismatches,
                "null_design_rows": int(context_keys["design_id"].isna().sum()),
            },
        )

        feature_nulls = f1[f1_columns].isna().sum()
        nonzero_nulls = feature_nulls[feature_nulls.gt(0)].sort_values(ascending=False)
        failure_counts = f1["feature_failure_codes"].value_counts(dropna=False).to_dict()
        only_expected_null = set(nonzero_nulls.index) <= {"tm_rtt_dna_dna_mismatch"}
        expected_failure_code = set(f1["feature_failure_codes"].dropna().unique()) <= {
            "tm_rtt_dna_dna_mismatch:unavailable"
        }
        self.check(
            "features",
            "feature_missingness_is_confined_to_registered_mismatch_tm_failure",
            only_expected_null and expected_failure_code,
            severity="medium",
            evidence={
                "nonzero_null_columns": nonzero_nulls.to_dict(),
                "failure_code_counts": failure_counts,
            },
        )
        self.profiles["features"] = {
            "f0_rows": len(f0),
            "f1_rows": len(f1),
            "f1_context_rows": len(context_keys),
            "f1_nonzero_null_columns": nonzero_nulls.to_dict(),
            "f1_status_counts": f1["feature_status"].value_counts(dropna=False).to_dict(),
        }

    @staticmethod
    def encode_dna(sequence: str) -> int:
        value = 0
        code = {"A": 0, "C": 1, "G": 2, "T": 3}
        for base in sequence:
            value = (value << 2) | code[base]
        return value

    def audit_overlap_reports(self, target_loci: pd.DataFrame, on_target: pd.DataFrame) -> None:
        print("[5/8] Duplicate and cross-source overlap reports", flush=True)
        valid = on_target.dropna(subset=["design_id", "target_locus_id"])
        by_source_design = {
            source: set(frame["design_id"]) for source, frame in valid.groupby("source_study")
        }
        by_source_target = {
            source: set(frame["target_locus_id"]) for source, frame in valid.groupby("source_study")
        }
        exact_designs = by_source_design["DeepPrime"] & by_source_design["PRIDICT2"]
        exact_targets = by_source_target["DeepPrime"] & by_source_target["PRIDICT2"]
        design_report = pd.read_parquet(
            self.package / "reports" / "cross_source_exact_design_observations.parquet"
        )
        target_report = pd.read_parquet(
            self.package / "reports" / "cross_source_exact_target_observations.parquet"
        )
        expected_design_obs = set(
            valid.loc[valid["design_id"].isin(exact_designs), "observation_id"]
        )
        expected_target_obs = set(
            valid.loc[valid["target_locus_id"].isin(exact_targets), "observation_id"]
        )
        self.check(
            "overlap",
            "exact_cross_source_design_and_target_reports_are_complete",
            set(design_report["observation_id"]) == expected_design_obs
            and set(target_report["observation_id"]) == expected_target_obs,
            evidence={
                "exact_design_ids": len(exact_designs),
                "exact_design_report_rows": len(design_report),
                "exact_target_ids": len(exact_targets),
                "exact_target_report_rows": len(target_report),
            },
        )
        duplicate_report = pd.read_parquet(
            self.package / "reports" / "duplicate_observation_ids.parquet"
        )
        duplicate_ids = on_target.loc[
            on_target["observation_id"].duplicated(keep=False), "observation_id"
        ]
        self.check(
            "overlap",
            "duplicate_observation_report_matches_recomputation",
            set(duplicate_report["observation_id"]) == set(duplicate_ids),
            evidence={"duplicate_observation_ids": int(duplicate_ids.nunique())},
        )

        windows = target_loci.set_index("target_locus_id")["oriented_74nt_window"]
        pridict_lookup = {
            self.encode_dna(windows[target_id]): target_id
            for target_id in by_source_target["PRIDICT2"]
        }
        independently_found: set[tuple[str, str]] = set()
        shifts = [2 * (73 - position) for position in range(74)]
        for deep_id in sorted(by_source_target["DeepPrime"]):
            encoded = self.encode_dna(windows[deep_id])
            for shift in shifts:
                original = (encoded >> shift) & 3
                cleared = encoded & ~(3 << shift)
                for replacement in range(4):
                    if replacement == original:
                        continue
                    neighbor = cleared | (replacement << shift)
                    pridict_id = pridict_lookup.get(neighbor)
                    if pridict_id is not None:
                        independently_found.add((deep_id, pridict_id))
        near_report = pd.read_parquet(
            self.package / "reports" / "cross_source_near_target_pairs.parquet"
        )
        reported = set(
            zip(
                near_report["deepprime_target_locus_id"],
                near_report["pridict2_target_locus_id"],
                strict=True,
            )
        )
        self.check(
            "overlap",
            "hamming_distance_1_report_is_complete_by_independent_neighbor_enumeration",
            reported == independently_found,
            evidence={
                "reported_pairs": len(reported),
                "independently_found_pairs": len(independently_found),
                "missing_from_report": len(independently_found - reported),
                "unexpected_in_report": len(reported - independently_found),
            },
        )
        self.profiles["overlap"] = {
            "cross_source_exact_design_ids": len(exact_designs),
            "cross_source_exact_target_ids": len(exact_targets),
            "cross_source_hamming1_target_pairs": len(independently_found),
        }

    def audit_quarantine_and_recoveries(self) -> None:
        print("[6/8] Quarantine and deterministic recoveries", flush=True)
        quarantine = pd.read_parquet(self.package / "quarantine" / "rows.parquet")
        recoveries = pd.read_parquet(self.package / "reports" / "deterministic_recoveries.parquet")
        allowed_quarantine = {
            ("canonicalization", "declared_edit_absent"),
            ("label", "absolute_efficiency_out_of_range"),
        }
        observed_quarantine = set(
            zip(quarantine["failure_stage"], quarantine["failure_code"], strict=True)
        )
        self.check(
            "quarantine",
            "quarantine_events_are_explicit_and_expected",
            len(quarantine) == int(self.manifest["counts"]["quarantine_rows"])
            and observed_quarantine <= allowed_quarantine
            and quarantine["failure_detail"].notna().all(),
            evidence={
                "rows": len(quarantine),
                "by_stage_code": quarantine.groupby(["failure_stage", "failure_code"])
                .size()
                .to_dict(),
            },
        )
        expected_recoveries = int(
            self.contract["inputs"]["pridict2"]["expected_rows"][
                "sheet_2_deterministic_target_pair_recoveries"
            ]
        )
        recovery_ok = (
            len(recoveries) == expected_recoveries
            and not recoveries["source_record_id"].duplicated().any()
            and set(recoveries["recovery_code"]) == {"wide_target_recovered_from_train_pair"}
            and recoveries["evidence_fields"]
            .eq(
                "wide_initial_train|wide_mutated_train|spacer|RTT|RT_initial_location|RT_mutated_location"
            )
            .all()
        )
        self.check(
            "recoveries",
            "all_36_recoveries_are_registered_unique_and_evidence_bound",
            recovery_ok,
            evidence={"rows": len(recoveries), "expected": expected_recoveries},
        )
        self.profiles["quarantine"] = {
            "rows": len(quarantine),
            "by_stage_code": {
                f"{stage}:{code}": int(count)
                for (stage, code), count in quarantine.groupby(["failure_stage", "failure_code"])
                .size()
                .items()
            },
        }

    def audit_source_recalculation_interpretation(self) -> None:
        print("[7/8] Source-feature recalculation audit semantics", flush=True)
        report = json.loads(
            (self.package / "reports" / "source_recalculation_audit.json").read_text()
        )
        metrics = report["metrics"]
        zero_mismatch_expected = [
            name for name, value in metrics.items() if value["mismatch_count"] == 0
        ]
        baseafter = metrics["PRIDICT2.baseafter__vs__base_after_edit"]
        raw = pd.read_parquet(
            self.package / "raw_mirror" / "pridict2__2.parquet",
            columns=["__source_record_id", "Correction_Type", "Correction_Length", "baseafter"],
        ).rename(columns={"__source_record_id": "source_record_id"})
        observations = pd.read_parquet(
            self.package / "tasks" / "pegRNA_on_target.parquet",
            columns=["source_record_id", "source_study", "source_sheet", "design_id"],
        )
        mapping = observations.query(
            "source_study == 'PRIDICT2' and source_sheet == '2'"
        ).drop_duplicates("source_record_id")
        design_bases = pd.read_parquet(
            self.package / "tables" / "designs.parquet",
            columns=["design_id", "edit_type", "edit_length", "base_after_edit"],
        )
        joined = raw.merge(mapping, on="source_record_id").merge(design_bases, on="design_id")
        mismatch = joined["baseafter"].str.upper().ne(joined["base_after_edit"].str.upper())
        mismatch_by_edit = (
            joined.assign(mismatch=mismatch)
            .groupby("edit_type")["mismatch"]
            .agg(["sum", "count"])
            .to_dict(orient="index")
        )
        only_multibase_replacements = (
            joined.loc[mismatch, "edit_type"].eq("substitution").all()
            and joined.loc[mismatch, "edit_length"].gt(1).all()
        )
        self.check(
            "source_recalculation",
            "source_recalculation_report_has_expected_exact_geometry_checks",
            len(zero_mismatch_expected) >= 30,
            evidence={"zero_mismatch_geometry_metrics": zero_mismatch_expected},
        )
        self.check(
            "source_recalculation",
            "base_after_definition_difference_is_explained_in_report_interpretation",
            "baseafter" in json.dumps(report.get("interpretation", {})).lower(),
            severity="medium",
            evidence={
                "mismatch_count": int(baseafter["mismatch_count"]),
                "mismatch_by_edit_type": mismatch_by_edit,
                "only_multibase_replacements": bool(only_multibase_replacements),
                "reason": "PRIDICT2 source baseafter is adjacent to the first edited base for multibase replacements; v1 uses the base after the full edit span.",
            },
        )
        self.profiles["source_recalculation"] = {
            "metric_count": len(metrics),
            "base_after_mismatch_count": int(baseafter["mismatch_count"]),
            "base_after_mismatch_by_edit_type": mismatch_by_edit,
        }

    def audit_split_readiness(self, on_target: pd.DataFrame) -> None:
        print("[8/8] Downstream split and training-readiness risks", flush=True)
        strict = on_target[
            on_target["source_study"].eq("DeepPrime")
            & on_target["editor_system"].eq("PE2max")
            & on_target["cell_line"].isin(["HEK293T", "A549", "HeLa", "DLD1"])
            & on_target["normalization_status"].eq("ok")
        ]
        cell_profile = strict.groupby("cell_line").agg(
            rows=("observation_id", "size"),
            targets=("target_locus_id", "nunique"),
            designs=("design_id", "nunique"),
        )
        expected = {
            "HEK293T": None,
            "A549": None,
            "HeLa": (4050, 3503),
            "DLD1": (4085, 3533),
        }
        expected_train_rows = 8023
        expected_train_targets = 3553
        train = strict[strict["cell_line"].isin(["HEK293T", "A549"])]
        evidence = {
            "by_cell": cell_profile.to_dict(orient="index"),
            "HEK293T+A549": {
                "rows": len(train),
                "targets": int(train["target_locus_id"].nunique()),
            },
        }
        route_counts_ok = (
            len(train) == expected_train_rows
            and train["target_locus_id"].nunique() == expected_train_targets
            and tuple(cell_profile.loc["HeLa", ["rows", "targets"]]) == expected["HeLa"]
            and tuple(cell_profile.loc["DLD1", ["rows", "targets"]]) == expected["DLD1"]
        )
        self.check(
            "downstream_readiness",
            "strict_pe2max_route_counts_match_frozen_research_record",
            route_counts_ok,
            severity="medium",
            evidence=evidence,
        )
        training = pd.read_parquet(
            self.package / self.contract["training_views"]["pegRNA_on_target_training"]["output"]
        )
        required = on_target[
            on_target["normalization_status"].eq("ok")
            & on_target["editing_efficiency_fraction"].notna()
            & on_target["design_id"].notna()
            & on_target["target_locus_id"].notna()
        ]
        expected_rows = int(
            self.contract["training_views"]["pegRNA_on_target_training"]["expected_rows"]
        )
        self.check(
            "downstream_readiness",
            "materialized_training_view_matches_mandatory_filter",
            len(training) == expected_rows
            and len(required) == expected_rows
            and not training["observation_id"].duplicated().any()
            and set(training["observation_id"]) == set(required["observation_id"])
            and training["normalization_status"].eq("ok").all()
            and training["editing_efficiency_fraction"].notna().all()
            and training["design_id"].notna().all()
            and training["target_locus_id"].notna().all(),
            severity="medium",
            evidence={
                "full_task_rows": len(on_target),
                "training_view_rows": len(training),
                "expected_rows": expected_rows,
                "excluded_rows": len(on_target) - len(training),
                "mandatory_filter": self.contract["training_views"]["pegRNA_on_target_training"][
                    "mandatory_filter"
                ],
            },
        )
        self.profiles["strict_route"] = evidence
        self.profiles["training_view"] = {
            "full_task_rows": len(on_target),
            "training_view_rows": len(training),
            "excluded_rows": len(on_target) - len(training),
            "status_counts": training["normalization_status"].value_counts().to_dict(),
        }

    def run(self, *, skip_raw: bool) -> dict[str, Any]:
        self.audit_manifest_and_versions()
        self.audit_raw_mirror(skip_raw)
        designs, target_loci, on_target = self.audit_entities_and_tasks()
        self.audit_features(designs, on_target)
        self.audit_overlap_reports(target_loci, on_target)
        self.audit_quarantine_and_recoveries()
        self.audit_source_recalculation_interpretation()
        self.audit_split_readiness(on_target)
        failed = [item for item in self.checks if not item["passed"]]
        by_severity = Counter(item["severity_if_failed"] for item in failed)
        return {
            "audited_at_utc": datetime.now(UTC).isoformat(),
            "package": display_path(self.package),
            "manifest_generated_at_utc": self.manifest.get("generated_at_utc"),
            "summary": {
                "checks": len(self.checks),
                "passed": len(self.checks) - len(failed),
                "failed": len(failed),
                "failed_by_severity": dict(by_severity),
            },
            "checks": self.checks,
            "metrics": self.metrics,
            "profiles": self.profiles,
        }


def main() -> int:
    args = parse_args()
    audit = Audit(args.package, args.project_config)
    result = audit.run(skip_raw=args.skip_full_raw_mirror)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(json_safe(result), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result["summary"], ensure_ascii=False), flush=True)
    print(f"Wrote {args.output}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
