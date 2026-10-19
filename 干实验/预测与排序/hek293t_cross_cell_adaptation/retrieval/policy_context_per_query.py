"""PolicyContext selection with one independent context per query row."""

from __future__ import annotations

import hashlib
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from pipeline.io import stable_hash

from .base import depthwise_unique
from .neighbor_cache import ExactGpuKnnIndex, atomic_npz, exact_gpu_knn
from .policy_context import PolicyConfig, balanced_quantile_floor

ALGORITHM_VERSION = "policy_context_regression_per_query_v1"


@dataclass(frozen=True)
class PerQueryContextBatch:
    """HEK293T row indices for several independent query contexts."""

    source_indices: np.ndarray
    audit: dict[str, Any]

    def validate(
        self,
        *,
        query_rows: int,
        source_rows: int,
        shot_rows: int,
        context_budget: int,
    ) -> None:
        values = np.asarray(self.source_indices)
        expected_source = int(context_budget) - int(shot_rows)
        if values.shape != (int(query_rows), expected_source):
            raise ValueError(
                f"per-query source index shape mismatch: {values.shape} != "
                f"({query_rows}, {expected_source})"
            )
        if (values < 0).any() or (values >= int(source_rows)).any():
            raise ValueError("per-query source context contains an out-of-range index")
        for row in values:
            if len(np.unique(row)) != expected_source:
                raise ValueError("a per-query HEK293T context contains duplicate rows")


