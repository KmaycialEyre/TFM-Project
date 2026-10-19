"""Per-query HeLa-shot / HEK293T-source retrieval for TabPFN3.

The policy has three disjoint HEK293T quotas inside a fixed context:

1. a label-stratified floor;
2. feature neighbours of the current query;
3. feature+label neighbours allocated depthwise across the selected HeLa shots.

The current target locus is excluded from both the HeLa shot pool and the
HEK293T source pool.  The query label is never an input to retrieval.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any, Iterable

import numpy as np


@dataclass(frozen=True)
class LocalShotPolicyConfig:
    context_budget: int = 1000
    floor_fraction: float = 0.25
    query_fraction: float = 0.75
    label_weight: float = 0.5
    source_label_bins: int = 8
    random_state: int = 42
    hela_neighbor_depth: int = 512
    source_neighbor_depth: int = 1024

    def validate(self) -> None:
        if self.context_budget < 2:
            raise ValueError("context_budget must be at least two")
        if not 0.0 <= self.floor_fraction < 1.0:
            raise ValueError("floor_fraction must lie in [0, 1)")
        if not 0.0 < self.query_fraction < 1.0:
            raise ValueError("query_fraction must lie in (0, 1)")
        if self.label_weight < 0.0:
            raise ValueError("label_weight cannot be negative")
        if self.source_label_bins < 1:
            raise ValueError("source_label_bins must be positive")


@dataclass(frozen=True)
class RetrievalQuotas:
    context: int
    hela_shots: int
    source_total: int
    source_floor: int
    source_query: int
    source_shot_xy: int


@dataclass(frozen=True)
class SelectedLocalContext:
    shot_indices: np.ndarray
    floor_source_indices: np.ndarray
    query_source_indices: np.ndarray
    shot_source_indices: np.ndarray
    hela_shot_maximum_neighbor_rank: int
    query_maximum_neighbor_rank: int
    shot_maximum_neighbor_rank: int
    query_duplicate_or_forbidden_skips: int
    shot_duplicate_or_forbidden_skips: int
    forbidden_hela_rows: int
    forbidden_source_rows: int

    @property
    def source_indices(self) -> np.ndarray:
        return np.concatenate(
            [
                self.floor_source_indices,
                self.query_source_indices,
                self.shot_source_indices,
            ]
        ).astype(np.int64, copy=False)

    def audit(self, quotas: RetrievalQuotas) -> dict[str, Any]:
        return {
            "context_budget": quotas.context,
            "hela_shot_rows": len(self.shot_indices),
            "source_retrieval_rows": len(self.source_indices),
            "source_floor_rows": len(self.floor_source_indices),
            "source_query_feature_rows": len(self.query_source_indices),
            "source_shot_joint_xy_rows": len(self.shot_source_indices),
            "hela_shot_maximum_neighbor_rank": self.hela_shot_maximum_neighbor_rank,
            "query_maximum_neighbor_rank": self.query_maximum_neighbor_rank,
            "shot_maximum_neighbor_rank": self.shot_maximum_neighbor_rank,
            "query_duplicate_or_forbidden_skips": self.query_duplicate_or_forbidden_skips,
            "shot_duplicate_or_forbidden_skips": self.shot_duplicate_or_forbidden_skips,
            "forbidden_hela_rows": self.forbidden_hela_rows,
            "forbidden_source_rows": self.forbidden_source_rows,
            "query_label_used": False,
            "shot_labels_used": True,
        }


def policy_signature(config: LocalShotPolicyConfig) -> str:
    payload = json.dumps(asdict(config), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def target_locus_id(oriented_74nt_window: str) -> str:
    """Match the canonical locus identifier used by the unified training table."""

    window = str(oriented_74nt_window).strip().upper()
    payload = json.dumps(
        {"oriented_74nt_window": window},
        ensure_ascii=True,
        sort_keys=True,
        separators=(",", ":"),
    )
    return "target_" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def retrieval_quotas(k_shots: int, config: LocalShotPolicyConfig) -> RetrievalQuotas:
    config.validate()
    k = int(k_shots)
    if k < 1 or k >= config.context_budget:
        raise ValueError("k_shots must be positive and smaller than context_budget")
    source_total = config.context_budget - k
    floor = round(config.floor_fraction * source_total)
    transfer = source_total - floor
    query = round(config.query_fraction * transfer)
    shot = transfer - query
    result = RetrievalQuotas(
        context=config.context_budget,
        hela_shots=k,
        source_total=source_total,
        source_floor=floor,
        source_query=query,
        source_shot_xy=shot,
    )
    if result.hela_shots + result.source_total != result.context:
        raise AssertionError("retrieval quota arithmetic is inconsistent")
    return result


def balanced_quantile_order(
    labels: np.ndarray,
    *,
    bins: int,
    random_state: int,
) -> np.ndarray:
    """Return a deterministic full ordering that is round-robin across label bins."""

    values = np.asarray(labels, dtype=np.float32).reshape(-1)
    if len(values) == 0 or not np.isfinite(values).all():
        raise ValueError("labels must be finite and non-empty")
    edges = np.unique(np.quantile(values, np.linspace(0, 1, int(bins) + 1)))
    encoded = np.digitize(values, edges[1:-1], right=True)
    groups = [np.flatnonzero(encoded == value) for value in np.unique(encoded)]
    rng = np.random.default_rng(int(random_state))
    pools = [rng.permutation(group) for group in groups]
    cursor = np.zeros(len(pools), dtype=np.int64)
    selected = np.empty(len(values), dtype=np.int64)
    position = 0
    while position < len(values):
        progressed = False
        for index, pool in enumerate(pools):
            if cursor[index] >= len(pool):
                continue
            selected[position] = int(pool[cursor[index]])
            position += 1
            cursor[index] += 1
            progressed = True
        if not progressed:
            raise RuntimeError("label-floor pools exhausted")
    if len(np.unique(selected)) != len(values):
        raise RuntimeError("label-floor order contains duplicates")
    return selected


def build_forbidden_source_map(
    source_loci: np.ndarray,
    relevant_loci: Iterable[str],
) -> dict[str, np.ndarray]:
    """Map only relevant loci to source row indices without a full groupby."""

    loci = np.asarray(source_loci).astype(str)
    relevant = set(map(str, relevant_loci))
    result: dict[str, list[int]] = {value: [] for value in relevant}
    for index, locus in enumerate(loci):
        if locus in result:
            result[locus].append(index)
    return {
        locus: np.asarray(indices, dtype=np.int64)
        for locus, indices in result.items()
    }


def select_local_context(
    *,
    k_shots: int,
    query_hela_neighbors: np.ndarray,
    query_source_neighbors: np.ndarray,
    hela_shot_source_neighbors: np.ndarray,
    floor_order: np.ndarray,
    forbidden_hela_indices: np.ndarray,
    forbidden_source_indices: np.ndarray,
    config: LocalShotPolicyConfig,
) -> SelectedLocalContext:
    """Select one leak-free context from precomputed neighbour lists.

    ``hela_shot_source_neighbors`` is indexed by the global HeLa row number.
    Its selected rows are used as labeled anchors for depthwise source
    allocation, giving every shot an approximately equal opportunity at each
    neighbour depth.
    """

    quotas = retrieval_quotas(k_shots, config)
    forbidden_hela = set(map(int, np.asarray(forbidden_hela_indices).reshape(-1)))
    forbidden_source = set(map(int, np.asarray(forbidden_source_indices).reshape(-1)))

    shots, shot_hela_rank, _ = _depthwise_unique(
        np.asarray(query_hela_neighbors, dtype=np.int64).reshape(1, -1),
        quotas.hela_shots,
        excluded=forbidden_hela,
    )
    if shot_hela_rank > config.hela_neighbor_depth:
        raise RuntimeError("HeLa neighbour cache is shallower than configured")

    floor = _take_ordered_unique(
        np.asarray(floor_order, dtype=np.int64),
        quotas.source_floor,
        excluded=forbidden_source,
    )
    query, query_rank, query_skips = _depthwise_unique(
        np.asarray(query_source_neighbors, dtype=np.int64).reshape(1, -1),
        quotas.source_query,
        excluded=forbidden_source.union(map(int, floor)),
    )
    shot_matrix = np.asarray(hela_shot_source_neighbors[shots], dtype=np.int64)
    shot_source, shot_rank, shot_skips = _depthwise_unique(
        shot_matrix,
        quotas.source_shot_xy,
        excluded=forbidden_source.union(
            map(int, np.concatenate([floor, query]))
        ),
    )

    selected_source = np.concatenate([floor, query, shot_source])
    if len(selected_source) != quotas.source_total:
        raise RuntimeError("source selection does not fill its quota")
    if len(np.unique(selected_source)) != len(selected_source):
        raise RuntimeError("source selection contains duplicates")
    if forbidden_hela.intersection(map(int, shots)):
        raise RuntimeError("forbidden target entered the HeLa shots")
    if forbidden_source.intersection(map(int, selected_source)):
        raise RuntimeError("forbidden target entered the HEK293T source context")

    return SelectedLocalContext(
        shot_indices=shots,
        floor_source_indices=floor,
        query_source_indices=query,
        shot_source_indices=shot_source,
        hela_shot_maximum_neighbor_rank=shot_hela_rank,
        query_maximum_neighbor_rank=query_rank,
        shot_maximum_neighbor_rank=shot_rank,
        query_duplicate_or_forbidden_skips=query_skips,
        shot_duplicate_or_forbidden_skips=shot_skips,
        forbidden_hela_rows=len(forbidden_hela),
        forbidden_source_rows=len(forbidden_source),
    )


def assemble_context(
    selection: SelectedLocalContext,
    *,
    source_x: np.ndarray,
    source_y: np.ndarray,
    hela_x: np.ndarray,
    hela_y: np.ndarray,
    source_order_rank: np.ndarray,
    hela_order_rank: np.ndarray,
    context_budget: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Assemble and lexically order HEK293T rows plus labeled HeLa shots."""

    source_indices = selection.source_indices
    shot_indices = selection.shot_indices
    features = np.concatenate(
        [
            np.asarray(source_x[source_indices], dtype=np.float32),
            np.asarray(hela_x[shot_indices], dtype=np.float32),
        ],
        axis=0,
    )
    labels = np.concatenate(
        [
            np.asarray(source_y[source_indices], dtype=np.float32),
            np.asarray(hela_y[shot_indices], dtype=np.float32),
        ]
    )
    ranks = np.concatenate(
        [
            np.asarray(source_order_rank[source_indices], dtype=np.int64),
            np.asarray(hela_order_rank[shot_indices], dtype=np.int64),
        ]
    )
    order = np.argsort(ranks, kind="stable")
    features = features[order]
    labels = labels[order]
    if features.shape != (int(context_budget), source_x.shape[1]):
        raise RuntimeError(f"invalid context feature shape: {features.shape}")
    if labels.shape != (int(context_budget),):
        raise RuntimeError(f"invalid context label shape: {labels.shape}")
    if not np.isfinite(features).all() or not np.isfinite(labels).all():
        raise RuntimeError("assembled context contains non-finite values")
    return features, labels


