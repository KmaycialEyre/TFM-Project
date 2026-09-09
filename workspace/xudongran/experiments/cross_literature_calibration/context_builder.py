"""Context Builder implementing the Tri-Partite Quota PolicyContext for In-Context Calibration.

Assembles a fixed-size (e.g. 1,000 rows) in-context prompt table for any test query,
allocating slots among:
  1. Target domain probe shots (k rows, where k in [0, 32]);
  2. Source domain quantile-balanced floor (guaranteeing coverage across efficiency spectrum);
  3. Source domain query nearest neighbors in normalized feature space;
  4. Source domain joint feature+label anchors corresponding to the target shots.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class ContextQuota:
    """Exact slot counts for context assembly."""

    k_shots: int
    n_floor: int
    n_query_nn: int
    n_joint_anchors: int
    total: int = 1000

    def __post_init__(self) -> None:
        assert self.k_shots + self.n_floor + self.n_query_nn + self.n_joint_anchors == self.total


def compute_quota(k: int, total: int = 1000) -> ContextQuota:
    """Compute deterministic slot quota based on probe shot count k."""
    if k == 0:
        # Zero-shot baseline: pure source domain context
        return ContextQuota(
            k_shots=0,
            n_floor=300,
            n_query_nn=700,
            n_joint_anchors=0,
            total=total,
        )

    # In-context calibration allocation
    n_floor = int(250 - k // 4)
    n_query_nn = int(560 - k // 2)
    n_joint_anchors = total - k - n_floor - n_query_nn

    return ContextQuota(
        k_shots=k,
        n_floor=n_floor,
        n_query_nn=n_query_nn,
        n_joint_anchors=n_joint_anchors,
        total=total,
    )


class PolicyContextBuilder:
    """Assembles in-context calibration tables combining source bank and target probes."""

    def __init__(
        self,
        X_source: np.ndarray,
        y_source: np.ndarray,
        loci_source: np.ndarray | None = None,
        context_size: int = 1000,
    ) -> None:
        self.X_source = np.asarray(X_source, dtype=float)
        self.y_source = np.asarray(y_source, dtype=float)
        self.loci_source = np.asarray(loci_source) if loci_source is not None else None
        self.context_size = context_size

        # Precompute source standardization statistics for distance computation
        self.mean = np.mean(self.X_source, axis=0)
        self.std = np.std(self.X_source, axis=0)
        self.std[self.std < 1e-6] = 1.0
        self.X_source_norm = (self.X_source - self.mean) / self.std

        # Precompute source quantile-balanced indices
        self.floor_indices = self._compute_balanced_quantile_floor()

    def _compute_balanced_quantile_floor(self, n_quantiles: int = 10) -> np.ndarray:
        """Precompute source indices evenly stratified across outcome quantiles."""
        n_source = len(self.y_source)
        quantiles = np.linspace(0, 1, n_quantiles + 1)
        bins = np.quantile(self.y_source, quantiles)
        bins[0] -= 1e-6
        bins[-1] += 1e-6

        digitized = np.digitize(self.y_source, bins) - 1
        digitized = np.clip(digitized, 0, n_quantiles - 1)

        binned_indices = [np.where(digitized == q)[0] for q in range(n_quantiles)]
        ordered_indices: list[int] = []
        max_len = max(len(idxs) for idxs in binned_indices)

        for step in range(max_len):
            for q in range(n_quantiles):
                if step < len(binned_indices[q]):
                    ordered_indices.append(binned_indices[q][step])

        return np.array(ordered_indices, dtype=int)

    def assemble_context(
        self,
        x_query: np.ndarray,
        query_locus: str | None = None,
        X_probes: np.ndarray | None = None,
        y_probes: np.ndarray | None = None,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Assemble full 1,000-row context for a single query."""
        k = len(y_probes) if (y_probes is not None and len(y_probes) > 0) else 0
        quota = compute_quota(k, total=self.context_size)

        # Available source mask: exclude query locus if present in source
        if query_locus is not None and self.loci_source is not None:
            available_source_mask = self.loci_source != query_locus
        else:
            available_source_mask = np.ones(len(self.y_source), dtype=bool)

        selected_source_set: set[int] = set()
        selected_source_list: list[int] = []

        # 1. Fill quantile floor quota
        for idx in self.floor_indices:
            if len(selected_source_list) >= quota.n_floor:
                break
            if available_source_mask[idx] and idx not in selected_source_set:
                selected_source_set.add(idx)
                selected_source_list.append(idx)

        # 2. Fill query nearest neighbors quota
        x_query_norm = (x_query - self.mean) / self.std
        dists_query = np.sum((self.X_source_norm - x_query_norm) ** 2, axis=1)
        nn_order = np.argsort(dists_query)

        for idx in nn_order:
            if len(selected_source_list) >= quota.n_floor + quota.n_query_nn:
                break
            if available_source_mask[idx] and idx not in selected_source_set:
                selected_source_set.add(idx)
                selected_source_list.append(idx)

        # 3. Fill joint anchor quota if k > 0
        if quota.n_joint_anchors > 0 and X_probes is not None and y_probes is not None:
            X_probes_norm = (X_probes - self.mean) / self.std
            # For each probe, retrieve nearest source neighbors in normalized feature space
            probe_nn_lists = []
            for p in range(k):
                dists_p = np.sum((self.X_source_norm - X_probes_norm[p]) ** 2, axis=1)
                probe_nn_lists.append(np.argsort(dists_p))

            depth = 0
            max_depth = len(self.y_source)
            while len(selected_source_list) < (quota.n_floor + quota.n_query_nn + quota.n_joint_anchors) and depth < max_depth:
                for p in range(k):
                    if len(selected_source_list) >= (quota.n_floor + quota.n_query_nn + quota.n_joint_anchors):
                        break
                    idx = probe_nn_lists[p][depth]
                    if available_source_mask[idx] and idx not in selected_source_set:
                        selected_source_set.add(idx)
                        selected_source_list.append(idx)
                depth += 1

        # Fallback to fill remaining source quota up to (total - k)
        target_source_count = self.context_size - k
        if len(selected_source_list) < target_source_count:
            for idx in range(len(self.y_source)):
                if len(selected_source_list) >= target_source_count:
                    break
                if available_source_mask[idx] and idx not in selected_source_set:
                    selected_source_set.add(idx)
                    selected_source_list.append(idx)

        # Extract selected source rows
        src_idxs = np.array(selected_source_list[:target_source_count], dtype=int)
        X_ctx_source = self.X_source[src_idxs]
        y_ctx_source = self.y_source[src_idxs]

        # Combine with target probes
        if k > 0 and X_probes is not None and y_probes is not None:
            X_context = np.vstack([X_ctx_source, X_probes])
            y_context = np.concatenate([y_ctx_source, y_probes])
        else:
            X_context = X_ctx_source
            y_context = y_ctx_source

        return X_context, y_context
