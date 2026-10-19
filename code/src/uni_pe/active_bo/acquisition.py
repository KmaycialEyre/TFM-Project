"""Mechanism-Conditioned Acquisition Functions for Active Prime Editing Optimization."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class AcquisitionConfig:
    """Hyperparameters for mechanism-conditioned acquisition."""

    beta: float = 2.0  # Exploration bonus multiplier (UCB)
    lambda_div: float = 0.5  # Weight for sequence diversity bonus
    xi: float = 3.0  # Penalty coefficient for re-sampling failing cheap champion
    rho_threshold: float = 0.5  # Rank correlation threshold to deactivate trap term


def mechanism_conditioned_acquisition(
    mu: np.ndarray,
    sigma: np.ndarray,
    diversity_bonus: np.ndarray,
    cheap_prior_probs: np.ndarray,
    surrogate_gap: np.ndarray,
    is_cheap_champion: np.ndarray,
    cheap_champion_observed_count: int,
    p_trap: float,
    current_rho: float = 0.0,
    config: AcquisitionConfig | None = None,
) -> np.ndarray:
    """Computes alpha_t(d) balancing exploration, diversity, and trap evasion.
    
    alpha_t(d) = mu_t(d) + beta * sigma_t(d) + lambda_div * Delta_div(d)
                 + w_trap * sigma_t(d) * (1 - pi_A(d)) * max(0, eta_B(d) - eta_B(d*))
                 - xi * w_trap * pi_A(d) * 1_{d=d*, n_t(d*) >= 1}
    """
    if config is None:
        config = AcquisitionConfig()

    n = len(mu)
    assert len(sigma) == n
    assert len(diversity_bonus) == n
    assert len(cheap_prior_probs) == n

    # Base UCB
    acq = mu + config.beta * sigma

    # Sequence structural diversity
    acq += config.lambda_div * diversity_bonus

    # Dynamic trap weight
    # Dampen trap weight as empirical target correlation rho improves
    w_trap = float(p_trap * max(0.0, 1.0 - max(0.0, current_rho)))

    if w_trap > 0.0:
        # Promotion term: high uncertainty, low cheap prior bias, high surrogate gap
        phi_activation = np.maximum(0.0, surrogate_gap)
        promotion = w_trap * sigma * (1.0 - cheap_prior_probs) * phi_activation
        acq += promotion

        # Trap penalty term on the cheap champion if already tested at least once
        if cheap_champion_observed_count >= 1:
            penalty = config.xi * w_trap * cheap_prior_probs * is_cheap_champion.astype(float)
            acq -= penalty

    return acq
