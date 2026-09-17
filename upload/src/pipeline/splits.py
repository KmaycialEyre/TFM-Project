"""Deterministic, row- and target-locus-disjoint experiment splits."""

from __future__ import annotations

import json
import time
from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from .config import ExperimentConfig
from .io import atomic_json, atomic_parquet, sha256_file, stable_hash
from .schema import CELL, GROUP_ID, ROW_ID
from .state import UnitLock, UnitState


def prepare_splits(config: ExperimentConfig, *, force: bool = False) -> dict[str, Any]:
    output = config.run_root / "splits"
    manifest_path = output / "manifest.json"
    signature = stable_hash(
        {
            "data_size": config.data_path.stat().st_size,
            "data_mtime_ns": config.data_path.stat().st_mtime_ns,
            "data": config.experiment["data"],
        }
    )
    state = UnitState(config.run_root, "prepare_splits")
    if not force and state.is_complete(signature, [manifest_path]):
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    with UnitLock(state.lock_path):
        if not force and state.is_complete(signature, [manifest_path]):
            return json.loads(manifest_path.read_text(encoding="utf-8"))
        state.start(signature)
        try:
            metadata = pd.read_parquet(config.data_path, columns=[ROW_ID, GROUP_ID, CELL])
            _validate_metadata(metadata)
            data = config.experiment["data"]
            source_cell = str(data["source_cell"])
            source = metadata.loc[metadata[CELL].eq(source_cell)].sort_values(ROW_ID).reset_index()
            if len(source) != 360_809:
                raise ValueError(f"HEK293T row count changed: {len(source)} != 360809")
            splitter = GroupShuffleSplit(
                n_splits=1,
                test_size=float(data["source_validation_fraction"]),
                random_state=int(data["source_split_seed"]),
            )
            train_local, validation_local = next(
                splitter.split(source, groups=source[GROUP_ID].astype(str))
            )
            source_manifest = source.loc[:, [ROW_ID, GROUP_ID]].copy()
            source_manifest["row_position"] = source["index"].to_numpy(dtype=np.int64)
            source_manifest["role"] = "source_train"
            source_manifest.loc[validation_local, "role"] = "source_validation"
            if set(source.loc[train_local, GROUP_ID]) & set(source.loc[validation_local, GROUP_ID]):
                raise RuntimeError("HEK293T train/validation loci overlap")
            atomic_parquet(source_manifest, output / "source.parquet")

            counts: dict[str, Any] = {
                "source": {
                    "all": len(source_manifest),
                    "train": int((source_manifest.role == "source_train").sum()),
                    "validation": int((source_manifest.role == "source_validation").sum()),
                },
                "targets": {},
            }
            seeds = list(map(int, data["split_seeds"]))
            for cell in map(str, data["target_cells"]):
                target = metadata.loc[metadata[CELL].eq(cell)].sort_values(ROW_ID).reset_index()
                if target.empty:
                    raise ValueError(f"target cell has no rows: {cell}")
                shots = int(data.get("shots_by_cell", {}).get(cell, data["default_shots"]))
                if len(target) <= shots:
                    raise ValueError(f"target cell {cell} has only {len(target)} rows for {shots} shots")
                counts["targets"][cell] = {}
                for seed in seeds:
                    split = _target_split(
                        target,
                        shots=shots,
                        max_test_rows=int(data["max_test_rows"]),
                        seed=seed,
                    )
                    destination = output / "targets" / cell / f"seed_{seed}.parquet"
                    atomic_parquet(split, destination)
                    counts["targets"][cell][str(seed)] = {
                        "shots": int((split.role == "adaptation").sum()),
                        "test": int((split.role == "test").sum()),
                        "excluded_same_locus": int((split.role == "excluded_same_locus").sum()),
                        "split_sha256": sha256_file(destination),
                    }
            manifest = {
                "format": "xudongran.hek293t_cross_cell_splits.v1",
                "created_at_unix": time.time(),
                "signature": signature,
                "data_path": str(config.data_path),
                "data_size": config.data_path.stat().st_size,
                "data_sha256": sha256_file(config.data_path),
                "source_manifest_sha256": sha256_file(output / "source.parquet"),
                "seeds": seeds,
                "counts": counts,
            }
            atomic_json(manifest_path, manifest)
            state.complete(outputs={"manifest": str(manifest_path)}, metrics=counts)
            return manifest
        except BaseException as error:
            state.fail(error)
            raise


def _target_split(
    target: pd.DataFrame,
    *,
    shots: int,
    max_test_rows: int,
    seed: int,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(target))
    adaptation_local = order[:shots]
    adaptation_loci = set(target.iloc[adaptation_local][GROUP_ID].astype(str))
    is_adaptation = np.zeros(len(target), dtype=bool)
    is_adaptation[adaptation_local] = True
    same_locus = target[GROUP_ID].astype(str).isin(adaptation_loci).to_numpy() & ~is_adaptation
    eligible = np.flatnonzero(~is_adaptation & ~same_locus)
    test_local = rng.permutation(eligible)[: min(max_test_rows, len(eligible))]
    roles = np.full(len(target), "unused", dtype=object)
    roles[same_locus] = "excluded_same_locus"
    roles[adaptation_local] = "adaptation"
    roles[test_local] = "test"
    result = target.loc[:, [ROW_ID, GROUP_ID]].copy()
    result["row_position"] = target["index"].to_numpy(dtype=np.int64)
    result["role"] = roles
    result["seed"] = int(seed)
    result["selection_order"] = -1
    result.loc[adaptation_local, "selection_order"] = np.arange(shots, dtype=np.int64)
    result.loc[test_local, "selection_order"] = np.arange(len(test_local), dtype=np.int64)
    adaptation = result.loc[result.role.eq("adaptation")]
    test = result.loc[result.role.eq("test")]
    if len(adaptation) != shots or len(set(adaptation[ROW_ID]) & set(test[ROW_ID])):
        raise RuntimeError("target row split invariant failed")
    if set(adaptation[GROUP_ID]) & set(test[GROUP_ID]):
        raise RuntimeError("target locus split invariant failed")
    return result


def _validate_metadata(metadata: pd.DataFrame) -> None:
    if metadata[ROW_ID].isna().any() or metadata[ROW_ID].duplicated().any():
        raise ValueError("observation_id must be globally unique")
    if metadata[GROUP_ID].isna().any():
        raise ValueError("target_locus_id must be non-null")
    if "DLD1" not in set(metadata[CELL]):
        raise ValueError("expected sealed DLD1 rows are unexpectedly absent")


def load_target_split(config: ExperimentConfig, cell: str, seed: int) -> pd.DataFrame:
    path = config.path(config.experiment["data"].get("split_root", str(config.run_root / "splits"))) / "targets" / cell / f"seed_{seed}.parquet"
    if not path.is_file():
        raise FileNotFoundError(f"prepare splits before loading {cell}/{seed}: {path}")
    return pd.read_parquet(path)


def load_source_split(config: ExperimentConfig) -> pd.DataFrame:
    path = config.path(config.experiment["data"].get("split_root", str(config.run_root / "splits"))) / "source.parquet"
    if not path.is_file():
        raise FileNotFoundError(f"prepare splits before loading source: {path}")
    return pd.read_parquet(path)
