from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pandas as pd
from common import REPO_ROOT, resolve_path, sha256_file, write_json

RAW_COLUMNS = [
    "observation_id",
    "source_study",
    "source_dataset_id",
    "source_sheet",
    "upstream_split",
    "upstream_fold",
    "upstream_model",
    "cell_line",
    "editor_system",
    "scaffold_class",
    "spacer",
    "pbs",
    "rtt",
    "oriented_74nt_window",
    "edit_length",
    "edit_type_substitution",
    "edit_type_insertion",
    "edit_type_deletion",
]

SEQUENCE_COLUMNS = ["spacer", "rtt", "pbs", "full_unedited", "full_edited"]
DNA_RE = re.compile(r"^[ACGT]+$")


def load_adapter(adapter_dir: Path) -> ModuleType:
    source = adapter_dir / "build_inputs.py"
    spec = importlib.util.spec_from_file_location("tfm_optiprime_input_adapter", source)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load OptiPrime input adapter from {source}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def infer_edit_types(frame: pd.DataFrame) -> pd.Series:
    mapping = {
        "edit_type_substitution": "substitution",
        "edit_type_insertion": "insertion",
        "edit_type_deletion": "deletion",
    }
    active = frame[list(mapping)].fillna(0).astype(float).gt(0.5)
    invalid = active.sum(axis=1).ne(1)
    if invalid.any():
        examples = frame.loc[invalid, "observation_id"].head(5).tolist()
        raise ValueError(f"edit type is not one-hot for {invalid.sum()} rows: {examples}")
    return active.idxmax(axis=1).map(mapping)


def _repo_relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT.resolve()))
    except ValueError:
        return str(path.resolve())


def _validate_sequences(frame: pd.DataFrame) -> None:
    if frame[SEQUENCE_COLUMNS].isna().any().any():
        raise ValueError("OptiPrime input contains missing sequences")
    for column in SEQUENCE_COLUMNS:
        invalid = ~frame[column].map(lambda value: bool(DNA_RE.fullmatch(str(value))))
        if invalid.any():
            examples = frame.loc[invalid, ["observation_id", column]].head(3)
            raise ValueError(f"invalid DNA sequence in {column}:\n{examples}")
    if frame.full_unedited.str.len().lt(30).any():
        raise ValueError("OptiPrime requires at least 30 nt of unedited context")
    if frame.rtt.str.len().gt(50).any():
        raise ValueError("RTT length exceeds the 50-step released OptiPrime graph")


def build_optiprime_inputs(
    config: dict,
    pairs_path: Path,
    run_root: Path,
) -> Path:
    pairs = pd.read_parquet(pairs_path)
    roles = pd.concat(
        [
            pairs[["observation_id", "cell"]],
            pairs[["donor_observation_id", "cell"]].rename(
                columns={"donor_observation_id": "observation_id"}
            ),
        ],
        ignore_index=True,
    ).drop_duplicates()
    cross_cell = roles.groupby("observation_id").cell.nunique().gt(1)
    if cross_cell.any():
        raise ValueError(f"{cross_cell.sum()} observations occur in multiple analysis cells")

    wanted_ids = set(roles.observation_id)
    raw = pd.read_parquet(resolve_path(config["paths"]["wide_table"]), columns=RAW_COLUMNS)
    raw = raw.loc[raw.observation_id.isin(wanted_ids)].drop_duplicates("observation_id")
    missing = wanted_ids - set(raw.observation_id)
    if missing:
        raise ValueError(f"{len(missing)} pair observations are missing raw sequences")
    raw = raw.merge(roles, on="observation_id", how="inner", validate="one_to_one")
    if not raw.cell_line.eq(raw.cell).all():
        raise ValueError("analysis cell and raw-sequence cell metadata disagree")

    adapter = load_adapter(resolve_path(config["paths"]["optiprime_adapter"]))
    raw["edit_type"] = infer_edit_types(raw)
    raw["edit_length"] = raw.edit_length.astype(int)
    for column in ["spacer", "pbs", "rtt", "oriented_74nt_window"]:
        raw[column] = raw[column].astype(str).str.upper()
    raw["full_unedited"] = raw.oriented_74nt_window
    raw["full_edited"] = raw.apply(
        lambda row: adapter.reconstruct_edited(
            row.full_unedited, row.rtt, row.edit_type, row.edit_length
        ),
        axis=1,
    )
    _validate_sequences(raw)

    editor_columns = raw.apply(
        lambda row: adapter.map_editor(row.source_study, row.editor_system), axis=1
    ).apply(pd.Series)
    raw = pd.concat([raw, editor_columns], axis=1)
    raw["scaffold_name"] = raw.scaffold_class.map(adapter.map_scaffold)
    raw["group"] = raw.apply(
        lambda row: adapter.group_name(row.source_study, row.cell_line), axis=1
    )
    raw["time"] = raw.apply(lambda row: adapter.cell_time(row.source_study, row.cell_line), axis=1)
    raw["context_mapping_status"] = raw.apply(
        lambda row: adapter.context_mapping_status(
            row.source_study, row.cell_line, row.editor_system
        ),
        axis=1,
    )
    raw["weight"] = 1.0
    raw["edited_frac"] = 0.0
    raw["indel_frac"] = 0.0

    output_columns = [
        "observation_id",
        "spacer",
        "rtt",
        "pbs",
        "full_unedited",
        "full_edited",
        "scaffold_name",
        "motif",
        "cas9_type",
        "cas9_pam",
        "rt_name",
        "pe_type",
        "group",
        "time",
        "weight",
        "edited_frac",
        "indel_frac",
        *adapter.PROVENANCE_COLUMNS,
        "context_mapping_status",
        "cell",
        "edit_type",
        "edit_length",
    ]
    if raw.observation_id.duplicated().any():
        raise ValueError("duplicate observation IDs after raw-sequence assembly")

    input_root = run_root / "optiprime_inputs"
    entries = []
    for cell, cell_frame in raw.groupby("cell", sort=True):
        destination = input_root / str(cell) / "input.csv"
        destination.parent.mkdir(parents=True, exist_ok=True)
        cell_frame = cell_frame[output_columns].sort_values("observation_id")
        cell_frame.to_csv(destination, index=False)
        entries.append(
            {
                "cell": str(cell),
                "rows": len(cell_frame),
                "input_csv": _repo_relative(destination),
                "sha256": sha256_file(destination),
                "mapping_status_counts": {
                    str(key): int(value)
                    for key, value in cell_frame.context_mapping_status.value_counts().items()
                },
                "optiprime_group_counts": {
                    str(key): int(value) for key, value in cell_frame.group.value_counts().items()
                },
            }
        )

    manifest_path = run_root / "optiprime_input_manifest.json"
    write_json(
        manifest_path,
        {
            "format": "xudongran.tfm_optiprime_inputs.v1",
            "pairs_path": _repo_relative(pairs_path),
            "unique_sequence_rows": len(raw),
            "inputs": entries,
            "sequence_contract": (
                "Each OptiPrime row is reconstructed from spacer, PBS, RTT, and the "
                "oriented 74-nt genomic window. No 73-feature TFM vector is used."
            ),
        },
    )
    return manifest_path
