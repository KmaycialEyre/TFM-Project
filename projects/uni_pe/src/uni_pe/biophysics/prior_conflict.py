"""Prior Conflict Score (PCS) and P(Trap) calibration for locus-level cheap prior traps."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.special import expit


@dataclass(frozen=True)
class PriorConflictReport:
    """Diagnostic report for locus-level cheap prior trap risk."""

    locus_id: str
    cheap_champion_id: str
    target_surrogate_champion_id: str
    pcs_score: float
    p_trap: float
    is_high_trap_risk: bool
    kendall_tau: float
    components: dict[str, float]


def compute_prior_conflict_score(
    eta_B_surrogate: np.ndarray,
    lambda_estimates: np.ndarray,
    cheap_champion_idx: int,
    alpha_1: float = 1.0,
    alpha_2: float = 1.5,
    alpha_3: float = 0.5,
    is_phi_risk: bool = False,
) -> tuple[float, dict[str, float]]:
    """Calculates the Prior Conflict Score (PCS) for a locus pool.
    
    PCS(locus) = eta_B(d^dagger) - eta_B(d^star) + alpha_1 * Var(lambda) + alpha_2 * max(0, lambda(d^star) - median(lambda)) + alpha_3 * 1_{phi_risk}
    where:
    - d^star is the cheap champion (highest in source cell A).
    - d^dagger is the target surrogate champion.
    """
    n = len(eta_B_surrogate)
    if n == 0 or len(lambda_estimates) != n:
        raise ValueError("Invalid arrays or size mismatch")

    target_champion_idx = int(np.argmax(eta_B_surrogate))

    # Champion gap
    gap = float(eta_B_surrogate[target_champion_idx] - eta_B_surrogate[cheap_champion_idx])

    # MMR variance across pool
    var_lambda = float(np.var(lambda_estimates))

    # Burden penalty on cheap champion
    med_lambda = float(np.median(lambda_estimates))
    excess_burden = float(max(0.0, lambda_estimates[cheap_champion_idx] - med_lambda))

    # Risk indicator
    phi_penalty = alpha_3 if is_phi_risk else 0.0

    pcs = gap + alpha_1 * var_lambda + alpha_2 * excess_burden + phi_penalty

    components = {
        "surrogate_champion_gap": gap,
        "mmr_burden_variance": var_lambda,
        "excess_burden_cheap_champ": excess_burden,
        "phi_risk_penalty": phi_penalty,
    }
    return float(pcs), components


def predict_trap_probability(
    pcs_score: float,
    kendall_tau: float = 0.0,
    gamma_0: float = -1.2,
    gamma_1: float = 0.8,
    gamma_2: float = -1.5,
    threshold: float = 0.5,
) -> float:
    """Predicts P(Trap | locus) using calibrated logistic link.
    
    P(Trap | locus) = sigmoid(gamma_0 + gamma_1 * PCS + gamma_2 * Kendall(y_A, eta_B))
    """
    logit = gamma_0 + gamma_1 * pcs_score + gamma_2 * kendall_tau
    prob = float(expit(logit))
    return prob
