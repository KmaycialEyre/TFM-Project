from __future__ import annotations

import numpy as np
import pytest
from stages.run_tfm_per_query import _assemble_context_arrays
from tfm.tabpfn3_batch import _validate_pair_batch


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
