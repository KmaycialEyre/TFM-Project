from __future__ import annotations

import numpy as np
import pytest
from stages.run_tfm_per_query import (
    _assemble_context_arrays,
    _balanced_device_assignments,
)
from tfm.tabpfn3_batch import (
    _independent_batch_svd_step,
    _transform_regression_borders,
    _validate_context_query_batch,
    _validate_pair_batch,
)


def test_regression_border_transform_reverses_descending_output() -> None:
    calls = []

    def transform(values, **kwargs):
        calls.append((values.copy(), kwargs))
        return np.asarray([False, True]), True, np.asarray([3.0, 2.0, 1.0])

    mask, borders = _transform_regression_borders(
        np.asarray([1.0, 2.0, 3.0]),
        target_transform=object(),
        repair_nan_borders_after_transform=True,
        transform_borders=transform,
    )

    np.testing.assert_array_equal(mask, [False, True])
    np.testing.assert_array_equal(borders, [1.0, 2.0, 3.0])
    assert calls[0][1]["repair_nan_borders_after_transform"] is True


def test_pair_batch_contract_accepts_distinct_contexts() -> None:
    first = np.zeros((8023, 3), dtype=np.float32)
    second = np.ones((8023, 3), dtype=np.float32)
    contexts, labels, queries, seeds = _validate_pair_batch(
        [first, second],
        [np.zeros(8023), np.ones(8023)],
        np.asarray([[1, 2, 3], [4, 5, 6]], dtype=np.float32),
        context_budget=8023,
        default_seed=17,
        model_seeds=None,
    )
    assert len(contexts) == len(labels) == len(queries) == 2
    assert seeds == [17, 17]
    assert not np.shares_memory(contexts[0], contexts[1])


def test_pair_batch_contract_rejects_shared_or_misaligned_shapes() -> None:
    context = np.zeros((8023, 3), dtype=np.float32)
    with pytest.raises(ValueError, match="one query row"):
        _validate_pair_batch(
            [context, context],
            [np.zeros(8023), np.zeros(8023)],
            np.zeros((1, 3), dtype=np.float32),
            context_budget=8023,
            default_seed=1,
            model_seeds=None,
        )
    with pytest.raises(ValueError, match="must have shape"):
        _validate_pair_batch(
            [context[:-1]],
            [np.zeros(8022)],
            np.zeros((1, 3), dtype=np.float32),
            context_budget=8023,
            default_seed=1,
            model_seeds=None,
        )


def test_context_assembly_uses_stable_row_id_order() -> None:
    contexts, labels = _assemble_context_arrays(
        np.asarray([[10.0], [20.0], [30.0]], dtype=np.float32),
        np.asarray([0.1, 0.2, 0.3], dtype=np.float32),
        np.asarray(["b", "a", "d"]),
        np.asarray([[40.0]], dtype=np.float32),
        np.asarray([0.4], dtype=np.float32),
        np.asarray(["c"]),
        np.asarray([[0, 1, 2]], dtype=np.int32),
    )
    np.testing.assert_array_equal(contexts[0].reshape(-1), [20.0, 10.0, 40.0, 30.0])
    np.testing.assert_allclose(labels[0], [0.2, 0.1, 0.4, 0.3])


def test_pair_batch_contract_supports_low_context_baseline() -> None:
    contexts, labels, queries, seeds = _validate_pair_batch(
        [np.zeros((1000, 2), dtype=np.float32)],
        [np.zeros(1000, dtype=np.float32)],
        np.ones((1, 2), dtype=np.float32),
        context_budget=1000,
        default_seed=42,
        model_seeds=None,
    )
    assert contexts[0].shape == (1000, 2)
    assert labels[0].shape == (1000,)
    assert queries.shape == (1, 2)
    assert seeds == [42]


def test_query_set_batch_contract_keeps_query_axis() -> None:
    contexts, labels, queries, seeds = _validate_context_query_batch(
        [np.zeros((1000, 3), dtype=np.float32), np.ones((1000, 3), dtype=np.float32)],
        [np.zeros(1000, dtype=np.float32), np.ones(1000, dtype=np.float32)],
        np.arange(2 * 7 * 3, dtype=np.float32).reshape(2, 7, 3),
        context_budget=1000,
        default_seed=42,
        model_seeds=None,
    )
    assert len(contexts) == len(labels) == 2
    assert queries.shape == (2, 7, 3)
    assert seeds == [42, 42]


def test_query_set_batch_contract_rejects_empty_query_axis() -> None:
    with pytest.raises(ValueError, match="non-empty queries"):
        _validate_context_query_batch(
            [np.zeros((1000, 3), dtype=np.float32)],
            [np.zeros(1000, dtype=np.float32)],
            np.zeros((1, 0, 3), dtype=np.float32),
            context_budget=1000,
            default_seed=42,
            model_seeds=None,
        )


def test_device_assignments_balance_query_rows() -> None:
    tasks = [("cell", seed) for seed in range(9)]
    query_rows = {task: 70 if task[1] == 8 else 3000 for task in tasks}
    assignments = _balanced_device_assignments(
        tasks,
        query_rows=query_rows,
        device_count=4,
    )
    flattened = [task for lane in assignments for task in lane]
    loads = [sum(query_rows[task] for task in lane) for lane in assignments]
    assert sorted(flattened) == sorted(tasks)
    assert max(loads) - min(loads) == 70


def test_batched_svd_keeps_dataset_decompositions_independent() -> None:
    import torch
    from tabpfn.preprocessing.torch.steps import TorchAddSVDFeaturesStep

    generator = torch.Generator().manual_seed(7)
    values = torch.randn(12, 3, 5, generator=generator)
    step = TorchAddSVDFeaturesStep("svd_quarter_components")
    batched = _independent_batch_svd_step(
        step,
        values,
        column_indices=list(range(5)),
        num_train_rows=10,
    ).added_columns
    assert batched is not None
    scalar = []
    for position in range(values.shape[1]):
        result = TorchAddSVDFeaturesStep("svd_quarter_components").fit_transform(
            values[:, position : position + 1],
            column_indices=list(range(5)),
            num_train_rows=10,
        )
        assert result.added_columns is not None
        scalar.append(result.added_columns)
    expected = torch.cat(scalar, dim=1)
    torch.testing.assert_close(batched, expected, atol=1e-5, rtol=1e-5)
