"""Shared context selection contracts and invariants."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass(frozen=True)
class SelectedContext:
    source_indices: np.ndarray
    shot_indices: np.ndarray
    method: str
    audit: dict[str, Any] = field(default_factory=dict)

    def validate(self, *, source_rows: int, shot_rows: int, context_budget: int) -> None:
        source = np.asarray(self.source_indices, dtype=np.int64)
        shots = np.asarray(self.shot_indices, dtype=np.int64)
        if len(shots) != shot_rows or not np.array_equal(np.sort(shots), np.arange(shot_rows)):
            raise ValueError("every shot must enter the context exactly once")
        expected_source = context_budget - shot_rows
        if len(source) != expected_source:
            raise ValueError(f"source retrieval budget mismatch: {len(source)} != {expected_source}")
        if (source < 0).any() or (source >= source_rows).any():
            raise ValueError("selected source index is out of bounds")
        if len(np.unique(source)) != len(source):
            raise ValueError("selected HEK293T source rows contain duplicates")
        if len(source) + len(shots) != context_budget:
            raise ValueError("final context does not match the fixed budget")


def farthest_first_indices(
    features: np.ndarray,
    count: int,
    *,
    tie_break_ids: np.ndarray | None = None,
) -> np.ndarray:
    values = np.asarray(features, dtype=np.float32)
    if values.ndim != 2 or len(values) == 0 or not np.isfinite(values).all():
        raise ValueError("farthest-first input must be a finite non-empty matrix")
    count = min(max(int(count), 0), len(values))
    if count == 0:
        return np.empty(0, dtype=np.int64)
    ids = np.arange(len(values), dtype=np.int64) if tie_break_ids is None else np.asarray(tie_break_ids)
    if ids.shape != (len(values),):
        raise ValueError("tie-break IDs do not align with features")
    centroid_distance = np.square(values - values.mean(axis=0)).sum(axis=1)
    first = int(np.lexsort((ids, centroid_distance))[0])
    selected = [first]
    minimum = np.square(values - values[first]).sum(axis=1)
    minimum[first] = -np.inf
    while len(selected) < count:
        available = np.flatnonzero(np.isfinite(minimum))
        winner = int(available[np.lexsort((ids[available], -minimum[available]))[0]])
        selected.append(winner)
        distance = np.square(values - values[winner]).sum(axis=1)
        minimum = np.minimum(minimum, distance)
        minimum[np.asarray(selected, dtype=np.int64)] = -np.inf
    return np.asarray(selected, dtype=np.int64)


def depthwise_unique(
    neighbors: np.ndarray,
    budget: int,
    *,
    excluded: set[int] | None = None,
) -> tuple[np.ndarray, int, int]:
    values = np.asarray(neighbors, dtype=np.int64)
    if values.ndim != 2:
        raise ValueError("neighbor matrix must be two-dimensional")
    taken = set() if excluded is None else set(excluded)
    chosen: list[int] = []
    duplicates = 0
    for depth in range(values.shape[1]):
        for row in range(values.shape[0]):
            index = int(values[row, depth])
            if index in taken:
                duplicates += 1
                continue
            taken.add(index)
            chosen.append(index)
            if len(chosen) == int(budget):
                return np.asarray(chosen, dtype=np.int64), depth + 1, duplicates
    raise RuntimeError(
        f"neighbor lists exhausted after selecting {len(chosen)} of {budget} requested rows"
    )
