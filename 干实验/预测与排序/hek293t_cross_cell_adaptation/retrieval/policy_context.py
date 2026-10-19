"""PolicyContext regression adaptation using unlabeled queries and labeled shots."""

from __future__ import annotations

import hashlib
import math
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from pipeline.io import stable_hash

from .base import SelectedContext, depthwise_unique, farthest_first_indices
from .neighbor_cache import atomic_npz, exact_gpu_knn


@dataclass(frozen=True)
class PolicyConfig:
    context_budget: int = 8023
    floor_fraction: float = 0.25
    query_fraction: float = 0.70
    label_weight: float = 1.0
    query_representatives: int = 256
    neighbor_oversample: float = 3.0
    source_label_bins: int = 8
    random_state: int = 42
    device: str = "cuda:4"

    def validate(self) -> None:
        if self.context_budget < 1:
            raise ValueError("PolicyContext context budget must be positive")
        if not 0 <= self.floor_fraction < 1:
            raise ValueError("floor_fraction must lie in [0, 1)")
        if not 0 < self.query_fraction < 1:
            raise ValueError("query_fraction must lie in (0, 1)")
        if self.label_weight < 0 or self.query_representatives < 1:
            raise ValueError("label weight and representative count are invalid")


def select_policy_context(
    source_x: np.ndarray,
    source_y: np.ndarray,
    query_x: np.ndarray,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    config: PolicyConfig,
    *,
    cache_path: str | Path | None = None,
    force_cache: bool = False,
) -> SelectedContext:
    config.validate()
    source_x = _matrix(source_x, "source_x")
    query_x = _matrix(query_x, "query_x")
    shot_x = _matrix(shot_x, "shot_x")
    source_y = _labels(source_y, len(source_x), "source_y")
    shot_y = _labels(shot_y, len(shot_x), "shot_y")
    if source_x.shape[1] != query_x.shape[1] or source_x.shape[1] != shot_x.shape[1]:
        raise ValueError("PolicyContext feature widths differ")
    retrieve_budget = config.context_budget - len(shot_x)
    if retrieve_budget < 1 or retrieve_budget > len(source_x):
        raise ValueError("PolicyContext retrieval budget is invalid")
    floor_budget = round(config.floor_fraction * retrieve_budget)
    floor = balanced_quantile_floor(
        source_y,
        floor_budget,
        bins=config.source_label_bins,
        random_state=config.random_state,
    )
    transfer_budget = retrieve_budget - len(floor)
    query_budget = round(config.query_fraction * transfer_budget)
    shot_budget = transfer_budget - query_budget
    representatives = farthest_first_indices(
        query_x,
        min(config.query_representatives, len(query_x)),
    )
    query_depth = _neighbor_depth(
        query_budget,
        len(representatives),
        config.neighbor_oversample,
        len(source_x),
    )
    source_digest = _array_digest(source_x)
    query_signature = stable_hash(
        {
            "kind": "query",
            "config": asdict(config),
            "source": source_digest,
            "query": _array_digest(query_x),
            "representatives": representatives.tolist(),
            "depth": query_depth,
        }
    )
    query_cache = _cache_variant(cache_path, "query")
    query_cached = (
        None
        if force_cache
        else _load_neighbors(query_cache, query_signature, len(representatives), query_depth)
    )
    if query_cached is None:
        query_neighbors, query_distances = exact_gpu_knn(
            source_x,
            query_x[representatives],
            neighbors=query_depth,
            device=config.device,
        )
        if query_cache is not None:
            atomic_npz(
                query_cache,
                signature=np.asarray(query_signature),
                representatives=representatives,
                neighbors=query_neighbors,
                distances=query_distances,
            )
    else:
        query_neighbors, query_distances = query_cached
    query_selected, query_rank, query_duplicates = depthwise_unique(
        query_neighbors,
        query_budget,
        excluded=set(map(int, floor)),
    )

    label_mean = float(source_y.mean())
    label_scale = max(float(source_y.std()), 1e-8)
    source_joint = np.concatenate(
        [source_x, config.label_weight * ((source_y - label_mean) / label_scale)[:, None]],
        axis=1,
    )
    shot_joint = np.concatenate(
        [shot_x, config.label_weight * ((shot_y - label_mean) / label_scale)[:, None]],
        axis=1,
    )
    shot_depth = _neighbor_depth(
        shot_budget,
        len(shot_x),
        config.neighbor_oversample,
        len(source_x),
    )
    shot_signature = stable_hash(
        {
            "kind": "shot_xy",
            "config": asdict(config),
            "source": source_digest,
            "source_y": _array_digest(source_y),
            "shot_x": _array_digest(shot_x),
            "shot_y": _array_digest(shot_y),
            "depth": shot_depth,
        }
    )
    shot_cache = _cache_variant(cache_path, "shot")
    shot_cached = (
        None
        if force_cache
        else _load_neighbors(shot_cache, shot_signature, len(shot_x), shot_depth)
    )
    if shot_cached is None:
        shot_neighbors, shot_distances = exact_gpu_knn(
            source_joint,
            shot_joint,
            neighbors=shot_depth,
            device=config.device,
        )
        if shot_cache is not None:
            atomic_npz(
                shot_cache,
                signature=np.asarray(shot_signature),
                neighbors=shot_neighbors,
                distances=shot_distances,
            )
    else:
        shot_neighbors, shot_distances = shot_cached
    shot_selected, shot_rank, shot_duplicates = depthwise_unique(
        shot_neighbors,
        shot_budget,
        excluded=set(map(int, np.concatenate([floor, query_selected]))),
    )
    selected = np.concatenate([floor, query_selected, shot_selected])
    if len(selected) != retrieve_budget or len(np.unique(selected)) != retrieve_budget:
        raise RuntimeError("PolicyContext did not create an exact unique source selection")
    selected = np.sort(selected.astype(np.int64, copy=False))
    if cache_path is not None:
        atomic_npz(
            cache_path,
            query_representatives=representatives,
            query_neighbors=query_neighbors,
            query_distances=query_distances,
            shot_neighbors=shot_neighbors,
            shot_distances=shot_distances,
            floor_indices=floor,
            source_indices=selected,
        )
    result = SelectedContext(
        source_indices=selected,
        shot_indices=np.arange(len(shot_x), dtype=np.int64),
        method="policy_context_regression_adapted",
        audit={
            "context_budget": config.context_budget,
            "shot_rows": len(shot_x),
            "source_retrieval_budget": retrieve_budget,
            "floor_budget": len(floor),
            "query_budget": len(query_selected),
            "shot_joint_xy_budget": len(shot_selected),
            "query_representatives": len(representatives),
            "query_maximum_neighbor_rank": query_rank,
            "shot_maximum_neighbor_rank": shot_rank,
            "query_duplicate_skips": query_duplicates,
            "shot_duplicate_skips": shot_duplicates,
            "label_weight": config.label_weight,
            "test_labels_used": False,
            "shot_labels_used": True,
        },
    )
    result.validate(
        source_rows=len(source_x),
        shot_rows=len(shot_x),
        context_budget=config.context_budget,
    )
    return result


