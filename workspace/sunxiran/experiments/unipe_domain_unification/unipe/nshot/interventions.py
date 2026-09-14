from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .backends import Predictor


EPS = 0.05
P1_LABEL_INTERVENTIONS = (
    "original",
    "permute_shot_y",
    "source_pseudo",
    "shift_plus",
    "shift_minus",
    "one_shot_plus",
    "one_shot_minus",
)


@dataclass(frozen=True)
class ShotYIntervention:
    name: str
    y: np.ndarray
    notes: str


def apply_shot_y(
    name: str,
    shot_y: np.ndarray,
    *,
    shot_x: np.ndarray,
    source_x: np.ndarray,
    source_y: np.ndarray,
    seed: int,
    predictor: Predictor | None = None,
    eps: float = EPS,
) -> ShotYIntervention:
    y = np.asarray(shot_y, dtype=float).copy()
    if name == "original":
        return ShotYIntervention(name, y, "true target-domain shot labels")
    if name == "permute_shot_y":
        rng = np.random.default_rng(int(seed) + 31)
        return ShotYIntervention(name, rng.permutation(y), "within-shot permutation; margin preserved")
    if name == "source_pseudo":
        if predictor is None:
            raise ValueError("source_pseudo requires a fitted-capable predictor")
        if len(source_x) < 2:
            raise ValueError("source_pseudo needs a source-only model")
        pred = predictor.fit_predict(source_x, source_y, shot_x, cache_parts=("source_only", int(seed)))
        return ShotYIntervention(name, np.asarray(pred, dtype=float), "source-only predictions on shot_X; no query labels")
    if name == "shift_plus":
        return ShotYIntervention(name, y + eps, f"all shot_y + {eps}")
    if name == "shift_minus":
        return ShotYIntervention(name, y - eps, f"all shot_y - {eps}")
    if name == "one_shot_plus":
        out = y.copy()
        if len(out):
            out[0] = out[0] + eps
        return ShotYIntervention(name, out, f"shot[0] + {eps}")
    if name == "one_shot_minus":
        out = y.copy()
        if len(out):
            out[0] = out[0] - eps
        return ShotYIntervention(name, out, f"shot[0] - {eps}")
    raise ValueError(name)


def jacobian_columns(
    predictor: Predictor,
    context_x: np.ndarray,
    context_y: np.ndarray,
    query_x: np.ndarray,
    *,
    n_source: int,
    seed: int,
    eps: float = EPS,
) -> np.ndarray:
    """J[j,i] for shot i affecting query j. Shots are the tail of context_y."""

    y = np.asarray(context_y, dtype=float)
    k = int(len(y) - n_source)
    if k <= 0:
        return np.zeros((len(query_x), 0))
    jac = np.zeros((len(query_x), k), dtype=float)
    for i in range(k):
        plus = y.copy()
        minus = y.copy()
        plus[n_source + i] += eps
        minus[n_source + i] -= eps
        p_plus = predictor.fit_predict(context_x, plus, query_x, cache_parts=("jac+", i, seed))
        p_minus = predictor.fit_predict(context_x, minus, query_x, cache_parts=("jac-", i, seed))
        jac[:, i] = (p_plus - p_minus) / (2.0 * eps)
    return jac
