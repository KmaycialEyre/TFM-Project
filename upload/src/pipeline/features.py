"""Feature loading and HEK293T-fitted transformations."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .io import atomic_json
from .schema import (
    CATEGORICAL_DNA_WIDTHS,
    CELL,
    GROUP_ID,
    LABEL,
    ROW_ID,
    SEQUENCE_COLUMNS,
    FeatureContract,
    require_columns,
)

BASE_COLUMNS = (ROW_ID, GROUP_ID, CELL, LABEL, *SEQUENCE_COLUMNS)


def load_wide_table(
    path: str | Path,
    contract: FeatureContract,
    *,
    include_sequences: bool = True,
) -> pd.DataFrame:
    columns = [ROW_ID, GROUP_ID, CELL, LABEL, *contract.columns]
    if include_sequences:
        columns.extend(SEQUENCE_COLUMNS)
    frame = pd.read_parquet(path, columns=list(dict.fromkeys(columns)))
    require_columns(frame, columns)
    if frame[ROW_ID].isna().any() or frame[ROW_ID].duplicated().any():
        raise ValueError("observation_id must be present and globally unique")
    if frame[GROUP_ID].isna().any():
        raise ValueError("target_locus_id contains missing values in the training table")
    labels = frame[LABEL].to_numpy(dtype=np.float64)
    if not np.isfinite(labels).all() or ((labels < 0) | (labels > 1)).any():
        raise ValueError("editing_efficiency_fraction must be finite and lie in [0, 1]")
    return frame


def select_by_ids(frame: pd.DataFrame, row_ids: Iterable[str]) -> pd.DataFrame:
    requested = pd.Index(list(row_ids), dtype="object")
    indexed = frame.set_index(ROW_ID, drop=False)
    missing = requested.difference(indexed.index)
    if len(missing):
        raise KeyError(f"split references {len(missing)} absent observation IDs")
    return indexed.loc[requested].reset_index(drop=True)


def raw_numeric(frame: pd.DataFrame, contract: FeatureContract) -> np.ndarray:
    require_columns(frame, list(contract.columns))
    return _encode_features(frame, contract.columns)


def _encode_features(frame: pd.DataFrame, feature_names: tuple[str, ...]) -> np.ndarray:
    columns: list[np.ndarray] = []
    for feature in feature_names:
        categorical_width = CATEGORICAL_DNA_WIDTHS.get(feature)
        if categorical_width is None:
            columns.append(
                pd.to_numeric(frame[feature], errors="coerce")
                .to_numpy(dtype=np.float32)
                .reshape(-1, 1)
            )
            continue
        values = frame[feature].astype("string").fillna("").str.upper()
        for position in range(categorical_width):
            bases = values.str[position]
            columns.extend(
                bases.eq(base).to_numpy(dtype=np.float32).reshape(-1, 1)
                for base in "ACGT"
            )
    return np.concatenate(columns, axis=1)


@dataclass
class SourceFeatureTransformer:
    feature_names: tuple[str, ...]
    median: np.ndarray
    mean: np.ndarray
    scale: np.ndarray
    encoded_feature_names: tuple[str, ...] | None = None

    @classmethod
    def fit(cls, frame: pd.DataFrame, contract: FeatureContract) -> SourceFeatureTransformer:
        values = raw_numeric(frame, contract).astype(np.float64)
        with np.errstate(all="ignore"):
            median = np.nanmedian(values, axis=0)
        if not np.isfinite(median).all():
            bad = [
                contract.encoded_columns[index]
                for index in np.flatnonzero(~np.isfinite(median))
            ]
            raise ValueError(f"source data cannot impute entirely missing features: {bad}")
        imputed = np.where(np.isfinite(values), values, median)
        mean = imputed.mean(axis=0)
        scale = imputed.std(axis=0)
        scale[scale < 1e-8] = 1.0
        return cls(
            feature_names=contract.columns,
            median=median.astype(np.float32),
            mean=mean.astype(np.float32),
            scale=scale.astype(np.float32),
            encoded_feature_names=contract.encoded_columns,
        )

    def impute(self, frame: pd.DataFrame) -> np.ndarray:
        self._check(frame)
        values = _encode_features(frame, self.feature_names)
        if values.shape[1] != len(self.median):
            raise ValueError(
                f"encoded feature width changed: {values.shape[1]} != {len(self.median)}"
            )
        values = np.where(np.isfinite(values), values, self.median)
        if not np.isfinite(values).all():
            raise ValueError("imputed feature matrix still contains non-finite values")
        return values.astype(np.float32, copy=False)

    def transform(self, frame: pd.DataFrame) -> np.ndarray:
        return ((self.impute(frame) - self.mean) / self.scale).astype(np.float32, copy=False)

    def _check(self, frame: pd.DataFrame) -> None:
        missing = [column for column in self.feature_names if column not in frame]
        if missing:
            raise ValueError(f"feature frame is missing transformer columns: {missing}")

    def save(self, path: str | Path) -> None:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(f".{destination.name}.tmp.npz")
        np.savez_compressed(
            temporary,
            feature_names=np.asarray(self.feature_names, dtype="U"),
            encoded_feature_names=np.asarray(self.output_feature_names, dtype="U"),
            median=self.median,
            mean=self.mean,
            scale=self.scale,
        )
        temporary.replace(destination)
        atomic_json(
            destination.with_suffix(destination.suffix + ".json"),
            {
                "raw_feature_names": list(self.feature_names),
                "encoded_feature_names": list(self.output_feature_names),
                "raw_width": len(self.feature_names),
                "width": self.width,
            },
        )

    @classmethod
    def load(cls, path: str | Path) -> SourceFeatureTransformer:
        with np.load(Path(path), allow_pickle=False) as value:
            feature_names = tuple(map(str, value["feature_names"].tolist()))
            encoded_feature_names = (
                tuple(map(str, value["encoded_feature_names"].tolist()))
                if "encoded_feature_names" in value
                else feature_names
            )
            return cls(
                feature_names=feature_names,
                median=np.asarray(value["median"], dtype=np.float32),
                mean=np.asarray(value["mean"], dtype=np.float32),
                scale=np.asarray(value["scale"], dtype=np.float32),
                encoded_feature_names=encoded_feature_names,
            )

    def summary(self) -> dict[str, object]:
        return json.loads(
            json.dumps(
                {
                    "raw_feature_names": self.feature_names,
                    "encoded_feature_names": self.output_feature_names,
                    "raw_width": len(self.feature_names),
                    "width": self.width,
                }
            )
        )

    @property
    def output_feature_names(self) -> tuple[str, ...]:
        return self.encoded_feature_names or self.feature_names

    @property
    def width(self) -> int:
        return len(self.mean)