@dataclass
class PolicyContextPerQueryIndex:
    """Static floor and shot-label index reused by all target query rows."""

    source_x: np.ndarray
    config: PolicyConfig
    floor_indices: np.ndarray
    shot_neighbors: np.ndarray
    retrieve_budget: int
    query_budget: int
    shot_budget: int
    shot_rows: int
    signature: str
    static_audit: dict[str, Any]

    @classmethod
    def build(
        cls,
        source_x: np.ndarray,
        source_y: np.ndarray,
        shot_x: np.ndarray,
        shot_y: np.ndarray,
        config: PolicyConfig,
        *,
        cache_path: str | Path | None = None,
        force_cache: bool = False,
    ) -> PolicyContextPerQueryIndex:
        config.validate()
        source_values = _matrix(source_x, "source_x")
        source_targets = _labels(source_y, len(source_values), "source_y")
        shot_values = _matrix(shot_x, "shot_x")
        shot_targets = _labels(shot_y, len(shot_values), "shot_y")
        if source_values.shape[1] != shot_values.shape[1]:
            raise ValueError("PolicyContext source and shot feature widths differ")

        retrieve_budget = int(config.context_budget) - len(shot_values)
        if retrieve_budget < 1 or retrieve_budget > len(source_values):
            raise ValueError("PolicyContext per-query retrieval budget is invalid")
        floor_budget = round(float(config.floor_fraction) * retrieve_budget)
        floor = balanced_quantile_floor(
            source_targets,
            floor_budget,
            bins=int(config.source_label_bins),
            random_state=int(config.random_state),
        )
        transfer_budget = retrieve_budget - len(floor)
        query_budget = round(float(config.query_fraction) * transfer_budget)
        shot_budget = transfer_budget - query_budget

        source_digest = _array_digest(source_values)
        signature = stable_hash(
            {
                "algorithm": ALGORITHM_VERSION,
                "config": asdict(config),
                "source_x": source_digest,
                "source_y": _array_digest(source_targets),
                "shot_x": _array_digest(shot_values),
                "shot_y": _array_digest(shot_targets),
                "retrieve_budget": retrieve_budget,
                "query_budget": query_budget,
                "shot_budget": shot_budget,
            }
        )
        cached = (
            None
            if force_cache
            else _load_static_cache(
                cache_path,
                signature=signature,
                floor_rows=len(floor),
                shot_rows=len(shot_values),
            )
        )
        if cached is None:
            target_mean = float(source_targets.mean())
            target_scale = max(float(source_targets.std()), 1e-8)
            source_joint = np.concatenate(
                [
                    source_values,
                    float(config.label_weight)
                    * ((source_targets - target_mean) / target_scale)[:, None],
                ],
                axis=1,
            )
            shot_joint = np.concatenate(
                [
                    shot_values,
                    float(config.label_weight)
                    * ((shot_targets - target_mean) / target_scale)[:, None],
                ],
                axis=1,
            )
            # A query-specific context can exclude a different set of rows from
            # the shot candidate lists.  Include an allowance for every earlier
            # selection so the lists do not become exhausted in normal data.
            shot_depth = min(
                len(source_values),
                max(
                    32,
                    math.ceil(
                        (shot_budget + len(floor) + query_budget)
                        / max(len(shot_values), 1)
                        * float(config.neighbor_oversample)
                    ),
                ),
            )
            shot_neighbors, shot_distances = exact_gpu_knn(
                source_joint,
                shot_joint,
                neighbors=shot_depth,
                device=str(config.device),
            )
            if cache_path is not None:
                atomic_npz(
                    cache_path,
                    signature=np.asarray(signature),
                    floor_indices=floor.astype(np.int32),
                    shot_neighbors=shot_neighbors.astype(np.int32),
                    shot_distances=shot_distances.astype(np.float32),
                )
        else:
            floor, shot_neighbors, shot_distances = cached
            shot_depth = int(shot_neighbors.shape[1])

        return cls(
            source_x=source_values,
            config=config,
            floor_indices=np.asarray(floor, dtype=np.int64),
            shot_neighbors=np.asarray(shot_neighbors, dtype=np.int32),
            retrieve_budget=retrieve_budget,
            query_budget=query_budget,
            shot_budget=shot_budget,
            shot_rows=len(shot_values),
            signature=signature,
            static_audit={
                "algorithm": ALGORITHM_VERSION,
                "signature": signature,
                "context_budget": int(config.context_budget),
                "source_retrieval_budget": retrieve_budget,
                "shot_rows": len(shot_values),
                "floor_budget": len(floor),
                "query_budget": query_budget,
                "shot_joint_xy_budget": shot_budget,
                "shot_neighbor_depth": shot_depth,
                "label_weight": float(config.label_weight),
                "query_context_mode": "independent_per_query",
                "context_shared_across_queries": False,
                "query_representatives_per_context": 1,
                "configured_query_representatives": int(config.query_representatives),
                "test_labels_used": False,
                "shot_labels_used": True,
            },
        )

    def select(
        self,
        query_x: np.ndarray,
        *,
        knn_query_batch_size: int = 8,
        neighbor_index: ExactGpuKnnIndex | None = None,
    ) -> PerQueryContextBatch:
        queries = _matrix(query_x, "query_x")
        if queries.shape[1] != self.source_x.shape[1]:
            raise ValueError("PolicyContext source and query feature widths differ")
        query_depth = min(
            len(self.source_x),
            max(
                32,
                math.ceil(self.query_budget * float(self.config.neighbor_oversample)),
                self.query_budget + len(self.floor_indices),
            ),
        )
        if neighbor_index is None:
            query_neighbors, _query_distances = exact_gpu_knn(
                self.source_x,
                queries,
                neighbors=query_depth,
                device=str(self.config.device),
                query_batch_size=max(1, int(knn_query_batch_size)),
            )
        else:
            if (
                neighbor_index.rows != len(self.source_x)
                or neighbor_index.features != self.source_x.shape[1]
                or str(neighbor_index.device) != str(self.config.device)
            ):
                raise ValueError("resident kNN index does not match this PolicyContext index")
            query_neighbors, _query_distances = neighbor_index.query(
                queries,
                neighbors=query_depth,
                query_batch_size=max(1, int(knn_query_batch_size)),
            )
        selected_rows = np.empty(
            (len(queries), self.retrieve_budget),
            dtype=np.int32,
        )
        query_ranks = np.empty(len(queries), dtype=np.int32)
        shot_ranks = np.empty(len(queries), dtype=np.int32)
        query_duplicate_skips = np.empty(len(queries), dtype=np.int32)
        shot_duplicate_skips = np.empty(len(queries), dtype=np.int32)
        floor_set = set(map(int, self.floor_indices))
        for position in range(len(queries)):
            query_selected, query_rank, query_duplicates = depthwise_unique(
                query_neighbors[position : position + 1],
                self.query_budget,
                excluded=floor_set,
            )
            shot_selected, shot_rank, shot_duplicates = depthwise_unique(
                self.shot_neighbors,
                self.shot_budget,
                excluded=floor_set.union(map(int, query_selected)),
            )
            selected = np.concatenate(
                [self.floor_indices, query_selected, shot_selected]
            )
            if (
                len(selected) != self.retrieve_budget
                or len(np.unique(selected)) != self.retrieve_budget
            ):
                raise RuntimeError(
                    f"PolicyContext query {position} did not create an exact unique selection"
                )
            selected_rows[position] = np.sort(selected).astype(np.int32, copy=False)
            query_ranks[position] = int(query_rank)
            shot_ranks[position] = int(shot_rank)
            query_duplicate_skips[position] = int(query_duplicates)
            shot_duplicate_skips[position] = int(shot_duplicates)

        result = PerQueryContextBatch(
            source_indices=selected_rows,
            audit={
                **self.static_audit,
                "query_rows": len(queries),
                "query_neighbor_depth": query_depth,
                "query_maximum_neighbor_rank": int(query_ranks.max()),
                "shot_maximum_neighbor_rank": int(shot_ranks.max()),
                "query_duplicate_skips": int(query_duplicate_skips.sum()),
                "shot_duplicate_skips": int(shot_duplicate_skips.sum()),
            },
        )
        result.validate(
            query_rows=len(queries),
            source_rows=len(self.source_x),
            shot_rows=self.shot_rows,
            context_budget=int(self.config.context_budget),
        )
        return result


