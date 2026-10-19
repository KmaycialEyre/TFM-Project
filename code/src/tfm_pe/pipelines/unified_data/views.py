"""Materialized, model-ready views derived from the verified unified package."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from .common import repository_relative, sha256

TRAINING_TASK = Path("tasks/pegRNA_on_target_training.parquet")
CONTEXT_FEATURES = Path("features/f1_context_v1.parquet")
DESIGNS = Path("tables/designs.parquet")
TARGET_LOCI = Path("tables/target_loci.parquet")
SEQUENCE_COLUMNS = ("spacer", "pbs", "rtt", "extension", "rtt_original")
CORE_NON_NULL = (
    "observation_id",
    "design_id",
    "target_locus_id",
    "editing_efficiency_fraction",
    "spacer",
    "pbs",
    "rtt",
    "oriented_74nt_window",
)


def materialize_training_table(package: str | Path, destination: str | Path) -> Path:
    """Join the clean label view with canonical sequences and registered F1 features."""

    package = Path(package).resolve()
    destination = Path(destination).resolve()
    training = pd.read_parquet(package / TRAINING_TASK)
    features = pd.read_parquet(package / CONTEXT_FEATURES)
    designs = pd.read_parquet(
        package / DESIGNS,
        columns=["design_id", *SEQUENCE_COLUMNS],
    )
    target_loci = pd.read_parquet(package / TARGET_LOCI)

    _require_unique(training, "observation_id", "training task")
    _require_unique(features, "observation_id", "context features")
    _require_unique(designs, "design_id", "designs")
    _require_unique(target_loci, "target_locus_id", "target loci")

    identity = training[["observation_id", "design_id"]].merge(
        features[["observation_id", "design_id"]],
        on="observation_id",
        how="left",
        validate="one_to_one",
        suffixes=("_task", "_feature"),
    )
    if identity["design_id_feature"].isna().any():
        raise ValueError("context features are missing training observations")
    if not identity["design_id_task"].equals(identity["design_id_feature"]):
        raise ValueError("design_id differs between training task and context features")

    feature_payload = features.drop(
        columns=[column for column in features if column in training and column != "observation_id"]
    )
    wide = training.merge(
        feature_payload,
        on="observation_id",
        how="left",
        validate="one_to_one",
    )
    wide = wide.merge(designs, on="design_id", how="left", validate="many_to_one")
    wide = wide.merge(
        target_loci,
        on="target_locus_id",
        how="left",
        validate="many_to_one",
    )
    _validate_wide(training, wide)

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".partial")
    pq.write_table(
        pa.Table.from_pandas(wide, preserve_index=False),
        temporary,
        compression="zstd",
        use_dictionary=True,
        write_statistics=True,
    )
    temporary.replace(destination)
    audit = _training_table_audit(package, destination, wide)
    _audit_path(destination).write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return destination


def verify_training_table(package: str | Path, table: str | Path) -> dict[str, Any]:
    package = Path(package).resolve()
    table = Path(table).resolve()
    training_rows = pq.ParquetFile(package / TRAINING_TASK).metadata.num_rows
    frame = pd.read_parquet(table)
    if len(frame) != training_rows:
        raise ValueError(f"wide table row mismatch: {len(frame)} != {training_rows}")
    _require_unique(frame, "observation_id", "wide table")
    missing = {column: int(frame[column].isna().sum()) for column in CORE_NON_NULL}
    if any(missing.values()):
        raise ValueError(f"wide table has null core fields: {missing}")
    if not frame["editing_efficiency_fraction"].between(0.0, 1.0).all():
        raise ValueError("wide table labels must be fractions in [0, 1]")
    sealed = sorted(set(frame["cell_line"].dropna()) & {"DLD1"})
    return {
        "status": "pass",
        "table": repository_relative(table),
        "rows": len(frame),
        "columns": len(frame.columns),
        "bytes": table.stat().st_size,
        "sha256": sha256(table),
        "label": "editing_efficiency_fraction",
        "label_unit": "fraction",
        "group_split_key": "target_locus_id",
        "experiment_split_applied": False,
        "sealed_cell_lines_present": sealed,
        "core_null_counts": missing,
    }


def _validate_wide(training: pd.DataFrame, wide: pd.DataFrame) -> None:
    if len(wide) != len(training):
        raise ValueError(f"wide table row mismatch: {len(wide)} != {len(training)}")
    if not wide["observation_id"].equals(training["observation_id"]):
        raise ValueError("wide table changed training observation order")
    missing = {column: int(wide[column].isna().sum()) for column in CORE_NON_NULL}
    if any(missing.values()):
        raise ValueError(f"wide table has null core fields: {missing}")


def _require_unique(frame: pd.DataFrame, key: str, label: str) -> None:
    if key not in frame:
        raise ValueError(f"{label} is missing {key}")
    duplicates = int(frame[key].duplicated().sum())
    if duplicates:
        raise ValueError(f"{label} has {duplicates} duplicate {key} values")


def _training_table_audit(
    package: Path,
    destination: Path,
    frame: pd.DataFrame,
) -> dict[str, Any]:
    sealed = sorted(set(frame["cell_line"].dropna()) & {"DLD1"})
    return {
        "format": "xudongran.unified_training_table.v1",
        "source_package": repository_relative(package),
        "table": repository_relative(destination),
        "rows": len(frame),
        "columns": len(frame.columns),
        "label": "editing_efficiency_fraction",
        "label_unit": "fraction",
        "group_split_key": "target_locus_id",
        "experiment_split_applied": False,
        "sealed_cell_lines_present": sealed,
        "usage": "apply an experiment-specific split before model fitting",
        "observation_id_unique": bool(frame["observation_id"].is_unique),
        "source_counts": {
            str(key): int(value) for key, value in frame["source_study"].value_counts().items()
        },
        "cell_line_counts": {
            str(key): int(value) for key, value in frame["cell_line"].value_counts().items()
        },
        "core_null_counts": {
            column: int(frame[column].isna().sum()) for column in CORE_NON_NULL
        },
    }


def _audit_path(destination: Path) -> Path:
    return destination.with_suffix(".audit.json")
