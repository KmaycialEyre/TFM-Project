from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class RateLocation:
    name: str
    source_index: int
    target_index: int
    repeats: int = 1
    repeat_offset_index: int | None = None


def build_rate_layout(graph: object) -> list[RateLocation]:
    """Mirror OptiPrime's generator-matrix layout without retaining full matrices."""
    state_names = list(graph.state_names)
    next_repeat_state = len(state_names)
    locations: list[RateLocation] = []
    for source_index, source_name in enumerate(state_names):
        source = graph.states[source_name]
        for target in graph[source]:
            target_index = state_names.index(target.name)
            rate = graph.edges[source, target]["rate"]
            repeat_offset = None
            if rate.repeats > 1:
                repeat_offset = next_repeat_state
                next_repeat_state += rate.repeats - 1
            locations.append(
                RateLocation(
                    name=rate.name,
                    source_index=source_index,
                    target_index=target_index,
                    repeats=rate.repeats,
                    repeat_offset_index=repeat_offset,
                )
            )
    names = [location.name for location in locations]
    if len(names) != len(set(names)):
        raise ValueError("rate names are not unique in the reaction graph")
    return locations


def extract_named_rates(
    generator_matrices: np.ndarray,
    repeat_lengths: Mapping[str, Sequence[int] | np.ndarray],
    layout: Sequence[RateLocation],
) -> dict[str, np.ndarray]:
    matrices = np.asarray(generator_matrices)
    if matrices.ndim != 3 or matrices.shape[1] != matrices.shape[2]:
        raise ValueError(f"expected (batch, state, state) matrices, got {matrices.shape}")
    extracted: dict[str, np.ndarray] = {}
    for location in layout:
        direct = matrices[:, location.source_index, location.target_index]
        if location.repeats == 1:
            values = direct
        else:
            if location.repeat_offset_index is None:
                raise ValueError(f"missing repeat offset for {location.name}")
            if location.name not in repeat_lengths:
                raise KeyError(f"missing repeat lengths for {location.name}")
            lengths = np.asarray(repeat_lengths[location.name]).reshape(-1)
            if len(lengths) != len(matrices):
                raise ValueError(f"repeat length batch mismatch for {location.name}")
            expanded = matrices[:, location.source_index, location.repeat_offset_index]
            values = np.where(lengths == 1, direct, expanded)
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(f"invalid extracted pseudorate for {location.name}")
        extracted[location.name] = np.asarray(values)
    return extracted
