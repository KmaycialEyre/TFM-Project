from __future__ import annotations

import numpy as np
from feature_groups import FeatureGroup
from perturbation import build_query_variants, select_matched_donors, variant_specs
from upstream import locus_balanced_positions


def _groups() -> tuple[FeatureGroup, ...]:
    return tuple(
        FeatureGroup(
            name=name,
            description="",
            raw_features=(name,),
            encoded_indices=np.asarray(indices, dtype=np.int64),
            encoded_features=tuple(f"x{index}" for index in indices),
        )
        for name, indices in (("a", [0, 1]), ("b", [2, 3]), ("c", [4, 5]))
    )


def test_matched_donors_are_deterministic_distinct_and_label_free() -> None:
    rng = np.random.default_rng(9)
    features = rng.normal(size=(40, 6)).astype(np.float32)
    loci = np.asarray([f"locus_{position // 2}" for position in range(40)])
    queries = np.asarray([0, 7, 18, 31], dtype=np.int64)
    kwargs = {
        "repeats": 2,
        "nearest_candidates": 20,
        "choice_window": 8,
        "clip_scaled_features": 8.0,
        "minimum_group_distance": 1e-7,
        "random_seed": 42,
        "cpu_threads": 1,
    }
    first = select_matched_donors(features, loci, queries, _groups(), **kwargs)
    second = select_matched_donors(features, loci, queries, _groups(), **kwargs)
    np.testing.assert_array_equal(first.donor_indices, second.donor_indices)
    assert not first.diagnostics["used_test_labels"].any()
    for query_local, query_position in enumerate(queries):
        for donors in first.donor_indices[query_local]:
            assert len(set(map(int, donors))) == 2
            assert all(loci[int(donor)] != loci[int(query_position)] for donor in donors)


def test_query_variants_replace_only_requested_columns() -> None:
    groups = _groups()
    specs = variant_specs(groups, repeats=1)
    query = np.zeros((2, 6), dtype=np.float32)
    pool = np.arange(8 * 6, dtype=np.float32).reshape(8, 6)
    donors = np.asarray(
        [
            [[1], [2], [3]],
            [[4], [5], [6]],
        ],
        dtype=np.int32,
    )
    variants = build_query_variants(query, pool, groups, donors, specs)
    assert variants.shape == (2, 7, 6)
    single_a = next(spec for spec in specs if spec.kind == "single" and spec.group_a == "a")
    np.testing.assert_array_equal(variants[0, single_a.position, :2], pool[1, :2])
    np.testing.assert_array_equal(variants[0, single_a.position, 2:], 0.0)
    pair_ab = next(
        spec
        for spec in specs
        if spec.kind == "pair" and spec.group_a == "a" and spec.group_b == "b"
    )
    np.testing.assert_array_equal(variants[0, pair_ab.position, :2], pool[1, :2])
    np.testing.assert_array_equal(variants[0, pair_ab.position, 2:4], pool[2, 2:4])
    np.testing.assert_array_equal(variants[0, pair_ab.position, 4:], 0.0)


def test_locus_balanced_positions_are_unique_and_reproducible() -> None:
    loci = np.asarray(["a", "a", "b", "c", "c", "d", "e"])
    first = locus_balanced_positions(loci, count=4, random_seed=7)
    second = locus_balanced_positions(loci, count=4, random_seed=7)
    np.testing.assert_array_equal(first, second)
    assert len(set(loci[first])) == 4
