from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from .metrics import mae_safe, spearman_safe
from .reliability import coverage_score


def paired_design_overlap(
    source: pd.DataFrame,
    target: pd.DataFrame,
    *,
    key: str,
) -> dict[str, int]:
    src = set(source[key].astype(str))
    tgt = set(target[key].astype(str))
    return {
        "n_source": len(src),
        "n_target": len(tgt),
        "n_shared": len(src & tgt),
        "n_source_only": len(src - tgt),
        "n_target_only": len(tgt - src),
    }


def feature_collisions(frame: pd.DataFrame, feature_columns: list[str]) -> dict[str, int]:
    if not feature_columns:
        return {"n_rows": int(len(frame)), "n_unique_feature_rows": 0, "n_colliding_rows": 0}
    subset = frame[feature_columns].copy()
    unique = int(subset.drop_duplicates().shape[0])
    return {
        "n_rows": int(len(frame)),
        "n_unique_feature_rows": unique,
        "n_colliding_rows": int(len(frame) - unique),
    }


def all_zero_groups(frame: pd.DataFrame, group_col: str, label_col: str) -> pd.DataFrame:
    rows = []
    for group, part in frame.groupby(group_col, sort=False):
        values = pd.to_numeric(part[label_col], errors="coerce")
        rows.append(
            {
                "group": str(group),
                "n": int(len(part)),
                "n_zero": int((values.fillna(1.0) == 0).sum()),
                "all_zero": bool(len(part) and (values.fillna(1.0) == 0).all()),
                "constant": bool(values.nunique(dropna=True) <= 1),
                "label_min": float(values.min()) if values.notna().any() else float("nan"),
                "label_max": float(values.max()) if values.notna().any() else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def overlap_region_diagnostics(
    source_x: np.ndarray,
    target_x: np.ndarray,
    source_y: np.ndarray,
    target_y: np.ndarray,
    *,
    neighbors: int = 8,
) -> dict[str, Any]:
    coverage = coverage_score(target_x, source_x, neighbors=neighbors)
    if len(source_x) == 0 or len(target_x) == 0:
        return {"coverage": coverage, "nn_label_spearman": float("nan"), "nn_label_mae": float("nan")}
    scaler = StandardScaler()
    src = scaler.fit_transform(source_x)
    tgt = scaler.transform(target_x)
    k = min(int(neighbors), len(src))
    nn = NearestNeighbors(n_neighbors=k)
    nn.fit(src)
    _, indices = nn.kneighbors(tgt)
    neighbor_y = source_y[indices].mean(axis=1)
    rank = spearman_safe(target_y, neighbor_y)
    return {
        "coverage": coverage,
        "nn_label_spearman": rank.value,
        "nn_label_status": rank.status,
        "nn_label_mae": mae_safe(target_y, neighbor_y),
    }


def residual_after_linear_map(y_source_like: np.ndarray, y_target: np.ndarray) -> dict[str, float]:
    pred = np.asarray(y_source_like, dtype=float).reshape(-1, 1)
    truth = np.asarray(y_target, dtype=float)
    mask = np.isfinite(pred.reshape(-1)) & np.isfinite(truth)
    if mask.sum() < 3:
        return {"slope": float("nan"), "intercept": float("nan"), "residual_mae": float("nan")}
    model = LinearRegression().fit(pred[mask], truth[mask])
    fitted = model.predict(pred[mask])
    return {
        "slope": float(model.coef_[0]),
        "intercept": float(model.intercept_),
        "residual_mae": mae_safe(truth[mask], fitted),
    }


def classify_mechanism_hint(diag: dict[str, Any]) -> str:
    """Heuristic label only. Correlation is not causation."""

    coverage = float(diag.get("coverage", 0.0) or 0.0)
    rho = diag.get("nn_label_spearman")
    residual = diag.get("linear_residual_mae")
    slope = diag.get("linear_slope")
    if coverage < 0.25:
        return "support_insufficient_hypothesis"
    if rho is not None and np.isfinite(rho) and float(rho) < 0.15:
        return "conditional_or_reversal_hypothesis"
    if (
        slope is not None
        and residual is not None
        and np.isfinite(slope)
        and np.isfinite(residual)
        and abs(float(slope) - 1.0) > 0.25
        and float(residual) < 0.15
        and rho is not None
        and np.isfinite(rho)
        and float(rho) > 0.5
    ):
        return "scale_shift_hypothesis"
    return "unresolved_or_mixed"
