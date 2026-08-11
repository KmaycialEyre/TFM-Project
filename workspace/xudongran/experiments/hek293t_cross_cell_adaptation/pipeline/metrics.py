"""Regression metrics with explicit finite-value and small-sample handling."""

from __future__ import annotations

import numpy as np
from scipy.stats import pearsonr, spearmanr
from sklearn.metrics import mean_absolute_error, mean_squared_error


def regression_metrics(y_true: np.ndarray, prediction: np.ndarray) -> dict[str, float | int]:
    truth = np.asarray(y_true, dtype=np.float64).reshape(-1)
    pred = np.asarray(prediction, dtype=np.float64).reshape(-1)
    if truth.shape != pred.shape or len(truth) == 0:
        raise ValueError(f"metric inputs are empty or misaligned: {truth.shape} vs {pred.shape}")
    if not np.isfinite(truth).all() or not np.isfinite(pred).all():
        raise ValueError("metric inputs contain NaN or infinity")
    spearman = float(spearmanr(truth, pred).statistic) if len(truth) >= 2 else float("nan")
    pearson = float(pearsonr(truth, pred).statistic) if len(truth) >= 2 else float("nan")
    return {
        "n": len(truth),
        "spearman": spearman,
        "pearson": pearson,
        "mae": float(mean_absolute_error(truth, pred)),
        "rmse": float(np.sqrt(mean_squared_error(truth, pred))),
    }
