"""Cached exact feature-neighbor retrieval and fixed-budget context assembly."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ContextQuota:
    k_shots: int
    n_floor: int
    n_query_nn: int
    n_joint_anchors: int
    total: int


def compute_quota(k: int, total: int = 1000) -> ContextQuota:
    if not 0 <= k < total:
        raise ValueError("Shots must be smaller than the context budget")
    if k == 0:
        floor = int(total * 0.3)
        return ContextQuota(0, floor, total - floor, 0, total)
    remaining = total - k
    floor = min(remaining, max(0, int(total * 0.25) - k // 4))
    query = min(remaining - floor, max(0, int(total * 0.56) - k // 2))
    return ContextQuota(k, floor, query, remaining - floor - query, total)


def exact_neighbors(source, queries, count, device="cpu", chunk_size=128):
    """Retrieve once; reuse ranks for every shot count and random seed."""
    if count > len(source):
        raise ValueError("Source bank is smaller than the context budget")
    if device == "cpu":
        result = []
        sq = (source.astype(np.float64) ** 2).sum(1)
        for start in range(0, len(queries), chunk_size):
            q = queries[start : start + chunk_size].astype(np.float64)
            distances = np.maximum((q * q).sum(1)[:, None] + sq - 2 * q @ source.T, 0)
            result.append(np.argsort(distances, axis=1, kind="stable")[:, :count].astype(np.int32))
        return np.concatenate(result)
    import torch

    if device not in tuple(f"cuda:{i}" for i in range(7)):
        raise ValueError("Only physical GPUs 0 through 6 are authorized")
    with torch.inference_mode():
        bank = torch.as_tensor(source, device=device, dtype=torch.float32)
        norms = bank.square().sum(1)
        result = []
        for start in range(0, len(queries), chunk_size):
            q = torch.as_tensor(
                queries[start : start + chunk_size], device=device, dtype=torch.float32
            )
            dist = (q.square().sum(1)[:, None] + norms - 2 * q @ bank.T).clamp_min_(0)
            result.append(
                torch.argsort(dist, dim=1, stable=True)[:, :count].to(torch.int32).cpu().numpy()
            )
        return np.concatenate(result)


class PolicyContextBuilder:
    def __init__(self, X_source, y_source, loci_source=None, context_size=1000):
        self.X_source = np.asarray(X_source, dtype=np.float32)
        self.y_source = np.asarray(y_source, dtype=np.float32)
        self.loci_source = None if loci_source is None else np.asarray(loci_source)
        self.context_size = context_size
        if len(self.X_source) < context_size:
            raise ValueError("Insufficient source rows for an exact context budget")
        # Inputs use the shared source-fitted standardized F1 encoder.
        ordered = np.argsort(self.y_source, kind="stable")
        bins = np.array_split(ordered, 10)
        self.floor_indices = np.array(
            [b[j] for j in range(max(map(len, bins))) for b in bins if j < len(b)], dtype=np.int32
        )

    def source_indices(self, query_rank, probe_ranks, k):
        quota = compute_quota(k, self.context_size)
        selected = np.zeros(len(self.y_source), dtype=bool)
        values = []

        def add(rank, limit):
            for index in rank:
                if len(values) >= limit:
                    break
                if not selected[index]:
                    selected[index] = True
                    values.append(int(index))

        add(self.floor_indices, quota.n_floor)
        add(query_rank, quota.n_floor + quota.n_query_nn)
        if k:
            # Feature-only anchors, round-robin across probes (no target evaluation labels).
            add(np.asarray(probe_ranks).T.ravel(), self.context_size - k)
        if len(values) != self.context_size - k:
            raise ValueError("Cached ranks cannot fill the context quota")
        return np.asarray(sorted(values), dtype=np.int32)

    def arrays(self, source_indices, probe_x, probe_y):
        xs, ys = self.X_source[source_indices], self.y_source[source_indices]
        if len(probe_y):
            xs, ys = np.vstack((xs, probe_x)), np.concatenate((ys, probe_y))
        return xs, ys

    def assemble_context(self, x_query, query_locus=None, X_probes=None, y_probes=None):
        if (
            query_locus is not None
            and self.loci_source is not None
            and np.any(self.loci_source == query_locus)
        ):
            raise ValueError("Exclude target loci from source before constructing the shared bank")
        k = 0 if y_probes is None else len(y_probes)
        query_rank = exact_neighbors(self.X_source, np.asarray(x_query)[None], self.context_size)[0]
        probe_ranks = [] if not k else exact_neighbors(self.X_source, X_probes, self.context_size)
        ids = self.source_indices(query_rank, probe_ranks, k)
        return self.arrays(
            ids,
            np.empty((0, self.X_source.shape[1])) if not k else X_probes,
            np.empty(0) if not k else y_probes,
        )