def _cache_variant(cache_path: str | Path | None, kind: str) -> Path | None:
    if cache_path is None:
        return None
    path = Path(cache_path)
    return path.with_suffix(f".{kind}.npz")


def _load_neighbors(
    path: Path | None,
    signature: str,
    rows: int,
    columns: int,
) -> tuple[np.ndarray, np.ndarray] | None:
    if path is None or not path.is_file():
        return None
    try:
        with np.load(path, allow_pickle=False) as value:
            if str(value["signature"].item()) != signature:
                return None
            neighbors = np.asarray(value["neighbors"], dtype=np.int32)
            distances = np.asarray(value["distances"], dtype=np.float32)
        if neighbors.shape != (rows, columns) or distances.shape != neighbors.shape:
            return None
        if not np.isfinite(distances).all():
            return None
        return neighbors, distances
    except (OSError, KeyError, ValueError):
        return None


def _array_digest(value: np.ndarray) -> str:
    array = np.ascontiguousarray(value)
    digest = hashlib.sha256()
    digest.update(memoryview(array).cast("B"))
    digest.update(str(array.shape).encode("ascii"))
    digest.update(str(array.dtype).encode("ascii"))
    return digest.hexdigest()


def balanced_quantile_floor(
    labels: np.ndarray,
    budget: int,
    *,
    bins: int,
    random_state: int,
) -> np.ndarray:
    if budget == 0:
        return np.empty(0, dtype=np.int64)
    edges = np.unique(np.quantile(labels, np.linspace(0, 1, int(bins) + 1)))
    encoded = np.digitize(labels, edges[1:-1], right=True)
    groups = [np.flatnonzero(encoded == value) for value in np.unique(encoded)]
    rng = np.random.default_rng(int(random_state))
    pools = [rng.permutation(group) for group in groups]
    cursor = np.zeros(len(pools), dtype=np.int64)
    selected: list[int] = []
    while len(selected) < int(budget):
        progressed = False
        for index, pool in enumerate(pools):
            if cursor[index] >= len(pool):
                continue
            selected.append(int(pool[cursor[index]]))
            cursor[index] += 1
            progressed = True
            if len(selected) == int(budget):
                break
        if not progressed:
            raise RuntimeError("label-floor pools exhausted")
    return np.asarray(selected, dtype=np.int64)


def _neighbor_depth(budget: int, representatives: int, oversample: float, maximum: int) -> int:
    if budget == 0:
        return 1
    return min(
        maximum,
        max(32, math.ceil(budget / max(representatives, 1) * float(oversample))),
    )


def _matrix(value: np.ndarray, name: str) -> np.ndarray:
    array = np.asarray(value, dtype=np.float32)
    if array.ndim != 2 or len(array) == 0 or not np.isfinite(array).all():
        raise ValueError(f"{name} must be a finite non-empty matrix")
    return array


def _labels(value: np.ndarray, length: int, name: str) -> np.ndarray:
    array = np.asarray(value, dtype=np.float32).reshape(-1)
    if len(array) != length or not np.isfinite(array).all():
        raise ValueError(f"{name} must be finite and aligned")
    return array
