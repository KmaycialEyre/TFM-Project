"""Continuous Soft Domain Prompting and Adaptive Divergence Scaling for TFMs.

Replaces rigid discrete binary indicators (d in {0, 1}) with continuous manifold
coordinates and adaptive scaling factors (lambda = tanh(W_1 / tau)) to prevent
LayerNorm denominator distortion and attention collapse on weak concept shifts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np
import torch

from .ot_alignment import compute_sinkhorn_transport


@dataclass(frozen=True)
class SoftPromptFrame:
    """Feature matrices augmented with continuous soft domain prompt column."""

    X_source: np.ndarray
    X_shot: np.ndarray
    X_query: np.ndarray
    prompt_scale: float
    wasserstein_distance: float


@dataclass(frozen=True)
class SoftPromptConfig:
    """Configuration parameters for Continuous Soft Domain Prompting."""

    epsilon: float = 0.1
    tau_w: float = 1.0  # Temperature scale for divergence saturation
    divergence_metric: Literal["wasserstein", "mmd"] = "wasserstein"
    target_prompt_coord: float = 1.0


def _to_numpy(x: np.ndarray | torch.Tensor) -> np.ndarray:
    if isinstance(x, torch.Tensor):
        return x.detach().cpu().numpy().astype(np.float32)
    return np.asarray(x, dtype=np.float32)


def compute_mmd(X_s: np.ndarray, X_t: np.ndarray, gamma: float | None = None) -> float:
    """Computes empirical Maximum Mean Discrepancy (MMD) with an RBF kernel."""
    n_s = len(X_s)
    n_t = len(X_t)
    if n_s == 0 or n_t == 0:
        return 0.0

    combined = np.vstack([X_s, X_t])
    if gamma is None:
        # Median heuristic for RBF bandwidth
        diffs = combined[:, None, :] - combined[None, :, :]
        sq_dist = np.sum(diffs ** 2, axis=-1)
        med = float(np.median(sq_dist[sq_dist > 0])) if np.any(sq_dist > 0) else 1.0
        gamma = 1.0 / (2.0 * max(med, 1e-4))

    # Kernel matrices
    d_ss = np.sum((X_s[:, None, :] - X_s[None, :, :]) ** 2, axis=-1)
    K_ss = np.exp(-gamma * d_ss)

    d_tt = np.sum((X_t[:, None, :] - X_t[None, :, :]) ** 2, axis=-1)
    K_tt = np.exp(-gamma * d_tt)

    d_st = np.sum((X_s[:, None, :] - X_t[None, :, :]) ** 2, axis=-1)
    K_st = np.exp(-gamma * d_st)

    mmd_sq = np.mean(K_ss) - 2.0 * np.mean(K_st) + np.mean(K_tt)
    return float(np.sqrt(np.maximum(mmd_sq, 0.0)))


class ContinuousSoftPrompt:
    """Estimates manifold divergence and injects continuous soft domain prompt coordinates."""

    def __init__(
        self,
        epsilon: float = 0.1,
        tau_w: float = 1.0,
        divergence_metric: Literal["wasserstein", "mmd"] = "wasserstein",
        target_prompt_coord: float = 1.0,
    ):
        self.epsilon = epsilon
        self.tau_w = tau_w
        self.divergence_metric = divergence_metric
        self.target_prompt_coord = target_prompt_coord

    def compute_domain_divergence(
        self,
        X_source: np.ndarray | torch.Tensor,
        X_target: np.ndarray | torch.Tensor,
    ) -> float:
        """Computes empirical domain divergence (Wasserstein-1/2 or MMD) between source and target."""
        Xs = _to_numpy(X_source)
        Xt = _to_numpy(X_target)
        if len(Xs) == 0 or len(Xt) == 0:
            return 0.0

        if self.divergence_metric == "mmd":
            return compute_mmd(Xs, Xt)
        else:
            # Wasserstein via Sinkhorn optimal transport
            res = compute_sinkhorn_transport(Xs, Xt, epsilon=self.epsilon)
            return res.wasserstein_distance

    def compute_scaling_factor(self, divergence: float) -> float:
        """Computes adaptive scaling factor lambda = tanh(Divergence / tau) in [0, 1)."""
        return float(np.tanh(divergence / max(self.tau_w, 1e-6)))

    def transform(
        self,
        X_source: np.ndarray | torch.Tensor,
        X_target: np.ndarray | torch.Tensor,
        beta_scale: float | None = None,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Appends continuous soft prompt column to source and target features.

        When domain divergence is negligible, beta_scale -> 0, collapsing the prompt
        coordinate column to uniform 0 (recovering naive concatenation).
        """
        Xs = _to_numpy(X_source)
        Xt = _to_numpy(X_target)

        n_s = len(Xs)
        n_t = len(Xt)
        dim = Xs.shape[1] if n_s > 0 else (Xt.shape[1] if n_t > 0 else 0)

        if n_s == 0:
            s_t = np.full((n_t, 1), self.target_prompt_coord, dtype=np.float32)
            scale = beta_scale if beta_scale is not None else 1.0
            return np.empty((0, dim + 1), dtype=np.float32), np.hstack([Xt, scale * s_t])
        if n_t == 0:
            scale = beta_scale if beta_scale is not None else 0.0
            s_s = np.zeros((n_s, 1), dtype=np.float32)
            return np.hstack([Xs, scale * s_s]), np.empty((0, dim + 1), dtype=np.float32)

        # Compute Sinkhorn transport plan and costs
        ot_res = compute_sinkhorn_transport(Xs, Xt, epsilon=self.epsilon)
        median_cost = float(np.median(ot_res.source_transport_costs)) + 1e-8

        # Continuous soft coordinates: source points closer to target manifold get values closer to 1.0
        s_source = np.exp(-ot_res.source_transport_costs / median_cost)[:, None].astype(np.float32)
        s_target = np.full((n_t, 1), self.target_prompt_coord, dtype=np.float32)

        if beta_scale is None:
            divergence = (
                self.compute_domain_divergence(Xs, Xt)
                if self.divergence_metric == "mmd"
                else ot_res.wasserstein_distance
            )
            lambda_prompt = self.compute_scaling_factor(divergence)
        else:
            lambda_prompt = float(beta_scale)

        Xs_aug = np.hstack([Xs, lambda_prompt * s_source])
        Xt_aug = np.hstack([Xt, lambda_prompt * s_target])
        return Xs_aug, Xt_aug

    def fit_transform(
        self,
        X_source: np.ndarray | torch.Tensor,
        X_shot: np.ndarray | torch.Tensor,
        X_query: np.ndarray | torch.Tensor,
        beta_scale: float | None = None,
    ) -> SoftPromptFrame:
        """Constructs three-way split SoftPromptFrame for in-context sequence adaptation."""
        Xs = _to_numpy(X_source)
        X_sh = _to_numpy(X_shot)
        X_qu = _to_numpy(X_query)

        n_s = len(Xs)
        n_shot = len(X_sh)
        n_query = len(X_qu)
        dim = Xs.shape[1] if n_s > 0 else (X_sh.shape[1] if n_shot > 0 else X_qu.shape[1])

        if n_s == 0:
            scale = beta_scale if beta_scale is not None else 1.0
            return SoftPromptFrame(
                X_source=np.empty((0, dim + 1), dtype=np.float32),
                X_shot=np.hstack([X_sh, scale * np.full((n_shot, 1), self.target_prompt_coord, dtype=np.float32)]) if n_shot > 0 else np.empty((0, dim + 1), dtype=np.float32),
                X_query=np.hstack([X_qu, scale * np.full((n_query, 1), self.target_prompt_coord, dtype=np.float32)]),
                prompt_scale=scale,
                wasserstein_distance=0.0,
            )

        X_target = np.vstack([X_sh, X_qu]) if n_shot > 0 else X_qu

        ot_res = compute_sinkhorn_transport(Xs, X_target, epsilon=self.epsilon)
        median_cost = float(np.median(ot_res.source_transport_costs)) + 1e-8

        # Continuous coordinates
        s_source = np.exp(-ot_res.source_transport_costs / median_cost)[:, None].astype(np.float32)
        s_shot = np.full((n_shot, 1), self.target_prompt_coord, dtype=np.float32)
        s_query = np.full((n_query, 1), self.target_prompt_coord, dtype=np.float32)

        if beta_scale is None:
            divergence = (
                self.compute_domain_divergence(Xs, X_target)
                if self.divergence_metric == "mmd"
                else ot_res.wasserstein_distance
            )
            lambda_prompt = self.compute_scaling_factor(divergence)
        else:
            lambda_prompt = float(beta_scale)
            divergence = ot_res.wasserstein_distance

        Xs_aug = np.hstack([Xs, lambda_prompt * s_source])
        X_shot_aug = np.hstack([X_sh, lambda_prompt * s_shot]) if n_shot > 0 else np.empty((0, dim + 1), dtype=np.float32)
        X_query_aug = np.hstack([X_qu, lambda_prompt * s_query])

        return SoftPromptFrame(
            X_source=Xs_aug,
            X_shot=X_shot_aug,
            X_query=X_query_aug,
            prompt_scale=lambda_prompt,
            wasserstein_distance=divergence,
        )


def inject_soft_domain_prompt(
    X_source: np.ndarray | torch.Tensor,
    X_shot: np.ndarray | torch.Tensor,
    X_query: np.ndarray | torch.Tensor,
    config: SoftPromptConfig | None = None,
) -> SoftPromptFrame:
    """Injects continuous manifold distance soft prompts, avoiding discrete step artifacts."""
    if config is None:
        config = SoftPromptConfig()

    prompter = ContinuousSoftPrompt(
        epsilon=config.epsilon,
        tau_w=config.tau_w,
        divergence_metric=config.divergence_metric,
        target_prompt_coord=config.target_prompt_coord,
    )
    return prompter.fit_transform(X_source, X_shot, X_query)
