"""Continuous Soft Domain Prompting and Adaptive Wasserstein Scaling."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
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
    epsilon: float = 0.1
    tau_w: float = 1.0  # Scale temperature for global Wasserstein distance
    target_prompt_coord: float = 1.0


def inject_soft_domain_prompt(
    X_source: np.ndarray,
    X_shot: np.ndarray,
    X_query: np.ndarray,
    config: SoftPromptConfig | None = None,
) -> SoftPromptFrame:
    """Injects continuous manifold distance soft prompts, avoiding discrete step artifacts."""
    if config is None:
        config = SoftPromptConfig()

    X_target = np.vstack([X_shot, X_query]) if len(X_shot) > 0 else X_query
    n_s = len(X_source)
    n_shot = len(X_shot)
    n_query = len(X_query)

    if n_s == 0:
        return SoftPromptFrame(
            X_source=np.empty((0, X_shot.shape[1] + 1)),
            X_shot=np.hstack([X_shot, np.ones((n_shot, 1))]),
            X_query=np.hstack([X_query, np.ones((n_query, 1))]),
            prompt_scale=1.0,
            wasserstein_distance=0.0,
        )

    # Compute Sinkhorn transport plan and costs
    ot_res = compute_sinkhorn_transport(X_source, X_target, epsilon=config.epsilon)
    median_cost = float(np.median(ot_res.source_transport_costs)) + 1e-8

    # Continuous soft domain coordinates in (0, 1]
    s_source = np.exp(-ot_res.source_transport_costs / median_cost)[:, None]
    s_shot = np.full((n_shot, 1), config.target_prompt_coord, dtype=np.float32)
    s_query = np.full((n_query, 1), config.target_prompt_coord, dtype=np.float32)

    # Adaptive global scaling factor: vanishes when Wasserstein distance is near zero
    lambda_prompt = float(np.tanh(ot_res.wasserstein_distance / config.tau_w))

    X_src_aug = np.hstack([X_source, lambda_prompt * s_source])
    X_shot_aug = np.hstack([X_shot, lambda_prompt * s_shot]) if n_shot > 0 else np.empty((0, X_source.shape[1] + 1))
    X_query_aug = np.hstack([X_query, lambda_prompt * s_query])

    return SoftPromptFrame(
        X_source=X_src_aug,
        X_shot=X_shot_aug,
        X_query=X_query_aug,
        prompt_scale=lambda_prompt,
        wasserstein_distance=ot_res.wasserstein_distance,
    )
