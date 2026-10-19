from __future__ import annotations

from dataclasses import dataclass

import numpy as np


BINDING_CONDITIONS = (
    "blind_concat",
    "correct_binding",
    "query_swap",
    "random_marker",
    "consistent_recode",
)


@dataclass(frozen=True)
class MarkedArrays:
    name: str
    context_x: np.ndarray
    query_x: np.ndarray
    context_marker: np.ndarray | None
    query_marker: np.ndarray | None
    categorical_index: int | None
    notes: str


def attach_column(x: np.ndarray, marker: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    marker = np.asarray(marker, dtype=float).reshape(-1, 1)
    if len(marker) != len(x):
        raise ValueError("marker length must match rows")
    return np.hstack([x, marker])


def markers_for_context(n_source: int, n_shot: int, *, source_value: float, shot_value: float) -> np.ndarray:
    return np.concatenate(
        [np.full(n_source, source_value, dtype=float), np.full(n_shot, shot_value, dtype=float)]
    )


def apply_binding(
    name: str,
    context_x: np.ndarray,
    query_x: np.ndarray,
    *,
    n_source: int,
    n_shot: int,
    seed: int,
    as_categorical: bool = False,
) -> MarkedArrays:
    n_query = len(query_x)
    cat = (context_x.shape[1] if as_categorical else None)
    if name == "blind_concat":
        return MarkedArrays(
            name,
            np.asarray(context_x, dtype=float),
            np.asarray(query_x, dtype=float),
            None,
            None,
            None,
            "no domain column",
        )
    if name == "correct_binding":
        ctx = markers_for_context(n_source, n_shot, source_value=0.0, shot_value=1.0)
        qry = np.ones(n_query)
        notes = "source=0, shots=1, query_B=1"
    elif name == "query_swap":
        ctx = markers_for_context(n_source, n_shot, source_value=0.0, shot_value=1.0)
        qry = np.zeros(n_query)
        notes = "same context as correct_binding; query marked as domain A"
    elif name == "random_marker":
        rng = np.random.default_rng(int(seed) + 77)
        ctx = rng.integers(0, 2, size=n_source + n_shot).astype(float)
        qry = rng.integers(0, 2, size=n_query).astype(float)
        notes = "Bernoulli(0.5) per row, independent of true domain; p=0.5"
    elif name == "consistent_recode":
        ctx = markers_for_context(n_source, n_shot, source_value=1.0, shot_value=0.0)
        qry = np.zeros(n_query)
        notes = "global recode source=1, shots/query_B=0; tests special meaning of 1"
    else:
        raise ValueError(name)
    return MarkedArrays(
        name,
        attach_column(context_x, ctx),
        attach_column(query_x, qry),
        ctx,
        qry,
        cat if as_categorical else None,
        notes,
    )


def sync_permute(
    context_x: np.ndarray,
    context_y: np.ndarray,
    context_marker: np.ndarray | None,
    *,
    seed: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    rng = np.random.default_rng(int(seed) + 9)
    order = rng.permutation(len(context_y))
    marker = None if context_marker is None else context_marker[order]
    return context_x[order], context_y[order], marker