def combined_lexical_ranks(
    source_ids: np.ndarray,
    hela_ids: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    source = np.asarray(source_ids).astype(str)
    hela = np.asarray(hela_ids).astype(str)
    combined = np.concatenate([source, hela])
    lexical = np.argsort(combined, kind="stable")
    rank = np.empty(len(combined), dtype=np.int64)
    rank[lexical] = np.arange(len(combined), dtype=np.int64)
    return rank[: len(source)], rank[len(source) :]


def _take_ordered_unique(
    order: np.ndarray,
    budget: int,
    *,
    excluded: set[int],
) -> np.ndarray:
    selected: list[int] = []
    taken = set(excluded)
    for raw in order:
        index = int(raw)
        if index in taken:
            continue
        taken.add(index)
        selected.append(index)
        if len(selected) == int(budget):
            return np.asarray(selected, dtype=np.int64)
    raise RuntimeError(f"ordered pool exhausted at {len(selected)} of {budget}")


def _depthwise_unique(
    neighbors: np.ndarray,
    budget: int,
    *,
    excluded: set[int],
) -> tuple[np.ndarray, int, int]:
    values = np.asarray(neighbors, dtype=np.int64)
    if values.ndim != 2 or values.shape[1] == 0:
        raise ValueError("neighbor matrix must be non-empty and two-dimensional")
    taken = set(excluded)
    selected: list[int] = []
    skipped = 0
    for depth in range(values.shape[1]):
        for row in range(values.shape[0]):
            index = int(values[row, depth])
            if index in taken:
                skipped += 1
                continue
            taken.add(index)
            selected.append(index)
            if len(selected) == int(budget):
                return np.asarray(selected, dtype=np.int64), depth + 1, skipped
    raise RuntimeError(
        f"neighbor lists exhausted after selecting {len(selected)} of {budget} rows"
    )
