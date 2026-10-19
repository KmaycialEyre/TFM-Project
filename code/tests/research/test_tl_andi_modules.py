from __future__ import annotations

import numpy as np
from tfm_pe.modules.transfer_learning import (
    build_anchor_cost,
    estimate_bandwidths,
    greedy_anchor_indices,
    local_kernel_labels,
)


def test_kernel_distillation_preserves_isolated_self_labels():
    X = np.asarray([[0.0], [10.0], [20.0]])
    y = np.asarray([1.0, 3.0, 8.0])
    labels = local_kernel_labels(X, y, [1.0], batch_size=2)[1.0]
    assert np.allclose(labels, y)


def test_bandwidths_are_positive_and_ordered():
    X = np.arange(12, dtype=float).reshape(6, 2)
    bandwidths = estimate_bandwidths(X, [0.1, 0.5, 0.9], sample_size=None)
    assert np.all(bandwidths > 0)
    assert np.all(np.diff(bandwidths) >= 0)


def test_greedy_anchor_covers_two_query_clusters():
    X_query = np.asarray([[0.0], [10.0]])
    X_source = np.asarray([[0.0], [5.0], [10.0]])
    cost = build_anchor_cost(X_query, X_source, np.zeros(3), penalty=0.0)
    selected = greedy_anchor_indices(cost, budget=2)
    # With the paper's finite dummy cost the midpoint is the best first anchor;
    # either endpoint is an equally good second greedy choice.
    assert 1 in selected
    assert len(set(selected.tolist()) & {0, 2}) == 1
    assert np.mean(np.min(cost[:, selected], axis=1)) == 12.5


def test_discrepancy_penalty_changes_anchor_preference():
    X_query = np.asarray([[0.0]])
    X_source = np.asarray([[0.0], [1.0]])
    cost = build_anchor_cost(X_query, X_source, np.asarray([10.0, 0.0]), penalty=1.0)
    assert greedy_anchor_indices(cost, budget=1).tolist() == [1]
