from __future__ import annotations

import numpy as np

from .acquisition import batch_ucb
from .data import CandidatePool
from .protocol import Protocol
from .surrogate import ForestSurrogate


def rule_scores(pool: CandidatePool) -> np.ndarray:
    names = {name: index for index, name in enumerate(pool.feature_names)}
    if "pbs_length" in names and "rt_overhang_length" in names:
        pbs = pool.X[:, names["pbs_length"]]
        overhang = pool.X[:, names["rt_overhang_length"]]
        return -np.abs(pbs - 13.0) / 8.0 - np.abs(overhang - 10.0) / 16.0
    return -np.linalg.norm(pool.X - pool.X.mean(axis=0), axis=1)


def choose_batch(
    *,
    strategy: str,
    pool: CandidatePool,
    remaining: np.ndarray,
    context: np.ndarray,
    protocol: Protocol,
    rng: np.random.Generator,
    k: int,
) -> np.ndarray:
    if len(remaining) == 0:
        return remaining
    k = min(k, len(remaining))
    if strategy == "random":
        return rng.choice(remaining, size=k, replace=False)
    if strategy == "rule":
        scores = rule_scores(pool)[remaining]
        order = np.argsort(-scores, kind="stable")
        return remaining[order[:k]]
    if strategy in {"bo", "oneshot"}:
        surrogate = ForestSurrogate(protocol)
        if len(context) == 0:
            mean = rule_scores(pool)[remaining]
            std = np.ones(len(remaining))
        else:
            surrogate.fit(pool.X[context], pool.y[context], pool.ids[context])
            mean, std = surrogate.predict(pool.X[remaining], pool.ids[remaining])
        local = batch_ucb(
            pool.X[remaining],
            mean,
            std,
            pool.X[context],
            protocol,
            rng,
            k=k,
        )
        return remaining[local[:k]]
    raise ValueError(f"unknown strategy {strategy}")


def choose_oneshot(
    pool: CandidatePool,
    remaining: np.ndarray,
    context: np.ndarray,
    protocol: Protocol,
    rng: np.random.Generator,
) -> np.ndarray:
    return choose_batch(
        strategy="oneshot",
        pool=pool,
        remaining=remaining,
        context=context,
        protocol=protocol,
        rng=rng,
        k=protocol.total_budget,
    )
