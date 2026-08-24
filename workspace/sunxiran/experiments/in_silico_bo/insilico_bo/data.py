from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .protocol import Protocol

META_COLUMNS = ("locus_id", "cell")


@dataclass(frozen=True)
class CandidatePool:
    ids: np.ndarray
    X: np.ndarray
    y: np.ndarray
    locus_id: np.ndarray
    cell: np.ndarray
    feature_names: tuple[str, ...]

    def __len__(self) -> int:
        return int(len(self.ids))


class LeakageError(ValueError):
    """Raised when a table or replay step would violate the frozen protocol."""


def _is_forbidden_cell(value: object, forbidden: tuple[str, ...]) -> bool:
    text = str(value).strip()
    return text in forbidden or text.upper() == "DLD1"


def load_pool(path: str | Path, protocol: Protocol) -> CandidatePool:
    frame = _read_table(Path(path))
    return pool_from_frame(frame, protocol)


def pool_from_frame(frame: pd.DataFrame, protocol: Protocol) -> CandidatePool:
    required = {protocol.id_column, protocol.label_column}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"pool is missing required columns: {sorted(missing)}")
    if frame[protocol.id_column].duplicated().any():
        raise ValueError("candidate_id must be unique")
    if "cell" in frame.columns and frame["cell"].map(
        lambda value: _is_forbidden_cell(value, protocol.forbidden_cells)
    ).any():
        raise LeakageError("DLD1 rows are sealed and cannot enter this replay")

    ids = frame[protocol.id_column].astype(str).to_numpy()
    y = pd.to_numeric(frame[protocol.label_column], errors="raise").to_numpy(dtype=float)
    if np.isnan(y).any():
        raise ValueError("y must be finite")
    locus = (
        frame["locus_id"].astype(str).to_numpy()
        if "locus_id" in frame.columns
        else np.array(["locus_0"] * len(frame))
    )
    cell = (
        frame["cell"].astype(str).to_numpy()
        if "cell" in frame.columns
        else np.array(["unspecified"] * len(frame))
    )
    feature_frame = frame.drop(columns=[protocol.id_column, protocol.label_column], errors="ignore")
    for column in META_COLUMNS:
        if column in feature_frame.columns:
            feature_frame = feature_frame.drop(columns=[column])
    numeric = feature_frame.select_dtypes(include=["number"])
    if numeric.shape[1] == 0:
        raise ValueError("pool needs at least one numeric feature column")
    if numeric.isna().any().any():
        raise ValueError("feature columns must be finite")
    return CandidatePool(
        ids=ids,
        X=numeric.to_numpy(dtype=float),
        y=y,
        locus_id=locus,
        cell=cell,
        feature_names=tuple(numeric.columns.astype(str)),
    )


def make_demo_pool(n: int = 240, n_loci: int = 8, seed: int = 42) -> CandidatePool:
    """Synthetic pool with a few high-efficiency clusters so BO can beat random."""

    rng = np.random.default_rng(seed)
    n_features = 8
    X = rng.normal(size=(n, n_features))
    locus = np.array([f"L{index % n_loci}" for index in range(n)])
    centers = rng.normal(scale=0.4, size=(3, n_features))
    y = 0.08 + 0.04 * rng.normal(size=n)
    for center in centers:
        y += 0.28 * np.exp(-((X - center) ** 2).sum(axis=1) / 1.6)
    y = np.clip(y, 0.0, 1.0)
    ids = np.array([f"c{index:04d}" for index in range(n)])
    return CandidatePool(
        ids=ids,
        X=X,
        y=y,
        locus_id=locus,
        cell=np.array(["demo"] * n),
        feature_names=tuple(f"f{index}" for index in range(n_features)),
    )


def demo_frame(pool: CandidatePool) -> pd.DataFrame:
    frame = pd.DataFrame(pool.X, columns=list(pool.feature_names))
    frame.insert(0, "candidate_id", pool.ids)
    frame["locus_id"] = pool.locus_id
    frame["cell"] = pool.cell
    frame["y"] = pool.y
    return frame


def _read_table(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".parquet":
        return pd.read_parquet(path)
    if suffix == ".csv":
        return pd.read_csv(path)
    raise ValueError(f"unsupported pool file: {path}")
