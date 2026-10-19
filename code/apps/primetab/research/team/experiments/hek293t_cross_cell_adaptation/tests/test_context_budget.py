from __future__ import annotations

import numpy as np
import retrieval.policy_context as policy_module
from retrieval.policy_context import PolicyConfig, select_policy_context
from retrieval.random_context import select_random_context


def cpu_knn(source, queries, *, neighbors, device, query_batch_size=64):
    del device, query_batch_size
    distance = np.square(queries[:, None, :] - source[None, :, :]).sum(axis=2)
    indices = np.argsort(distance, axis=1, kind="stable")[:, :neighbors]
    values = np.take_along_axis(distance, indices, axis=1)
    return indices.astype(np.int32), values.astype(np.float32)


def test_random_budget_subtracts_all_shots() -> None:
    ordinary = select_random_context(
        source_rows=9000, shot_rows=64, context_budget=8023, random_state=1
    )
    hepg2 = select_random_context(
        source_rows=9000, shot_rows=12, context_budget=8023, random_state=1
    )
    assert len(ordinary.source_indices) == 7959
    assert len(hepg2.source_indices) == 8011
    assert len(ordinary.source_indices) + len(ordinary.shot_indices) == 8023
    assert len(hepg2.source_indices) + len(hepg2.shot_indices) == 8023


def test_policy_uses_shot_y_and_keeps_exact_budget(monkeypatch) -> None:
    monkeypatch.setattr(policy_module, "exact_gpu_knn", cpu_knn)
    rng = np.random.default_rng(5)
    source_x = rng.normal(size=(250, 6)).astype(np.float32)
    source_y = rng.uniform(size=250).astype(np.float32)
    query_x = rng.normal(size=(20, 6)).astype(np.float32)
    shot_x = rng.normal(size=(8, 6)).astype(np.float32)
    shot_y = rng.uniform(size=8).astype(np.float32)
    result = select_policy_context(
        source_x,
        source_y,
        query_x,
        shot_x,
        shot_y,
        PolicyConfig(
            context_budget=100,
            floor_fraction=0.2,
            query_fraction=0.7,
            label_weight=1.0,
            query_representatives=10,
            neighbor_oversample=4,
            source_label_bins=4,
            device="cuda:4",
        ),
    )
    result.validate(source_rows=250, shot_rows=8, context_budget=100)
    assert result.audit["shot_labels_used"] is True
    assert result.audit["test_labels_used"] is False


def test_policy_neighbor_cache_skips_recomputed_knn(monkeypatch, tmp_path) -> None:
    calls = 0

    def counted_knn(*args, **kwargs):
        nonlocal calls
        calls += 1
        return cpu_knn(*args, **kwargs)

    monkeypatch.setattr(policy_module, "exact_gpu_knn", counted_knn)
    rng = np.random.default_rng(17)
    inputs = {
        "source_x": rng.normal(size=(250, 5)).astype(np.float32),
        "source_y": rng.uniform(size=250).astype(np.float32),
        "query_x": rng.normal(size=(20, 5)).astype(np.float32),
        "shot_x": rng.normal(size=(8, 5)).astype(np.float32),
        "shot_y": rng.uniform(size=8).astype(np.float32),
    }
    config = PolicyConfig(
        context_budget=100,
        floor_fraction=0.2,
        query_fraction=0.7,
        label_weight=1.0,
        query_representatives=10,
        neighbor_oversample=4,
        source_label_bins=4,
        device="cuda:4",
    )
    first = select_policy_context(
        **inputs, config=config, cache_path=tmp_path / "neighbors.npz"
    )
    assert calls == 2
    second = select_policy_context(
        **inputs, config=config, cache_path=tmp_path / "neighbors.npz"
    )
    assert calls == 2
    np.testing.assert_array_equal(first.source_indices, second.source_indices)
