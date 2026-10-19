"""Label-free matched-donor perturbations and coalition construction."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from itertools import combinations

import numpy as np
import pandas as pd
from feature_groups import FeatureGroup
from sklearn.neighbors import NearestNeighbors


@dataclass(frozen=True)
class VariantSpec:
    position: int
    kind: str
    repeat: int
    group_a: str
    group_b: str

    @property
    def state(self) -> str:
        if self.kind == "baseline":
            return "baseline"
        if self.kind == "single":
            return f"single:{self.group_a}"
        return f"pair:{self.group_a}+{self.group_b}"


@dataclass(frozen=True)
class DonorPlan:
    donor_indices: np.ndarray
    diagnostics: pd.DataFrame


def variant_specs(groups: tuple[FeatureGroup, ...], repeats: int) -> tuple[VariantSpec, ...]:
    specs = [
        VariantSpec(
            position=0,
            kind="baseline",
            repeat=-1,
            group_a="",
            group_b="",
        )
    ]
    group_names = [group.name for group in groups]
    for repeat in range(int(repeats)):
        for name in group_names:
            specs.append(
                VariantSpec(
                    position=len(specs),
                    kind="single",
                    repeat=repeat,
                    group_a=name,
                    group_b="",
                )
            )
        for first, second in combinations(group_names, 2):
            specs.append(
                VariantSpec(
                    position=len(specs),
                    kind="pair",
                    repeat=repeat,
                    group_a=first,
                    group_b=second,
                )
            )
    return tuple(specs)


def select_matched_donors(
    pool_features: np.ndarray,
    pool_loci: np.ndarray,
    query_positions: np.ndarray,
    groups: tuple[FeatureGroup, ...],
    *,
    repeats: int,
    nearest_candidates: int,
    choice_window: int,
    clip_scaled_features: float,
    minimum_group_distance: float,
    random_seed: int,
    cpu_threads: int,
) -> DonorPlan:
    """Match donors using every encoded column outside the replaced group.

    The outcome column is intentionally absent from this API.  Every selected
    donor is a different row and target locus, and its group vector must differ
    from the query's group vector.
    """

    features = np.asarray(pool_features, dtype=np.float32)
    loci = np.asarray(pool_loci, dtype=str).reshape(-1)
    selected = np.asarray(query_positions, dtype=np.int64).reshape(-1)
    if features.ndim != 2 or len(features) != len(loci):
        raise ValueError("donor features and locus IDs must be an aligned matrix")
    if not len(selected) or (selected < 0).any() or (selected >= len(features)).any():
        raise ValueError("query positions are empty or outside the donor pool")
    if len(np.unique(selected)) != len(selected):
        raise ValueError("query positions must be unique")
    all_columns = np.arange(features.shape[1], dtype=np.int64)
    donors = np.empty((len(selected), len(groups), int(repeats)), dtype=np.int32)
    diagnostics: list[dict[str, object]] = []
    clipped = np.clip(features, -float(clip_scaled_features), float(clip_scaled_features))
    candidate_count = min(max(int(nearest_candidates) + 1, int(repeats) + 1), len(features))

    for group_position, group in enumerate(groups):
        complement = np.setdiff1d(all_columns, group.encoded_indices, assume_unique=True)
        if not len(complement):
            raise ValueError(f"feature group leaves no matching columns: {group.name}")
        matcher = NearestNeighbors(
            n_neighbors=candidate_count,
            algorithm="brute",
            metric="euclidean",
            n_jobs=max(1, int(cpu_threads)),
        )
        matcher.fit(clipped[:, complement])
        distances, candidates = matcher.kneighbors(clipped[selected][:, complement])
        group_rng = np.random.default_rng(_group_seed(random_seed, group.name))
        for query_local, pool_position in enumerate(selected):
            acceptable: list[tuple[int, int, float, float]] = []
            for rank, (candidate, distance) in enumerate(
                zip(candidates[query_local], distances[query_local], strict=True)
            ):
                candidate = int(candidate)
                if candidate == int(pool_position) or loci[candidate] == loci[pool_position]:
                    continue
                group_distance = float(
                    np.linalg.norm(
                        features[candidate, group.encoded_indices]
                        - features[pool_position, group.encoded_indices]
                    )
                )
                if group_distance <= float(minimum_group_distance):
                    continue
                acceptable.append((candidate, rank, float(distance), group_distance))

            if len(acceptable) < int(repeats):
                acceptable.extend(
                    _fallback_candidates(
                        features,
                        loci,
                        pool_position=int(pool_position),
                        group=group,
                        excluded={value[0] for value in acceptable},
                        minimum_group_distance=float(minimum_group_distance),
                        rng=group_rng,
                        required=int(repeats) - len(acceptable),
                    )
                )
            if len(acceptable) < int(repeats):
                raise RuntimeError(
                    f"could not find {repeats} valid donors for {group.name} query {pool_position}"
                )
            window = acceptable[: max(int(repeats), int(choice_window))]
            order = group_rng.permutation(len(window))[: int(repeats)]
            chosen = [window[int(position)] for position in order]
            for repeat, (candidate, rank, distance, group_distance) in enumerate(chosen):
                donors[query_local, group_position, repeat] = int(candidate)
                diagnostics.append(
                    {
                        "query_local_position": query_local,
                        "query_pool_position": int(pool_position),
                        "group": group.name,
                        "repeat": repeat,
                        "donor_pool_position": int(candidate),
                        "neighbor_rank": int(rank),
                        "complement_distance": float(distance),
                        "group_distance": float(group_distance),
                        "same_locus": False,
                        "used_test_labels": False,
                    }
                )

    _validate_donor_plan(donors, selected, loci, groups, features, minimum_group_distance)
    return DonorPlan(donor_indices=donors, diagnostics=pd.DataFrame(diagnostics))


def build_query_variants(
    query_features: np.ndarray,
    pool_features: np.ndarray,
    groups: tuple[FeatureGroup, ...],
    donor_indices: np.ndarray,
    specs: tuple[VariantSpec, ...],
) -> np.ndarray:
    queries = np.asarray(query_features, dtype=np.float32)
    pool = np.asarray(pool_features, dtype=np.float32)
    if queries.ndim != 2 or pool.ndim != 2 or queries.shape[1] != pool.shape[1]:
        raise ValueError("query and donor features must be aligned matrices")
    expected = (len(queries), len(groups))
    if donor_indices.ndim != 3 or donor_indices.shape[:2] != expected:
        raise ValueError("donor plan does not align with query rows and feature groups")
    output = np.repeat(queries[:, None, :], len(specs), axis=1)
    group_by_name = {group.name: (position, group) for position, group in enumerate(groups)}
    rows = np.arange(len(queries), dtype=np.int64)
    for spec in specs:
        if spec.kind == "baseline":
            continue
        for group_name in (spec.group_a, spec.group_b):
            if not group_name:
                continue
            group_position, group = group_by_name[group_name]
            donors = donor_indices[rows, group_position, int(spec.repeat)]
            output[:, spec.position, group.encoded_indices] = pool[donors][:, group.encoded_indices]
    if not np.isfinite(output).all():
        raise ValueError("query variants contain non-finite values")
    return output


def _fallback_candidates(
    features: np.ndarray,
    loci: np.ndarray,
    *,
    pool_position: int,
    group: FeatureGroup,
    excluded: set[int],
    minimum_group_distance: float,
    rng: np.random.Generator,
    required: int,
) -> list[tuple[int, int, float, float]]:
    output: list[tuple[int, int, float, float]] = []
    for candidate in rng.permutation(len(features)):
        candidate = int(candidate)
        if (
            candidate == pool_position
            or candidate in excluded
            or loci[candidate] == loci[pool_position]
        ):
            continue
        distance = float(
            np.linalg.norm(
                features[candidate, group.encoded_indices]
                - features[pool_position, group.encoded_indices]
            )
        )
        if distance <= minimum_group_distance:
            continue
        output.append((candidate, -1, float("nan"), distance))
        excluded.add(candidate)
        if len(output) >= required:
            break
    return output


def _validate_donor_plan(
    donors: np.ndarray,
    query_positions: np.ndarray,
    loci: np.ndarray,
    groups: tuple[FeatureGroup, ...],
    features: np.ndarray,
    minimum_group_distance: float,
) -> None:
    for query_local, pool_position in enumerate(query_positions):
        for group_position, group in enumerate(groups):
            row = donors[query_local, group_position]
            if len(np.unique(row)) != len(row):
                raise ValueError("matched donor repeats must use distinct rows")
            for donor in row:
                if donor == pool_position or loci[donor] == loci[pool_position]:
                    raise ValueError("matched donor leaked the query row or target locus")
                distance = np.linalg.norm(
                    features[donor, group.encoded_indices]
                    - features[pool_position, group.encoded_indices]
                )
                if distance <= minimum_group_distance:
                    raise ValueError("matched donor did not change the selected group")


def _group_seed(base: int, name: str) -> int:
    digest = hashlib.sha256(f"{int(base)}::{name}".encode()).hexdigest()
    return int(digest[:8], 16)
