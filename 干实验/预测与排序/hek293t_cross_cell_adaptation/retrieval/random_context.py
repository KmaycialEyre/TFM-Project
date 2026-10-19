"""Uniform HEK293T context with mandatory target-cell shots."""

from __future__ import annotations

import numpy as np

from .base import SelectedContext


def select_random_context(
    *,
    source_rows: int,
    shot_rows: int,
    context_budget: int,
    random_state: int,
) -> SelectedContext:
    retrieve_budget = int(context_budget) - int(shot_rows)
    if retrieve_budget < 1 or retrieve_budget > source_rows:
        raise ValueError("random retrieval budget is invalid")
    rng = np.random.default_rng(int(random_state))
    source = np.sort(rng.choice(source_rows, size=retrieve_budget, replace=False))
    result = SelectedContext(
        source_indices=source,
        shot_indices=np.arange(shot_rows, dtype=np.int64),
        method="random",
        audit={
            "random_state": int(random_state),
            "context_budget": int(context_budget),
            "shot_rows": int(shot_rows),
            "source_retrieval_budget": retrieve_budget,
        },
    )
    result.validate(source_rows=source_rows, shot_rows=shot_rows, context_budget=context_budget)
    return result
