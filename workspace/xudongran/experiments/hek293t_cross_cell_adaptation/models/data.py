"""One-process data access shared by model-specific subprocesses."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from pipeline.config import ExperimentConfig
from pipeline.features import load_wide_table, select_by_ids
from pipeline.schema import LABEL, ROW_ID, FeatureContract
from pipeline.splits import load_source_split, load_target_split


@dataclass
class ExperimentData:
    config: ExperimentConfig
    contract: FeatureContract
    frame: pd.DataFrame

    @classmethod
    def load(cls, config: ExperimentConfig, *, include_sequences: bool = True) -> ExperimentData:
        contract = FeatureContract.from_registry(
            config.feature_registry_path, config.experiment["features"]["set"]
        )
        frame = load_wide_table(config.data_path, contract, include_sequences=include_sequences)
        return cls(config=config, contract=contract, frame=frame)

    def source(self, role: str | None = None) -> pd.DataFrame:
        split = load_source_split(self.config)
        if role is not None:
            split = split.loc[split.role.eq(role)]
        return select_by_ids(self.frame, split[ROW_ID])

    def target(self, cell: str, seed: int, role: str) -> pd.DataFrame:
        split = load_target_split(self.config, cell, seed)
        selected = split.loc[split.role.eq(role)].sort_values("selection_order")
        return select_by_ids(self.frame, selected[ROW_ID])

    def target_unlabeled(self, cell: str, seed: int) -> pd.DataFrame:
        """Materialize test inputs with the outcome column physically absent."""

        return self.target(cell, seed, "test").drop(columns=[LABEL])

    @staticmethod
    def labels(frame: pd.DataFrame) -> np.ndarray:
        values = frame[LABEL].to_numpy(dtype=np.float32)
        if not np.isfinite(values).all():
            raise ValueError("labels contain non-finite values")
        return values
