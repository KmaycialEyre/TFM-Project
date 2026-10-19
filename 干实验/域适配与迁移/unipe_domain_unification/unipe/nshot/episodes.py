from __future__ import annotations

from dataclasses import dataclass

import numpy as np


MECHANISMS = ("none", "scale", "local_reversal", "support_gap")


@dataclass(frozen=True)
class DomainEpisode:
    episode_id: str
    seed: int
    split_role: str
    mechanism: str
    source_x: np.ndarray
    source_y: np.ndarray
    shot_x: np.ndarray
    shot_y: np.ndarray
    query_x: np.ndarray
    y_query_a: np.ndarray
    y_query_b: np.ndarray
    y_shot_a: np.ndarray
    shot_groups: np.ndarray
    query_groups: np.ndarray
    notes: str


def _latent(x: np.ndarray, weights: np.ndarray) -> np.ndarray:
    raw = np.einsum("ij,j->i", x, weights)
    return 1.0 / (1.0 + np.exp(-np.clip(raw, -12.0, 12.0)))


def f_a(x: np.ndarray, weights: np.ndarray) -> np.ndarray:
    return _latent(x, weights)


def f_b(x: np.ndarray, weights: np.ndarray, mechanism: str, *, a: float = 0.40, b: float = 0.15) -> np.ndarray:
    base = f_a(x, weights)
    if mechanism == "none":
        return base
    if mechanism == "scale":
        return a * base + b
    if mechanism == "local_reversal":
        flip = x[:, 0] > 0.0
        return np.where(flip, 1.0 - base, base)
    if mechanism == "support_gap":
        return a * base + b
    raise ValueError(mechanism)


def generate_episode(
    *,
    mechanism: str,
    seed: int,
    split_role: str,
    n_source: int = 32,
    n_shot: int = 4,
    n_query: int = 8,
    n_features: int = 4,
    n_groups: int = 16,
    noise: float = 0.03,
    a: float = 0.40,
    b: float = 0.15,
) -> DomainEpisode:
    if mechanism not in MECHANISMS:
        raise ValueError(mechanism)
    rng = np.random.default_rng(int(seed))
    weights = rng.normal(0.0, 1.0, size=n_features)
    weights = weights / max(float(np.linalg.norm(weights)), 1e-12)
    loc = 2.2 if mechanism == "support_gap" else 0.0
    source_x = rng.normal(0.0, 1.0, size=(n_source, n_features))
    shot_x = rng.normal(loc, 1.0, size=(n_shot, n_features))
    query_x = rng.normal(loc, 1.0, size=(n_query, n_features))
    source_y = f_a(source_x, weights) + noise * rng.normal(size=n_source)
    y_shot_a = f_a(shot_x, weights)
    shot_y = f_b(shot_x, weights, mechanism, a=a, b=b) + noise * rng.normal(size=n_shot)
    y_query_a = f_a(query_x, weights)
    y_query_b = f_b(query_x, weights, mechanism, a=a, b=b)
    groups_shot = np.arange(n_shot) % n_groups
    groups_query = (np.arange(n_query) + 17) % n_groups
    return DomainEpisode(
        episode_id=f"{mechanism}|{split_role}|s{seed}|k{n_shot}",
        seed=int(seed),
        split_role=split_role,
        mechanism=mechanism,
        source_x=source_x,
        source_y=np.clip(source_y, 0.0, 1.0),
        shot_x=shot_x,
        shot_y=np.clip(shot_y, 0.0, 1.0),
        query_x=query_x,
        y_query_a=y_query_a,
        y_query_b=y_query_b,
        y_shot_a=y_shot_a,
        shot_groups=groups_shot,
        query_groups=groups_query,
        notes="p_A(x)=p_B(x) except support_gap location shift; evaluator holds noiseless f_A/f_B",
    )
