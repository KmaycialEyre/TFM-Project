from __future__ import annotations

import numpy as np

from localshot_policy import (
    LocalShotPolicyConfig,
    balanced_quantile_order,
    retrieval_quotas,
    select_local_context,
)


def test_retrieval_quota_arithmetic() -> None:
    config = LocalShotPolicyConfig()
    expected = {
        4: (249, 560, 187),
        8: (248, 558, 186),
        16: (246, 554, 184),
        32: (242, 544, 182),
        64: (234, 526, 176),
    }
    for k, parts in expected.items():
        quota = retrieval_quotas(k, config)
        assert (quota.source_floor, quota.source_query, quota.source_shot_xy) == parts
        assert quota.hela_shots + quota.source_total == 1000


def test_balanced_order_is_a_permutation() -> None:
    labels = np.linspace(0, 1, 101, dtype=np.float32)
    order = balanced_quantile_order(labels, bins=8, random_state=42)
    assert np.array_equal(np.sort(order), np.arange(len(labels)))
    assert np.array_equal(
        order,
        balanced_quantile_order(labels, bins=8, random_state=42),
    )


def test_local_context_excludes_target_and_is_unique() -> None:
    config = LocalShotPolicyConfig(
        context_budget=10,
        floor_fraction=0.25,
        query_fraction=0.75,
        hela_neighbor_depth=6,
        source_neighbor_depth=12,
    )
    # HeLa rows 0 and 1 belong to the forbidden query locus.
    query_hela = np.asarray([0, 1, 2, 3, 4, 5])
    query_source = np.asarray([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])
    shot_source = np.asarray(
        [
            [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22],
            [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23],
            [0, 1, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17],
            [0, 1, 9, 8, 11, 10, 13, 12, 15, 14, 17, 16],
            [20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31],
            [30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41],
        ],
        dtype=np.int64,
    )
    selected = select_local_context(
        k_shots=2,
        query_hela_neighbors=query_hela,
        query_source_neighbors=query_source,
        hela_shot_source_neighbors=shot_source,
        floor_order=np.arange(50, dtype=np.int64),
        forbidden_hela_indices=np.asarray([0, 1]),
        forbidden_source_indices=np.asarray([0, 1]),
        config=config,
    )
    assert selected.shot_indices.tolist() == [2, 3]
    assert not set(selected.source_indices).intersection({0, 1})
    assert len(selected.source_indices) == 8
    assert len(np.unique(selected.source_indices)) == 8
    assert len(selected.shot_indices) + len(selected.source_indices) == 10
