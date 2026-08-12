"""Read-only bridge to frozen data, splits, contexts, and TabPFN code."""

from __future__ import annotations

import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from config import MechanismConfig


@dataclass
class UpstreamRuntime:
    config: MechanismConfig
    upstream_config: Any
    data: Any
    transformer: Any
    source_x: np.ndarray
    source_frame: pd.DataFrame
    source_y: np.ndarray
    source_ids: np.ndarray
    groups: tuple[Any, ...]
    helpers: dict[str, Any]

    @classmethod
    def load(cls, config: MechanismConfig) -> UpstreamRuntime:
        _activate(config.upstream_experiment)
        from models.data import ExperimentData
        from pipeline.config import ExperimentConfig
        from pipeline.schema import GROUP_ID, LABEL, ROW_ID
        from stages.build_retrieval_cache import prepare_tfm_features

        upstream_config = ExperimentConfig.load(config.upstream_config)
        if upstream_config.run_root.resolve() != config.upstream_run.resolve():
            raise ValueError(
                "configured upstream run root differs from the frozen experiment config"
            )
        data = ExperimentData.load(upstream_config, include_sequences=False)
        transformer, source_x = prepare_tfm_features(upstream_config, data, force=False)
        source_frame = data.source()
        return cls(
            config=config,
            upstream_config=upstream_config,
            data=data,
            transformer=transformer,
            source_x=source_x,
            source_frame=source_frame,
            source_y=data.labels(source_frame),
            source_ids=source_frame[ROW_ID].astype(str).to_numpy(),
            groups=(),
            helpers={"ROW_ID": ROW_ID, "GROUP_ID": GROUP_ID, "LABEL": LABEL},
        )

    def new_model(self, device: str) -> Any:
        from stages.run_tfm_per_query import _new_pair_model

        return _new_pair_model(
            self.upstream_config,
            device=str(device),
            random_state=int(self.config.values["model"]["model_seed"]),
            context_budget=int(self.config.values["model"]["context_budget"]),
        )

    def cell_inputs(self, cell: str, query_count: int | None = None) -> CellInputs:
        from stages.run_tfm_per_query import _assemble_context_arrays

        row_id = self.helpers["ROW_ID"]
        group_id = self.helpers["GROUP_ID"]
        label = self.helpers["LABEL"]
        split_seed = int(self.config.values["upstream"]["split_seed"])
        test = self.data.target(cell, split_seed, "test").reset_index(drop=True)
        requested = int(
            query_count
            if query_count is not None
            else self.config.values["sampling"]["queries_per_cell"]
        )
        query_positions = locus_balanced_positions(
            test[group_id].astype(str).to_numpy(),
            count=min(requested, len(test)),
            random_seed=_cell_seed(
                int(self.config.values["sampling"]["random_seed"]),
                cell,
            ),
        )
        query = test.iloc[query_positions].reset_index(drop=True)
        pool_unlabeled = test.drop(columns=[label])
        query_unlabeled = query.drop(columns=[label])
        pool_x = self.transformer.transform(pool_unlabeled)
        query_x = self.transformer.transform(query_unlabeled)

        shots = self.data.target(cell, split_seed, "adaptation")
        shot_x = self.transformer.transform(shots)
        shot_y = self.data.labels(shots)
        shot_ids = shots[row_id].astype(str).to_numpy()
        source_indices = load_frozen_context_indices(
            self.config,
            cell=cell,
            seed=split_seed,
            query_ids=query[row_id].astype(str).tolist(),
            expected_source_rows=int(self.config.values["model"]["context_budget"]) - len(shots),
        )
        contexts, context_labels = _assemble_context_arrays(
            self.source_x,
            self.source_y,
            self.source_ids,
            shot_x,
            shot_y,
            shot_ids,
            source_indices,
        )
        reference = load_reference_predictions(
            self.config,
            cell=cell,
            seed=split_seed,
            query_ids=query[row_id].astype(str).tolist(),
        )
        metadata = pd.DataFrame(
            {
                "observation_id": query[row_id].astype(str),
                "target_locus_id": query[group_id].astype(str),
                "cell": str(cell),
                "truth": query[label].to_numpy(dtype=np.float32),
                "edit_type": _edit_type(query),
                "pool_position": query_positions.astype(np.int64),
                "reference_prediction": reference,
            }
        )
        if metadata["target_locus_id"].duplicated().any():
            raise RuntimeError("locus-balanced query selection returned a duplicate locus")
        return CellInputs(
            cell=str(cell),
            query_metadata=metadata,
            query_x=query_x,
            pool_x=pool_x,
            pool_ids=test[row_id].astype(str).to_numpy(),
            pool_loci=test[group_id].astype(str).to_numpy(),
            pool_edit_types=_edit_type(test),
            query_positions=query_positions,
            contexts=contexts,
            context_labels=context_labels,
            raw_feature_names=tuple(self.transformer.feature_names),
            encoded_feature_names=tuple(self.transformer.output_feature_names),
            feature_contract=str(self.data.contract.name),
        )


