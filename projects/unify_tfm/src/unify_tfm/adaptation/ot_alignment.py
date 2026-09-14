"""Optimal Transport (OT) Sinkhorn Manifold Alignment for TFM in-context learning.

Provides self-contained Sinkhorn transport computation (pure NumPy, zero POT dependency)
and Wasserstein manifold-aligned context selection.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class SinkhornTransportResult:
    """Optimal transport plan and manifold alignment diagnostics."""

    transport_plan: np.ndarray  # Shape: (N_source, N_target)
    cost_matrix: np.ndarray  # Shape: (N_source, N_target)
    wasserstein_distance: float  # Scalar W_epsilon
    source_transport_costs: np.ndarray  # Shape: (N_source,)
    converged: bool
    iterations: int


def compute_sinkhorn_transport(
    X_source: np.ndarray,
    X_target: np.ndarray,
    epsilon: float = 0.2,
    max_iter: int = 100,
    tol: float = 1e-6,
) -> SinkhornTransportResult:
    """Computes entropic regularized optimal transport via Sinkhorn-Knopp algorithm."""
    n_s, dim = X_source.shape
    n_t = X_target.shape[0]

    if n_s == 0 or n_t == 0:
        raise ValueError("Source and target sets cannot be empty.")

    # Standardize ground features across combined support
    combined = np.vstack([X_source, X_target])
    mean = np.mean(combined, axis=0, keepdims=True)
    std = np.std(combined, axis=0, keepdims=True) + 1e-8
    Xs_norm = (X_source - mean) / std
    Xt_norm = (X_target - mean) / std

    # Ground cost matrix C_ij = (1/D) * ||x_i^s - x_j^t||^2
    C = np.sum((Xs_norm[:, None, :] - Xt_norm[None, :, :]) ** 2, axis=-1) / float(dim)

    # Normalize C by median cost to ensure numerical stability under exponentiation
    med_c = float(np.median(C)) + 1e-6
    C_scaled = C / med_c

    # Marginals
    a = np.full(n_s, 1.0 / n_s, dtype=np.float64)
    b = np.full(n_t, 1.0 / n_t, dtype=np.float64)

    # Gibbs kernel K
    K = np.exp(-C_scaled / epsilon)
    v = np.ones(n_t, dtype=np.float64)
    u = np.ones(n_s, dtype=np.float64)

    converged = False
    it = 0
    for it in range(max_iter):
        u_prev = u
        denom_u = K @ v + 1e-12
        u = a / denom_u
        denom_v = K.T @ u + 1e-12
        v = b / denom_v

        if np.max(np.abs(u - u_prev)) < tol:
            converged = True
            break

    # P_ij = u_i * K_ij * v_j
    P = (u[:, None] * K) * v[None, :]

    # Normalize P to sum to 1
    sum_p = np.sum(P)
    if sum_p > 0:
        P /= sum_p

    wasserstein_dist = float(np.sqrt(np.maximum(np.sum(P * C), 0.0)))
    source_costs = np.sum(P * C, axis=1) / (a + 1e-12)

    return SinkhornTransportResult(
        transport_plan=P,
        cost_matrix=C,
        wasserstein_distance=wasserstein_dist,
        source_transport_costs=source_costs,
        converged=converged,
        iterations=it + 1,
    )


@dataclass(frozen=True)
class OTContextSelection:
    """Selected indices and OT alignment diagnostics."""

    indices: np.ndarray
    transport_costs: np.ndarray
    wasserstein_distance: float


class OptimalTransportContextSelector:
    """Selects source context samples minimizing Wasserstein distance to target distribution."""

    def __init__(self, budget: int = 64, epsilon: float = 0.2):
        self.budget = budget
        self.epsilon = epsilon

    def select(
        self,
        X_source: np.ndarray,
        X_target: np.ndarray,
    ) -> OTContextSelection:
        n_s = len(X_source)
        if n_s <= self.budget:
            all_idx = np.arange(n_s, dtype=np.int64)
            return OTContextSelection(
                indices=all_idx,
                transport_costs=np.zeros(n_s),
                wasserstein_distance=0.0,
            )

        ot_res = compute_sinkhorn_transport(X_source, X_target, epsilon=self.epsilon)
        ranked_indices = np.argsort(ot_res.source_transport_costs)
        selected_idx = ranked_indices[: self.budget]

        return OTContextSelection(
            indices=selected_idx,
            transport_costs=ot_res.source_transport_costs[selected_idx],
            wasserstein_distance=ot_res.wasserstein_distance,
        )
