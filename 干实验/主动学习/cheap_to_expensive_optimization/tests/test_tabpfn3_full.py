"""Check actual label-access boundaries and replay context composition without a GPU."""

from tfm_pe.paths import REPOSITORY_ROOT

import dataclasses
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/主动学习/cheap_to_expensive_optimization')))
from replay import OptimizationReplay
from run_tabpfn3_full import AuditedStrategy, one_replay

from data import generate_synthetic_pool


class RecordingSurrogate:
    def __init__(self):
        self.audit = []

    def fit(self, x, y, domain_indicators):
        assert np.isfinite(y).all()
        self.audit.append(
            {
                "cheap_rows": int((domain_indicators == 0).sum()),
                "target_rows": int((domain_indicators == 1).sum()),
            }
        )
        self.mean = float(np.mean(y))

    def predict(self, x):
        return self.mean + x[:, 0] / 10, np.ones(len(x))


def test_target_labels_and_threshold_are_masked_for_strategy():
    pool = generate_synthetic_pool(n_candidates=40)

    class Probe:
        name = "probe"

        def select_batch(self, view, remaining, batch_size, round_idx, history, surrogate):
            assert np.isnan(view.y_expensive).all()
            assert np.isnan(view.hit_threshold)
            np.testing.assert_array_equal(
                history["revealed_y"], pool.y_expensive[history["selected_indices"]]
            )
            return list(remaining[:batch_size])

    history = OptimizationReplay(pool).run(AuditedStrategy(Probe()), RecordingSurrogate())
    np.testing.assert_array_equal(history.revealed_y, pool.y_expensive[:16])


def test_source_and_target_context_sizes_and_no_repeated_selections():
    pool = generate_synthetic_pool(n_candidates=40)
    for name in [
        "unipe_in_context_bo",
        "unipe_no_cheap_bo",
        "random",
        "rule_heuristic",
        "naive_cheap_topk",
    ]:
        result = one_replay(pool, name, 42, RecordingSurrogate())
        assert len(set(result["history"]["selected_indices"])) == 16
        for i, row in enumerate(result["round_audit"]):
            assert len(row["previous_indices"]) == 4 * i
            assert set(row["previous_indices"]).isdisjoint(row["selected_indices"])


def test_first_selection_independent_of_all_hidden_target_labels():
    pool = generate_synthetic_pool(n_candidates=40)
    changed = dataclasses.replace(
        pool, y_expensive=pool.y_expensive[::-1].copy(), hit_threshold=9999
    )
    for name in [
        "unipe_in_context_bo",
        "unipe_no_cheap_bo",
        "random",
        "rule_heuristic",
        "naive_cheap_topk",
    ]:
        first = one_replay(pool, name, 42, RecordingSurrogate())
        second = one_replay(changed, name, 42, RecordingSurrogate())
        assert first["history"]["selected_indices"][:4] == second["history"]["selected_indices"][:4]
