from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .data import CandidatePool
from .metrics import summarize_rounds
from .protocol import Protocol
from .strategies import choose_batch, choose_oneshot


@dataclass(frozen=True)
class ReplayResult:
    selections: pd.DataFrame
    curves: pd.DataFrame
    context_log: pd.DataFrame


def replay_strategy(
    pool: CandidatePool,
    protocol: Protocol,
    strategy: str,
    *,
    seed: int,
) -> ReplayResult:
    rng = np.random.default_rng(seed)
    remaining = np.arange(len(pool))
    context = np.array([], dtype=int)
    if protocol.seed_shots:
        n_seed = min(protocol.seed_shots, len(remaining))
        seeded = rng.choice(remaining, size=n_seed, replace=False)
        context = seeded
        remaining = np.setdiff1d(remaining, seeded, assume_unique=False)

    selections: list[dict[str, object]] = []
    context_rows: list[dict[str, object]] = []
    picked_by_round: list[np.ndarray] = []

    if strategy == "oneshot":
        batch = choose_oneshot(pool, remaining, context, protocol, rng)
        remaining = _consume(pool, remaining, context, batch, 1, strategy, selections)
        context = np.concatenate([context, batch])
        picked_by_round = []
        for fake_round in range(protocol.rounds):
            start = fake_round * protocol.batch_size
            stop = (fake_round + 1) * protocol.batch_size
            picked_by_round.append(batch[start:stop] if start < len(batch) else np.array([], dtype=int))
        for index in context:
            context_rows.append(
                {
                    "strategy": strategy,
                    "round": 1,
                    "candidate_id": pool.ids[int(index)],
                }
            )
    else:
        for round_index in range(1, protocol.rounds + 1):
            batch = choose_batch(
                strategy=strategy,
                pool=pool,
                remaining=remaining,
                context=context,
                protocol=protocol,
                rng=rng,
                k=protocol.batch_size,
            )
            remaining = _consume(pool, remaining, context, batch, round_index, strategy, selections)
            context = np.concatenate([context, batch])
            picked_by_round.append(batch)
            for index in context:
                context_rows.append(
                    {
                        "strategy": strategy,
                        "round": round_index,
                        "candidate_id": pool.ids[int(index)],
                    }
                )

    curves = summarize_rounds(pool, protocol, strategy, _pad_rounds(picked_by_round, protocol))
    return ReplayResult(
        selections=pd.DataFrame(selections),
        curves=curves,
        context_log=pd.DataFrame(context_rows),
    )


def replay_all(pool: CandidatePool, protocol: Protocol, *, seed: int | None = None) -> ReplayResult:
    seed = protocol.random_state if seed is None else seed
    parts = [replay_strategy(pool, protocol, strategy, seed=seed + offset) for offset, strategy in enumerate(protocol.strategies)]
    return ReplayResult(
        selections=pd.concat([part.selections for part in parts], ignore_index=True),
        curves=pd.concat([part.curves for part in parts], ignore_index=True),
        context_log=pd.concat([part.context_log for part in parts], ignore_index=True),
    )


def _consume(
    pool: CandidatePool,
    remaining: np.ndarray,
    context: np.ndarray,
    batch: np.ndarray,
    round_index: int,
    strategy: str,
    selections: list[dict[str, object]],
) -> np.ndarray:
    if len(np.intersect1d(batch, remaining)) != len(batch):
        raise ValueError("a selected candidate was not in the remaining query pool")
    if len(np.intersect1d(batch, context)):
        raise ValueError("a selected candidate was already in context")
    for rank, index in enumerate(batch, start=1):
        selections.append(
            {
                "strategy": strategy,
                "round": round_index,
                "rank_in_batch": rank,
                "candidate_id": pool.ids[int(index)],
                "locus_id": pool.locus_id[int(index)],
                "cell": pool.cell[int(index)],
                "y": float(pool.y[int(index)]),
            }
        )
    return np.setdiff1d(remaining, batch, assume_unique=False)


def _pad_rounds(picked_by_round: list[np.ndarray], protocol: Protocol) -> list[np.ndarray]:
    if len(picked_by_round) == protocol.rounds:
        return picked_by_round
    padded = list(picked_by_round)
    while len(padded) < protocol.rounds:
        padded.append(np.array([], dtype=int))
    return padded[: protocol.rounds]
