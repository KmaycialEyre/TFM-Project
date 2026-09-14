from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class RetrievedContext:
    source_index: np.ndarray
    x: np.ndarray
    y: np.ndarray
    method: str
    n_source: int
    n_shot: int


def _as_2d(values: np.ndarray, name: str) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    if array.ndim != 2:
        raise ValueError(f"{name} must be 2d")
    return array


def feature_only_ranks(source_x: np.ndarray, query_x: np.ndarray) -> np.ndarray:
    source = _as_2d(source_x, "source_x").astype(np.float64, copy=False)
    query = _as_2d(query_x, "query_x").astype(np.float64, copy=False)
    sq = (source**2).sum(1)
    qq = (query**2).sum(1)[:, None]
    dist = np.maximum(qq + sq - 2.0 * (query @ source.T), 0.0)
    dist = np.nan_to_num(dist, nan=np.inf, posinf=np.inf, neginf=np.inf)
    return np.argsort(dist, axis=1, kind="stable")


def feature_only_source_ids(
    source_x: np.ndarray,
    query_x: np.ndarray,
    shot_x: np.ndarray,
    *,
    n_source: int,
) -> np.ndarray:
    """Feature-only retrieval. shot_y is intentionally unused."""

    source = _as_2d(source_x, "source_x")
    if n_source > len(source):
        raise ValueError("n_source exceeds source bank")
    if n_source <= 0:
        return np.empty(0, dtype=int)
    probes = query_x if len(shot_x) == 0 else np.vstack([query_x, shot_x])
    ranks = feature_only_ranks(source, probes)
    selected: list[int] = []
    seen: set[int] = set()
    for column in ranks.T:
        for index in column.tolist():
            idx = int(index)
            if idx in seen:
                continue
            seen.add(idx)
            selected.append(idx)
            if len(selected) >= n_source:
                return np.asarray(sorted(selected), dtype=int)
    raise ValueError("could not fill feature-only source quota")


def xy_joint_source_ids(
    source_x: np.ndarray,
    source_y: np.ndarray,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    query_x: np.ndarray,
    *,
    n_source: int,
    label_weight: float = 1.0,
) -> np.ndarray:
    """X+y joint anchors for the shot path; query path stays feature-only mix."""

    if n_source <= 0:
        return np.empty(0, dtype=int)
    source = _as_2d(source_x, "source_x")
    y = np.asarray(source_y, dtype=float)
    scale = max(float(np.std(y)), 1e-8)
    source_joint = np.hstack([source, label_weight * ((y - float(np.mean(y))) / scale)[:, None]])
    if len(shot_x):
        shot_joint = np.hstack(
            [
                _as_2d(shot_x, "shot_x"),
                label_weight * ((np.asarray(shot_y, dtype=float) - float(np.mean(y))) / scale)[:, None],
            ]
        )
        ranks = feature_only_ranks(source_joint, shot_joint)
    else:
        ranks = feature_only_ranks(source, query_x)
    selected: list[int] = []
    seen: set[int] = set()
    for column in ranks.T:
        for index in column.tolist():
            idx = int(index)
            if idx in seen:
                continue
            seen.add(idx)
            selected.append(idx)
            if len(selected) >= n_source:
                return np.asarray(sorted(selected), dtype=int)
    raise ValueError("could not fill xy-joint source quota")


def assemble(
    source_x: np.ndarray,
    source_y: np.ndarray,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    source_index: np.ndarray,
    *,
    method: str,
    shot_placement: str = "tail",
    seed: int = 0,
) -> RetrievedContext:
    src_x = _as_2d(source_x, "source_x")[np.asarray(source_index, dtype=int)]
    src_y = np.asarray(source_y, dtype=float)[np.asarray(source_index, dtype=int)]
    shot_x = np.asarray(shot_x, dtype=float).reshape(len(shot_y), -1) if len(shot_y) else src_x[:0]
    shot_y = np.asarray(shot_y, dtype=float)
    if len(shot_y):
        x = np.vstack([src_x, shot_x])
        y = np.concatenate([src_y, shot_y])
        source_marker = np.concatenate([np.zeros(len(src_x)), np.ones(len(shot_y))])
    else:
        x, y = src_x, src_y
        source_marker = np.zeros(len(src_x))
    if shot_placement == "shuffled":
        rng = np.random.default_rng(int(seed) + 5)
        order = rng.permutation(len(y))
        x, y, source_marker = x[order], y[order], source_marker[order]
    elif shot_placement != "tail":
        raise ValueError(shot_placement)
    return RetrievedContext(
        source_index=np.asarray(source_index, dtype=int),
        x=x,
        y=y,
        method=method,
        n_source=int(len(source_index)),
        n_shot=int(len(shot_y)),
    )


def jaccard(a: np.ndarray, b: np.ndarray) -> float:
    left, right = set(map(int, a.tolist())), set(map(int, b.tolist()))
    if not left and not right:
        return 1.0
    return float(len(left & right) / len(left | right))