@dataclass(frozen=True)
class CellInputs:
    cell: str
    query_metadata: pd.DataFrame
    query_x: np.ndarray
    pool_x: np.ndarray
    pool_ids: np.ndarray
    pool_loci: np.ndarray
    pool_edit_types: np.ndarray
    query_positions: np.ndarray
    contexts: list[np.ndarray]
    context_labels: list[np.ndarray]
    raw_feature_names: tuple[str, ...]
    encoded_feature_names: tuple[str, ...]
    feature_contract: str


def locus_balanced_positions(
    loci: np.ndarray,
    *,
    count: int,
    random_seed: int,
) -> np.ndarray:
    values = np.asarray(loci, dtype=str).reshape(-1)
    if count < 1 or count > len(np.unique(values)):
        raise ValueError(
            f"requested {count} locus-balanced rows from {len(np.unique(values))} loci"
        )
    rng = np.random.default_rng(int(random_seed))
    by_locus: dict[str, list[int]] = {}
    for position, locus in enumerate(values):
        by_locus.setdefault(str(locus), []).append(position)
    selected_loci = rng.choice(
        np.asarray(sorted(by_locus), dtype=object),
        size=int(count),
        replace=False,
    )
    positions = [int(rng.choice(by_locus[str(locus)])) for locus in selected_loci]
    return np.asarray(sorted(positions), dtype=np.int64)


def load_frozen_context_indices(
    config: MechanismConfig,
    *,
    cell: str,
    seed: int,
    query_ids: list[str],
    expected_source_rows: int,
) -> np.ndarray:
    root = (
        config.upstream_run
        / "contexts"
        / str(config.values["upstream"]["context_method"])
        / str(cell)
        / f"seed_{int(seed)}"
        / "chunks"
    )
    if not root.is_dir():
        raise FileNotFoundError(f"frozen PolicyContext chunks are absent: {root}")
    wanted = set(query_ids)
    found: dict[str, np.ndarray] = {}
    for path in sorted(root.glob("chunk_*.npz")):
        with np.load(path, allow_pickle=False) as values:
            row_ids = list(map(str, values["row_ids"].tolist()))
            indices = np.asarray(values["source_indices"], dtype=np.int32)
        if indices.shape != (len(row_ids), int(expected_source_rows)):
            raise ValueError(f"context chunk width changed: {path} {indices.shape}")
        for row_id_value, row in zip(row_ids, indices, strict=True):
            if row_id_value in wanted:
                found[row_id_value] = row.copy()
        if len(found) == len(wanted):
            break
    missing = wanted - set(found)
    if missing:
        raise KeyError(f"{len(missing)} selected queries lack frozen contexts in {root}")
    return np.stack([found[row_id_value] for row_id_value in query_ids], axis=0)


def load_reference_predictions(
    config: MechanismConfig,
    *,
    cell: str,
    seed: int,
    query_ids: list[str],
) -> np.ndarray:
    path = (
        config.upstream_run
        / "predictions"
        / str(config.values["upstream"]["context_method"])
        / str(cell)
        / f"seed_{int(seed)}"
        / "predictions.parquet"
    )
    if not path.is_file():
        raise FileNotFoundError(f"upstream reference predictions are absent: {path}")
    frame = pd.read_parquet(path).set_index("observation_id")
    missing = set(query_ids) - set(frame.index.astype(str))
    if missing:
        raise KeyError(f"reference predictions lack {len(missing)} selected rows")
    return frame.loc[query_ids, "prediction"].to_numpy(dtype=np.float32)


def _edit_type(frame: pd.DataFrame) -> np.ndarray:
    names = ("substitution", "insertion", "deletion")
    values = np.stack(
        [frame[f"edit_type_{name}"].to_numpy(dtype=np.float32) for name in names],
        axis=1,
    )
    return np.asarray(names, dtype=object)[values.argmax(axis=1)].astype(str)


def _activate(path: Path) -> None:
    value = str(path.resolve())
    if value not in sys.path:
        sys.path.insert(0, value)


def _cell_seed(base: int, cell: str) -> int:
    digest = hashlib.sha256(f"{base}::{cell}".encode()).hexdigest()
    return int(digest[:8], 16)
