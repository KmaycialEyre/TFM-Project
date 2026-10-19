#!/usr/bin/env python3
"""Export compact, Git-friendly tables from a completed formal_v1 run."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


MAIN_TABLES = {
    "per_run_metrics.csv": "results/per_run_metrics_final.parquet",
    "per_cell_metrics.csv": "results/per_cell_metrics_final.parquet",
    "ranking.csv": "results/ranking_final.parquet",
}

OFFICIAL_TABLES = {
    "per_run_metrics.csv": "official_reference/results/per_run_metrics.parquet",
    "cell_summary.csv": "official_reference/results/cell_summary.parquet",
    "macro_summary.csv": "official_reference/results/macro_summary.parquet",
    "same_cell_comparison.csv": "official_reference/results/same_cell_comparison.parquet",
}

AUDIT_TABLES = {
    "pairwise_per_run.csv": "official_reference/contamination_audit/pairwise_per_run.parquet",
    "pairwise_per_cell.csv": "official_reference/contamination_audit/pairwise_per_cell.csv",
    "pairwise_per_weight.csv": "official_reference/contamination_audit/pairwise_per_weight.csv",
}

PROVENANCE_JSON = {
    "verification.json": "official_reference/provenance/verification.json",
    "pridict2_coverage.json": "official_reference/provenance/pridict2_coverage.json",
    "pridict2_reproduction.json": "official_reference/provenance/pridict2_reproduction.json",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _portable(value: Any) -> Any:
    """Remove machine-specific prefixes while preserving nested JSON structure."""
    if isinstance(value, dict):
        return {key: _portable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_portable(item) for item in value]
    if isinstance(value, str) and "/workspace/" in value:
        return "workspace/" + value.split("/workspace/", 1)[1]
    return value


def _read_table(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    raise ValueError(f"Unsupported table format: {path}")


def _export_table(source: Path, destination: Path, output_root: Path) -> dict[str, Any]:
    frame = _read_table(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(destination, index=False, float_format="%.12g")
    round_trip = pd.read_csv(destination)
    if round_trip.shape != frame.shape:
        raise RuntimeError(
            f"CSV round-trip changed shape for {destination}: "
            f"{frame.shape} -> {round_trip.shape}"
        )
    return {
        "path": destination.relative_to(output_root).as_posix(),
        "bytes": destination.stat().st_size,
        "sha256": _sha256(destination),
        "rows": int(frame.shape[0]),
        "columns": list(frame.columns),
        "source": source.as_posix(),
        "source_sha256": _sha256(source),
    }


def _export_json(
    source: Path,
    destination: Path,
    output_root: Path,
    *,
    replacements: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not source.exists():
        raise FileNotFoundError(source)
    payload = _portable(json.loads(source.read_text()))
    if replacements:
        if not isinstance(payload, dict):
            raise TypeError(f"Expected an object in {source}")
        payload.update(replacements)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )
    json.loads(destination.read_text())
    return {
        "path": destination.relative_to(output_root).as_posix(),
        "bytes": destination.stat().st_size,
        "sha256": _sha256(destination),
        "source": source.as_posix(),
        "source_sha256": _sha256(source),
    }


def export(run_root: Path, output_root: Path, source_git_commit: str) -> None:
    run_root = run_root.resolve()
    output_root = output_root.resolve()
    main_output = output_root / "main_experiment"
    official_output = output_root / "official_weights"

    for generated_dir in (main_output, official_output):
        if generated_dir.exists():
            shutil.rmtree(generated_dir)
        generated_dir.mkdir(parents=True)

    main_summary_source = run_root / "results/summary_final.json"
    main_summary = json.loads(main_summary_source.read_text())
    if not main_summary.get("complete"):
        raise RuntimeError("Main experiment summary is not marked complete")
    if main_summary.get("available_runs") != main_summary.get("expected_runs"):
        raise RuntimeError("Main experiment has missing runs")

    artifacts: list[dict[str, Any]] = []
    artifacts.append(
        _export_json(
            main_summary_source,
            main_output / "summary.json",
            output_root,
            replacements={
                "per_run_path": "main_experiment/per_run_metrics.csv",
                "per_cell_path": "main_experiment/per_cell_metrics.csv",
                "ranking_path": "main_experiment/ranking.csv",
            },
        )
    )
    for destination_name, source_name in MAIN_TABLES.items():
        artifacts.append(
            _export_table(
                run_root / source_name,
                main_output / destination_name,
                output_root,
            )
        )

    artifacts.append(
        _export_json(
            run_root / "official_reference/results/summary.json",
            official_output / "summary.json",
            output_root,
        )
    )
    for destination_name, source_name in OFFICIAL_TABLES.items():
        artifacts.append(
            _export_table(
                run_root / source_name,
                official_output / destination_name,
                output_root,
            )
        )

    provenance_output = official_output / "provenance"
    for destination_name, source_name in PROVENANCE_JSON.items():
        artifacts.append(
            _export_json(
                run_root / source_name,
                provenance_output / destination_name,
                output_root,
            )
        )

    audit_output = official_output / "contamination_audit"
    artifacts.append(
        _export_json(
            run_root / "official_reference/contamination_audit/audit_summary.json",
            audit_output / "audit_summary.json",
            output_root,
        )
    )
    for destination_name, source_name in AUDIT_TABLES.items():
        artifacts.append(
            _export_table(
                run_root / source_name,
                audit_output / destination_name,
                output_root,
            )
        )

    for artifact in artifacts:
        source = Path(artifact["source"])
        artifact["source"] = source.relative_to(run_root).as_posix()

    manifest = {
        "format": "xudongran.hek293t_cross_cell_published_results.v1",
        "experiment_id": "formal_v1",
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_git_commit": source_git_commit,
        "main_experiment_complete_runs": {
            "available": int(main_summary["available_runs"]),
            "expected": int(main_summary["expected_runs"]),
        },
        "artifacts": artifacts,
        "intentionally_excluded": [
            "model checkpoints and downloaded official weights",
            "row-level predictions and labels",
            "data splits, retrieved contexts, and feature caches",
            "training logs, restart states, and temporary checkpoints",
        ],
    }
    manifest_path = output_root / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-git-commit", required=True)
    args = parser.parse_args()
    export(args.run_root, args.output, args.source_git_commit)


if __name__ == "__main__":
    main()