def _load_static_cache(
    cache_path: str | Path | None,
    *,
    signature: str,
    floor_rows: int,
    shot_rows: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    if cache_path is None:
        return None
    path = Path(cache_path)
    if not path.is_file():
        return None
    try:
        with np.load(path, allow_pickle=False) as value:
            if str(value["signature"].item()) != signature:
                return None
            floor = np.asarray(value["floor_indices"], dtype=np.int64)
            neighbors = np.asarray(value["shot_neighbors"], dtype=np.int32)
            distances = np.asarray(value["shot_distances"], dtype=np.float32)
        if floor.shape != (int(floor_rows),):
            return None
        if neighbors.ndim != 2 or neighbors.shape[0] != int(shot_rows):
            return None
        if distances.shape != neighbors.shape or not np.isfinite(distances).all():
            return None
        return floor, neighbors, distances
    except (OSError, KeyError, ValueError):
        return None


def _array_digest(value: np.ndarray) -> str:
    array = np.ascontiguousarray(value)
    digest = hashlib.sha256()
    digest.update(memoryview(array).cast("B"))
    digest.update(str(array.shape).encode("ascii"))
    digest.update(str(array.dtype).encode("ascii"))
    return digest.hexdigest()


def _matrix(value: np.ndarray, name: str) -> np.ndarray:
    array = np.asarray(value, dtype=np.float32)
    if array.ndim != 2 or len(array) == 0 or not np.isfinite(array).all():
        raise ValueError(f"{name} must be a finite non-empty matrix")
    return array


def _labels(value: np.ndarray, length: int, name: str) -> np.ndarray:
    array = np.asarray(value, dtype=np.float32).reshape(-1)
    if len(array) != int(length) or not np.isfinite(array).all():
        raise ValueError(f"{name} must be finite and aligned")
    return array
