"""Optimal Transport (OT) Sinkhorn Manifold Alignment for TFM in-context learning.

Provides self-contained Sinkhorn transport computation (pure PyTorch & NumPy, zero POT dependency),
log-domain stabilization for small regularization, and Wasserstein manifold-aligned context selection.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np
import torch


@dataclass(frozen=True)
class SinkhornTransportResult:
    """Optimal transport plan and manifold alignment diagnostics."""

    transport_plan: np.ndarray  # Shape: (N_source, N_target)
    cost_matrix: np.ndarray  # Shape: (N_source, N_target)
    wasserstein_distance: float  # Scalar W_epsilon
    source_transport_costs: np.ndarray  # Shape: (N_source,)
    converged: bool
    iterations: int


def _to_numpy(x: np.ndarray | torch.Tensor) -> np.ndarray:
    """Converts input to float64 numpy array."""
    if isinstance(x, torch.Tensor):
        return x.detach().cpu().numpy().astype(np.float64)
    return np.asarray(x, dtype=np.float64)


def compute_cost_matrix(
    X_source: np.ndarray,
    X_target: np.ndarray,
    metric: Literal["sqeuclidean", "euclidean", "cosine"] = "sqeuclidean",
) -> np.ndarray:
    """Computes pairwise cost matrix between source and target features."""
    dim = X_source.shape[1]

    # Standardize ground features across combined support to avoid scale dominance
    combined = np.vstack([X_source, X_target])
    mean = np.mean(combined, axis=0, keepdims=True)
    std = np.std(combined, axis=0, keepdims=True)
    std = np.where(std < 1e-8, 1.0, std)
    Xs_norm = (X_source - mean) / std
    Xt_norm = (X_target - mean) / std

    if metric == "sqeuclidean":
        # C_ij = (1/D) * ||x_i^s - x_j^t||^2
        diff = Xs_norm[:, None, :] - Xt_norm[None, :, :]
        return np.sum(diff ** 2, axis=-1) / float(dim)
    elif metric == "euclidean":
        diff = Xs_norm[:, None, :] - Xt_norm[None, :, :]
        return np.sqrt(np.sum(diff ** 2, axis=-1) / float(dim) + 1e-12)
    elif metric == "cosine":
        norm_s = np.linalg.norm(Xs_norm, axis=1, keepdims=True) + 1e-8
        norm_t = np.linalg.norm(Xt_norm, axis=1, keepdims=True) + 1e-8
        sim = (Xs_norm / norm_s) @ (Xt_norm / norm_t).T
        return np.clip(1.0 - sim, 0.0, 2.0)
    else:
        raise ValueError(f"Unknown metric: {metric}. Expected 'sqeuclidean', 'euclidean', or 'cosine'.")


def compute_sinkhorn_log_stabilized(
    X_source: np.ndarray | torch.Tensor,
    X_target: np.ndarray | torch.Tensor,
    epsilon: float = 0.05,
    max_iter: int = 150,
    tol: float = 1e-6,
    metric: Literal["sqeuclidean", "euclidean", "cosine"] = "sqeuclidean",
) -> SinkhornTransportResult:
    """Computes entropy-regularized optimal transport in log domain.

    Guarantees numerical stability for arbitrarily small epsilon by operating
    strictly on dual potentials using the logsumexp trick without direct exponentiation.
    """
    Xs = _to_numpy(X_source)
    Xt = _to_numpy(X_target)

    n_s, dim = Xs.shape
    n_t = Xt.shape[0]
    if n_s == 0 or n_t == 0:
        raise ValueError("Source and target sets cannot be empty.")

    C = compute_cost_matrix(Xs, Xt, metric=metric)
    med_c = float(np.median(C)) + 1e-6
    C_scaled = C / med_c

    log_a = np.full(n_s, -np.log(n_s), dtype=np.float64)
    log_b = np.full(n_t, -np.log(n_t), dtype=np.float64)

    # Dual potentials f (source) and g (target)
    f = np.zeros(n_s, dtype=np.float64)
    g = np.zeros(n_t, dtype=np.float64)

    converged = False
    it = 0
    for it in range(max_iter):
        f_prev = f.copy()

        # Update f: f_i = eps * log_a_i - eps * logsumexp_j((g_j - C_ij) / eps)
        M_f = (g[None, :] - C_scaled) / epsilon
        max_M_f = np.max(M_f, axis=1, keepdims=True)
        logsum_f = np.squeeze(max_M_f, axis=1) + np.log(np.sum(np.exp(M_f - max_M_f), axis=1) + 1e-16)
        f = epsilon * log_a - epsilon * logsum_f

        # Update g: g_j = eps * log_b_j - eps * logsumexp_i((f_i - C_ij) / eps)
        M_g = (f[:, None] - C_scaled) / epsilon
        max_M_g = np.max(M_g, axis=0, keepdims=True)
        logsum_g = np.squeeze(max_M_g, axis=0) + np.log(np.sum(np.exp(M_g - max_M_g), axis=0) + 1e-16)
        g = epsilon * log_b - epsilon * logsum_g

        if np.max(np.abs(f - f_prev)) < tol * epsilon:
            converged = True
            break

    # Compute transport plan P_ij = exp((f_i + g_j - C_scaled_ij) / eps)
    log_P = (f[:, None] + g[None, :] - C_scaled) / epsilon
    # Normalize to avoid any tiny precision drift
    max_log_P = np.max(log_P)
    P = np.exp(log_P - max_log_P)
    sum_P = np.sum(P)
    if sum_P > 0:
        P /= sum_P

    wasserstein_dist = float(np.sqrt(np.maximum(np.sum(P * C), 0.0)))
    source_costs = np.sum(P * C, axis=1) * float(n_s)

    return SinkhornTransportResult(
        transport_plan=P,
        cost_matrix=C,
        wasserstein_distance=wasserstein_dist,
        source_transport_costs=source_costs,
        converged=converged,
        iterations=it + 1,
    )


def compute_sinkhorn_transport(
    X_source: np.ndarray | torch.Tensor,
    X_target: np.ndarray | torch.Tensor,
    epsilon: float = 0.2,
    max_iter: int = 100,
    tol: float = 1e-6,
    metric: Literal["sqeuclidean", "euclidean", "cosine"] = "sqeuclidean",
    log_domain: bool = False,
) -> SinkhornTransportResult:
    """Computes entropic regularized optimal transport via Sinkhorn-Knopp algorithm."""
    Xs = _to_numpy(X_source)
    Xt = _to_numpy(X_target)

    n_s, dim = Xs.shape
    n_t = Xt.shape[0]
    if n_s == 0 or n_t == 0:
        raise ValueError("Source and target sets cannot be empty.")

    if log_domain or epsilon < 0.05:
        return compute_sinkhorn_log_stabilized(
            Xs, Xt, epsilon=epsilon, max_iter=max_iter, tol=tol, metric=metric
        )

    C = compute_cost_matrix(Xs, Xt, metric=metric)

    # Normalize C by median cost to ensure numerical stability under exponentiation
    med_c = float(np.median(C)) + 1e-6
    C_scaled = C / med_c

    # Marginals
    a = np.full(n_s, 1.0 / n_s, dtype=np.float64)
    b = np.full(n_t, 1.0 / n_t, dtype=np.float64)

    # Gibbs kernel K with clipping to prevent underflow/overflow
    exponent = np.clip(-C_scaled / epsilon, -100.0, 50.0)
    K = np.exp(exponent)
    v = np.ones(n_t, dtype=np.float64)
    u = np.ones(n_s, dtype=np.float64)

    converged = False
    it = 0
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        for it in range(max_iter):
            u_prev = u.copy()
            denom_u = K @ v
            denom_u = np.where((denom_u < 1e-15) | ~np.isfinite(denom_u), 1e-15, denom_u)
            u = a / denom_u

            denom_v = K.T @ u
            denom_v = np.where((denom_v < 1e-15) | ~np.isfinite(denom_v), 1e-15, denom_v)
            v = b / denom_v

            # Check for numerical instability
            if not np.all(np.isfinite(u)) or not np.all(np.isfinite(v)):
                # Gracefully fallback to log-domain stabilized implementation
                return compute_sinkhorn_log_stabilized(
                    Xs, Xt, epsilon=epsilon, max_iter=max_iter, tol=tol, metric=metric
                )

            if np.max(np.abs(u - u_prev)) < tol:
                converged = True
                break

    # P_ij = u_i * K_ij * v_j
    P = (u[:, None] * K) * v[None, :]

    # Normalize P so sum(P) == 1.0
    sum_p = np.sum(P)
    if sum_p > 0:
        P /= sum_p

    wasserstein_dist = float(np.sqrt(np.maximum(np.sum(P * C), 0.0)))
    source_costs = np.sum(P * C, axis=1) * float(n_s)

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
    sample_weights: np.ndarray | None = None


class OptimalTransportContextSelector:
    """Selects source context samples minimizing Wasserstein distance to target distribution."""

    def __init__(
        self,
        budget: int = 64,
        epsilon: float = 0.2,
        metric: Literal["sqeuclidean", "euclidean", "cosine"] = "sqeuclidean",
        log_domain: bool = False,
    ):
        self.budget = budget
        self.epsilon = epsilon
        self.metric = metric
        self.log_domain = log_domain

    def select(
        self,
        X_source: np.ndarray | torch.Tensor,
        X_target: np.ndarray | torch.Tensor,
    ) -> OTContextSelection:
        """Selects top-budget source indices based on Sinkhorn optimal transport costs."""
        Xs = _to_numpy(X_source)
        Xt = _to_numpy(X_target)
        n_s = len(Xs)

        if n_s <= self.budget:
            all_idx = np.arange(n_s, dtype=np.int64)
            weights = np.full(n_s, 1.0 / max(n_s, 1), dtype=np.float64)
            return OTContextSelection(
                indices=all_idx,
                transport_costs=np.zeros(n_s),
                wasserstein_distance=0.0,
                sample_weights=weights,
            )

        ot_res = compute_sinkhorn_transport(
            Xs,
            Xt,
            epsilon=self.epsilon,
            metric=self.metric,
            log_domain=self.log_domain,
        )
        ranked_indices = np.argsort(ot_res.source_transport_costs)
        selected_idx = ranked_indices[: self.budget]

        # Marginal transport weights for selected samples
        marginal_weights = np.sum(ot_res.transport_plan[selected_idx, :], axis=1)
        if np.sum(marginal_weights) > 0:
            marginal_weights /= np.sum(marginal_weights)
        else:
            marginal_weights = np.full(len(selected_idx), 1.0 / len(selected_idx))

        return OTContextSelection(
            indices=selected_idx,
            transport_costs=ot_res.source_transport_costs[selected_idx],
            wasserstein_distance=ot_res.wasserstein_distance,
            sample_weights=marginal_weights,
        )

    def fit_transform(
        self,
        X_source: np.ndarray | torch.Tensor,
        y_source: np.ndarray | torch.Tensor,
        X_target: np.ndarray | torch.Tensor,
        k_select: int | None = None,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Aligns and filters source data to target distribution.

        Returns:
            Tuple of (X_selected, y_selected, sample_weights)
        """
        if k_select is not None:
            self.budget = k_select

        Xs = _to_numpy(X_source)
        ys = _to_numpy(y_source)
        Xt = _to_numpy(X_target)

        selection = self.select(Xs, Xt)
        X_selected = Xs[selection.indices]
        y_selected = ys[selection.indices]
        weights = selection.sample_weights if selection.sample_weights is not None else np.ones(len(selection.indices))

        return X_selected, y_selected, weights
