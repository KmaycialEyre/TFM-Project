"""WhyShift distribution shift decomposition: Covariate vs. Concept Shift."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler


@dataclass(frozen=True)
class ShiftDecomposition:
    """Decomposition of performance gap between source and target domains."""

    risk_source: float
    risk_target: float
    risk_covariate_weighted: float
    delta_covariate: float
    delta_concept: float
    total_shift: float
    covariate_fraction: float
    concept_fraction: float


def estimate_density_ratios(
    X_source: np.ndarray,
    X_target: np.ndarray,
    clip_min: float = 0.01,
    clip_max: float = 100.0,
    random_state: int = 42,
) -> np.ndarray:
    """Estimates w(x) = P_target(x) / P_source(x) via probabilistic classification."""
    n_s = len(X_source)
    n_t = len(X_target)
    if n_s == 0 or n_t == 0:
        raise ValueError("Source and target samples must be non-empty")

    X = np.vstack([X_source, X_target])
    y = np.concatenate([np.zeros(n_s, dtype=int), np.ones(n_t, dtype=int)])

    scaler = StandardScaler().fit(X)
    X_scaled = scaler.transform(X)

    clf = LogisticRegression(random_state=random_state, max_iter=1000)
    clf.fit(X_scaled, y)

    # Predict P(target | x) on source samples
    prob_target_on_source = clf.predict_proba(X_scaled[:n_s])[:, 1]
    prob_target_on_source = np.clip(prob_target_on_source, 1e-4, 1.0 - 1e-4)

    # Odds ratio: P(x|target) / P(x|source) = (P(target|x)/P(source|x)) * (n_s / n_t)
    density_ratios = (prob_target_on_source / (1.0 - prob_target_on_source)) * (n_s / n_t)
    return np.clip(density_ratios, clip_min, clip_max)


def decompose_distribution_shift(
    X_source: np.ndarray,
    y_source: np.ndarray,
    X_target: np.ndarray,
    y_target: np.ndarray,
    predict_fn: Callable[[np.ndarray], np.ndarray],
    loss_fn: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = None,
    random_state: int = 42,
) -> ShiftDecomposition:
    """Decomposes total target risk gap into Covariate Shift and Concept Shift."""
    if loss_fn is None:
        loss_fn = lambda y_true, y_pred: np.abs(y_true - y_pred)

    y_pred_s = predict_fn(X_source)
    y_pred_t = predict_fn(X_target)

    losses_s = loss_fn(y_source, y_pred_s)
    losses_t = loss_fn(y_target, y_pred_t)

    risk_s = float(np.mean(losses_s))
    risk_t = float(np.mean(losses_t))

    weights_s = estimate_density_ratios(X_source, X_target, random_state=random_state)
    weights_s_normalized = weights_s / np.mean(weights_s)

    risk_cov = float(np.mean(weights_s_normalized * losses_s))

    delta_cov = risk_cov - risk_s
    delta_con = risk_t - risk_cov
    total_shift = risk_t - risk_s

    denom = np.abs(delta_cov) + np.abs(delta_con)
    cov_frac = float(np.abs(delta_cov) / denom) if denom > 1e-8 else 0.5
    con_frac = float(np.abs(delta_con) / denom) if denom > 1e-8 else 0.5

    return ShiftDecomposition(
        risk_source=risk_s,
        risk_target=risk_t,
        risk_covariate_weighted=risk_cov,
        delta_covariate=delta_cov,
        delta_concept=delta_con,
        total_shift=total_shift,
        covariate_fraction=cov_frac,
        concept_fraction=con_frac,
    )
