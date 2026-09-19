"""Domain marker injection for TFM in-context learning.

Provides:
1. Discrete relative domain markers: d_src = 0, d_shot = 1, d_query = 1.
2. Continuous domain shift scalars: Wasserstein / MMD distance condition features.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
from scipy.stats import wasserstein_distance
from sklearn.preprocessing import StandardScaler


@dataclass(frozen=True)
class DomainMarkerConfig:
    """Domain marker configuration."""

    mode: Literal["discrete", "continuous", "hybrid"] = "discrete"
    src_marker_val: float = 0.0
    tgt_marker_val: float = 1.0


@dataclass(frozen=True)
class DomainMarkerFrame:
    """Feature matrices augmented with domain markers."""

    X_source: np.ndarray
    X_shot: np.ndarray
    X_query: np.ndarray
    marker_names: list[str]


def inject_discrete_domain_markers(
    X_source: np.ndarray,
    X_shot: np.ndarray,
    X_query: np.ndarray,
    config: DomainMarkerConfig | None = None,
) -> DomainMarkerFrame:
    """Appends query-relative discrete domain marker column."""
    if config is None:
        config = DomainMarkerConfig()

    n_src = len(X_source)
    n_shot = len(X_shot)
    n_query = len(X_query)

    col_src = np.full((n_src, 1), config.src_marker_val, dtype=np.float32)
    col_shot = np.full((n_shot, 1), config.tgt_marker_val, dtype=np.float32)
    col_query = np.full((n_query, 1), config.tgt_marker_val, dtype=np.float32)

    X_src_aug = np.hstack([X_source, col_src]) if n_src > 0 else np.empty((0, X_source.shape[1] + 1))
    X_shot_aug = np.hstack([X_shot, col_shot]) if n_shot > 0 else np.empty((0, X_shot.shape[1] + 1))
    X_query_aug = np.hstack([X_query, col_query]) if n_query > 0 else np.empty((0, X_query.shape[1] + 1))

    return DomainMarkerFrame(
        X_source=X_src_aug,
        X_shot=X_shot_aug,
        X_query=X_query_aug,
        marker_names=["domain_relative_marker"],
    )


def compute_continuous_domain_distance(
    X_source: np.ndarray,
    X_target: np.ndarray,
    metric: Literal["wasserstein", "euclidean_centroid"] = "wasserstein",
) -> float:
    """Computes continuous domain shift distance between source and target feature distributions."""
    if len(X_source) == 0 or len(X_target) == 0:
        return 0.0

    scaler = StandardScaler().fit(X_source)
    s_norm = scaler.transform(X_source)
    t_norm = scaler.transform(X_target)

    if metric == "wasserstein":
        # Average 1D 1-Wasserstein distance across feature dimensions
        distances = [
            wasserstein_distance(s_norm[:, dim], t_norm[:, dim])
            for dim in range(s_norm.shape[1])
        ]
        return float(np.mean(distances))
    elif metric == "euclidean_centroid":
        c_src = np.mean(s_norm, axis=0)
        c_tgt = np.mean(t_norm, axis=0)
        return float(np.linalg.norm(c_src - c_tgt))
    else:
        raise ValueError(f"Unknown metric: {metric}")


def inject_continuous_domain_shift(
    X_source: np.ndarray,
    X_shot: np.ndarray,
    X_query: np.ndarray,
    metric: Literal["wasserstein", "euclidean_centroid"] = "wasserstein",
) -> DomainMarkerFrame:
    """Computes continuous shift severity and appends as conditioning feature."""
    # Compute continuous shift distance between source pool and target shots (or query if few shots)
    target_ref = X_shot if len(X_shot) >= 2 else X_query
    shift_val = compute_continuous_domain_distance(X_source, target_ref, metric=metric)

    col_src = np.zeros((len(X_source), 1), dtype=np.float32)
    col_shot = np.full((len(X_shot), 1), shift_val, dtype=np.float32)
    col_query = np.full((len(X_query), 1), shift_val, dtype=np.float32)

    X_src_aug = np.hstack([X_source, col_src]) if len(X_source) > 0 else np.empty((0, X_source.shape[1] + 1))
    X_shot_aug = np.hstack([X_shot, col_shot]) if len(X_shot) > 0 else np.empty((0, X_shot.shape[1] + 1))
    X_query_aug = np.hstack([X_query, col_query]) if len(X_query) > 0 else np.empty((0, X_query.shape[1] + 1))

    return DomainMarkerFrame(
        X_source=X_src_aug,
        X_shot=X_shot_aug,
        X_query=X_query_aug,
        marker_names=[f"domain_continuous_distance_{metric}"],
    )
