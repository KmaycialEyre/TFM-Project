"""Prior-Regularized Attention and Shrinkage for Extreme Few-Shot (k <= 2).

When k is very small, in-context learning attention weights can collapse onto noisy individual shots.
This module enforces an empirical Bayes shrinkage / prior-anchored regularization:
y_reg = alpha(k) * y_in_context + (1 - alpha(k)) * prior_mean
where alpha(k) -> 0 as k -> 0, and alpha(k) -> 1 as k grows.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class RegularizationConfig:
    """Prior regularization parameters."""

    half_life_k: float = 3.0  # k at which in-context weight reaches 0.5
    min_anchor_weight: float = 0.05  # minimum prior anchor weight even at k=1
    prior_type: str = "source_mean"  # "source_mean" or "source_median"


def compute_in_context_weight(k: int, config: RegularizationConfig | None = None) -> float:
    """Computes the mixing weight alpha(k) in [0, 1] for in-context predictions vs prior mean.
    
    alpha(k) = 1 - exp(-k / half_life_k)
    """
    if config is None:
        config = RegularizationConfig()

    if k <= 0:
        return 0.0
    alpha = 1.0 - np.exp(-float(k) / config.half_life_k)
    return float(np.clip(alpha, 0.0, 1.0))


def regularize_few_shot_predictions(
    y_pred_in_context: np.ndarray,
    source_y: np.ndarray,
    k_shots: int,
    config: RegularizationConfig | None = None,
    target_y: np.ndarray | None = None,
) -> np.ndarray:
    """Applies empirical Bayes prior shrinkage to guard against small-k attention collapse."""
    if config is None:
        config = RegularizationConfig()

    pred = np.asarray(y_pred_in_context, dtype=float)

    # 0-shot setting: preserve query prediction variance and ranking rather than flattening to scalar mean
    if k_shots <= 0:
        return pred

    # If target shots exist (k >= 1) and target_y is provided, anchor to target_y mean
    # to avoid severe scale contamination across divergent domains.
    # Otherwise fallback to source_y.
    if target_y is not None and len(target_y) > 0 and np.any(np.isfinite(target_y)):
        anchor_data = target_y
    elif len(source_y) > 0:
        anchor_data = source_y
    else:
        return pred

    if config.prior_type == "source_median":
        prior_val = float(np.nanmedian(anchor_data))
    else:
        prior_val = float(np.nanmean(anchor_data))

    if not np.isfinite(prior_val):
        return pred

    alpha = compute_in_context_weight(k_shots, config)

    # For k <= 2, ensure prior dampening
    if k_shots <= 2:
        alpha = min(alpha, 1.0 - config.min_anchor_weight)

    regularized = alpha * pred + (1.0 - alpha) * prior_val
    return np.asarray(regularized, dtype=float)
