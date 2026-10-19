from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from .splits import sample_source_pool


@dataclass(frozen=True)
class SelectedContext:
    source_index: np.ndarray
    target_shot_index: np.ndarray
    budget: int
    method: str
    includes_all_target_shots: bool
    audit: dict[str, int | float | str | bool]


def _standardize(train: np.ndarray, query: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    scaler = StandardScaler()
    return scaler.fit_transform(train), scaler.transform(query)


def _unique_take(indices: np.ndarray, limit: int) -> np.ndarray:
    seen: list[int] = []
    for value in np.asarray(indices, dtype=int).tolist():
        if value not in seen:
            seen.append(int(value))
        if len(seen) >= limit:
            break
    return np.asarray(seen, dtype=int)


def select_context(
    source_x: np.ndarray,
    source_y: np.ndarray,
    shot_x: np.ndarray,
    query_x: np.ndarray,
    *,
    budget: int,
    method: str,
    seed: int,
    floor_fraction: float = 0.25,
    query_fraction: float = 0.75,
) -> SelectedContext:
    """Select source rows. Target shots are forced into the remaining context outside this set.

    `budget` is the total inference budget B, including target shots when k>0.
    """

    n_source = int(len(source_x))
    k = int(len(shot_x))
    if budget < k:
        raise ValueError(f"budget B={budget} cannot hold k={k} target shots")
    source_budget = int(budget) - k
    if method == "target_only":
        return SelectedContext(
            source_index=np.empty(0, dtype=int),
            target_shot_index=np.arange(k, dtype=int),
            budget=int(budget),
            method=method,
            includes_all_target_shots=True,
            audit={"source_selected": 0, "target_shots": k, "source_budget": source_budget},
        )
    if source_budget <= 0 or n_source == 0:
        return SelectedContext(
            source_index=np.empty(0, dtype=int),
            target_shot_index=np.arange(k, dtype=int),
            budget=int(budget),
            method=method,
            includes_all_target_shots=True,
            audit={"source_selected": 0, "target_shots": k, "reason": "no_source_budget"},
        )

    rng = np.random.default_rng(int(seed))
    if method in {"random", "source_count"}:
        take = min(source_budget, n_source)
        chosen = rng.choice(n_source, size=take, replace=False)
        chosen.sort()
    elif method == "balanced":
        frame = pd.DataFrame({"y": source_y, "idx": np.arange(n_source)})
        sampled = sample_source_pool(
            frame,
            min(source_budget, n_source),
            seed=seed,
            label_col="y",
            balanced=True,
        )
        chosen = sampled["idx"].to_numpy(dtype=int)
    elif method in {"policy_like", "similarity_only", "conflict_aware"}:
        chosen = _policy_like(
            source_x,
            source_y,
            shot_x,
            query_x,
            source_budget=min(source_budget, n_source),
            seed=seed,
            floor_fraction=floor_fraction,
            query_fraction=query_fraction,
        )
    else:
        raise ValueError(f"unknown selection method: {method}")

    chosen = _unique_take(chosen, min(source_budget, n_source))
    return SelectedContext(
        source_index=np.asarray(chosen, dtype=int),
        target_shot_index=np.arange(k, dtype=int),
        budget=int(budget),
        method=method,
        includes_all_target_shots=True,
        audit={
            "source_selected": int(len(chosen)),
            "target_shots": k,
            "source_budget": source_budget,
            "total_context": int(len(chosen) + k),
        },
    )


def _policy_like(
    source_x: np.ndarray,
    source_y: np.ndarray,
    shot_x: np.ndarray,
    query_x: np.ndarray,
    *,
    source_budget: int,
    seed: int,
    floor_fraction: float,
    query_fraction: float,
) -> np.ndarray:
    rng = np.random.default_rng(int(seed))
    floor_n = int(round(float(floor_fraction) * source_budget))
    floor_n = min(max(floor_n, 0), source_budget)
    floor = _balanced_floor(source_y, floor_n, seed=seed)
    remain = [i for i in range(len(source_x)) if i not in set(floor.tolist())]
    leftover = source_budget - int(len(floor))
    if leftover <= 0 or not remain:
        return floor

    source_remain = source_x[np.asarray(remain, dtype=int)]
    src_std, q_std = _standardize(source_remain, query_x if len(query_x) else source_remain[:1])
    query_n = int(round(float(query_fraction) * leftover))
    query_n = min(max(query_n, 0), leftover)
    shot_n = leftover - query_n
    selected: list[int] = []

    if query_n and len(query_x):
        nn = NearestNeighbors(n_neighbors=min(32, len(source_remain)), algorithm="auto")
        nn.fit(src_std)
        reps = _farthest_first(q_std, count=min(len(q_std), max(1, query_n // 2 or 1)), rng=rng)
        distances, indices = nn.kneighbors(q_std[reps])
        order = np.argsort(distances, axis=None)
        flat = indices.reshape(-1)[order]
        picked = _unique_take(np.asarray(remain, dtype=int)[flat], query_n)
        selected.extend(int(i) for i in picked.tolist())

    unused = [i for i in remain if i not in selected]
    if shot_n and len(shot_x) and unused:
        unused_x = source_x[np.asarray(unused, dtype=int)]
        unused_std, shot_std = _standardize(unused_x, shot_x)
        nn = NearestNeighbors(n_neighbors=min(16, len(unused)), algorithm="auto")
        nn.fit(unused_std)
        _, indices = nn.kneighbors(shot_std)
        picked = _unique_take(np.asarray(unused, dtype=int)[indices.reshape(-1)], shot_n)
        selected.extend(int(i) for i in picked.tolist())
        unused = [i for i in unused if i not in selected]

    missing = source_budget - len(floor) - len(selected)
    if missing > 0 and unused:
        extra = rng.choice(unused, size=min(missing, len(unused)), replace=False)
        selected.extend(int(i) for i in np.asarray(extra).tolist())
    return np.concatenate([floor, np.asarray(selected, dtype=int)]) if len(floor) else np.asarray(selected, dtype=int)


def _balanced_floor(source_y: np.ndarray, floor_n: int, *, seed: int) -> np.ndarray:
    if floor_n <= 0:
        return np.empty(0, dtype=int)
    frame = pd.DataFrame({"y": source_y, "idx": np.arange(len(source_y))})
    sampled = sample_source_pool(frame, floor_n, seed=seed, label_col="y", balanced=True)
    return sampled["idx"].to_numpy(dtype=int)


def _farthest_first(x: np.ndarray, count: int, rng: np.random.Generator) -> np.ndarray:
    count = min(int(count), len(x))
    if count <= 0:
        return np.empty(0, dtype=int)
    start = int(rng.integers(0, len(x)))
    selected = [start]
    distances = np.full(len(x), np.inf)
    for _ in range(1, count):
        last = x[selected[-1]]
        distances = np.minimum(distances, np.linalg.norm(x - last, axis=1))
        distances[np.asarray(selected, dtype=int)] = -1.0
        selected.append(int(np.argmax(distances)))
    return np.asarray(selected, dtype=int)
