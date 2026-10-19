from __future__ import annotations

import numpy as np
import retrieval.policy_context_per_query as per_query_module
from retrieval.policy_context import PolicyConfig
from retrieval.policy_context_per_query import PolicyContextPerQueryIndex


def cpu_knn(source, queries, *, neighbors, device, query_batch_size=64):
    del device, query_batch_size
    distance = np.square(queries[:, None, :] - source[None, :, :]).sum(axis=2)
    indices = np.argsort(distance, axis=1, kind="stable")[:, :neighbors]
    values = np.take_along_axis(distance, indices, axis=1)
    return indices.astype(np.int32), values.astype(np.float32)


def _inputs():
    rng = np.random.default_rng(991)
    source_x = rng.normal(size=(280, 7)).astype(np.float32)
    source_y = rng.uniform(size=280).astype(np.float32)
    shot_x = rng.normal(size=(8, 7)).astype(np.float32)
    shot_y = rng.uniform(size=8).astype(np.float32)
    query_x = np.stack(
        [
            np.full(7, -2.5, dtype=np.float32),
            np.full(7, 2.5, dtype=np.float32),
            rng.normal(size=7).astype(np.float32),
        ]
    )
    return source_x, source_y, shot_x, shot_y, query_x


def test_each_query_gets_an_exact_independent_context(monkeypatch) -> None:
    monkeypatch.setattr(per_query_module, "exact_gpu_knn", cpu_knn)
    source_x, source_y, shot_x, shot_y, query_x = _inputs()
    index = PolicyContextPerQueryIndex.build(
        source_x,
        source_y,
        shot_x,
        shot_y,
        PolicyConfig(
            context_budget=100,
            floor_fraction=0.2,
            query_fraction=0.7,
            label_weight=0.5,
            query_representatives=192,
            neighbor_oversample=4,
            source_label_bins=4,
            random_state=7,
            device="cuda:4",
        ),
    )
    selected = index.select(query_x)
    selected.validate(
        query_rows=3,
        source_rows=len(source_x),
        shot_rows=len(shot_x),
        context_budget=100,
    )
    assert selected.source_indices.shape == (3, 92)
    assert not np.array_equal(selected.source_indices[0], selected.source_indices[1])
    assert selected.audit["query_context_mode"] == "independent_per_query"
    assert selected.audit["context_shared_across_queries"] is False
    assert selected.audit["query_representatives_per_context"] == 1
    assert selected.audit["test_labels_used"] is False
    assert selected.audit["shot_labels_used"] is True


def test_query_batching_does_not_change_selected_rows(monkeypatch) -> None:
    monkeypatch.setattr(per_query_module, "exact_gpu_knn", cpu_knn)
    source_x, source_y, shot_x, shot_y, query_x = _inputs()
    index = PolicyContextPerQueryIndex.build(
        source_x,
        source_y,
        shot_x,
        shot_y,
        PolicyConfig(
            context_budget=100,
            floor_fraction=0.2,
            query_fraction=0.7,
            label_weight=1.0,
            query_representatives=256,
            neighbor_oversample=4,
            source_label_bins=4,
            random_state=9,
            device="cuda:4",
        ),
    )
    together = index.select(query_x).source_indices
    separately = np.concatenate(
        [index.select(query_x[row : row + 1]).source_indices for row in range(len(query_x))],
        axis=0,
    )
    np.testing.assert_array_equal(together, separately)


def test_static_shot_index_cache_is_reused(monkeypatch, tmp_path) -> None:
    calls = 0

    def counted_knn(*args, **kwargs):
        nonlocal calls
        calls += 1
        return cpu_knn(*args, **kwargs)

    monkeypatch.setattr(per_query_module, "exact_gpu_knn", counted_knn)
    source_x, source_y, shot_x, shot_y, _query_x = _inputs()
    config = PolicyConfig(
        context_budget=100,
        floor_fraction=0.2,
        query_fraction=0.7,
        label_weight=1.0,
        query_representatives=256,
        neighbor_oversample=4,
        source_label_bins=4,
        random_state=9,
        device="cuda:4",
    )
    first = PolicyContextPerQueryIndex.build(
        source_x,
        source_y,
        shot_x,
        shot_y,
        config,
        cache_path=tmp_path / "static.npz",
    )
    assert calls == 1
    second = PolicyContextPerQueryIndex.build(
        source_x,
        source_y,
        shot_x,
        shot_y,
        config,
        cache_path=tmp_path / "static.npz",
    )
    assert calls == 1
    np.testing.assert_array_equal(first.floor_indices, second.floor_indices)
    np.testing.assert_array_equal(first.shot_neighbors, second.shot_neighbors)


def test_query_selection_can_reuse_a_resident_neighbor_index(monkeypatch) -> None:
    monkeypatch.setattr(per_query_module, "exact_gpu_knn", cpu_knn)
    source_x, source_y, shot_x, shot_y, query_x = _inputs()
    index = PolicyContextPerQueryIndex.build(
        source_x,
        source_y,
        shot_x,
        shot_y,
        PolicyConfig(
            context_budget=100,
            floor_fraction=0.2,
            query_fraction=0.7,
            label_weight=1.0,
            query_representatives=256,
            neighbor_oversample=4,
            source_label_bins=4,
            random_state=9,
            device="cuda:4",
        ),
    )

    class FakeResidentIndex:
        rows = len(source_x)
        features = source_x.shape[1]
        device = "cuda:4"

        def query(self, queries, *, neighbors, query_batch_size):
            return cpu_knn(
                source_x,
                queries,
                neighbors=neighbors,
                device="cuda:4",
                query_batch_size=query_batch_size,
            )

    def unexpected_allocation(*_args, **_kwargs):
        raise AssertionError("the source matrix should already be resident")

    monkeypatch.setattr(per_query_module, "exact_gpu_knn", unexpected_allocation)
    selected = index.select(query_x, neighbor_index=FakeResidentIndex())
    assert selected.source_indices.shape == (3, 92)
