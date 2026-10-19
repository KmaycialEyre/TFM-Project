from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.application import (
    AppTask,
    leak_columns,
    load_sousa_16hbe_task,
    load_sousa_16hbe_task_v2,
    replay_task,
)
from unipe.dld1 import SealedDomainError, assert_no_sealed_cells
from unipe.diagnostics import feature_collisions
from unipe.features import assert_no_forbidden_model_features


def _toy_task() -> AppTask:
    features = pd.DataFrame({"pbs_length": [10, 13, 14, 16], "rtt_length": [30, 34, 36, 32]})
    return AppTask(
        task_id="toy",
        intended_edit="same_edit",
        joint_condition_shift=True,
        candidate_ids=["a", "b", "c", "d"],
        features=features,
        y_cheap=np.array([0.9, 0.2, 0.4, 0.1]),
        y_expensive=np.array([0.05, 0.40, 0.10, 0.02]),
        hit_threshold=0.30,
        threshold_rule="pre_registered_target_75th_percentile",
        notes="toy",
        qualified=True,
    )


class ApplicationLeakageTests(unittest.TestCase):
    def test_first_action_ignores_expensive_labels(self) -> None:
        task = _toy_task()
        shuffled = AppTask(
            task_id=task.task_id,
            intended_edit=task.intended_edit,
            joint_condition_shift=task.joint_condition_shift,
            candidate_ids=task.candidate_ids,
            features=task.features,
            y_cheap=task.y_cheap,
            y_expensive=np.array([0.40, 0.02, 0.05, 0.10]),
            hit_threshold=task.hit_threshold,
            threshold_rule=task.threshold_rule,
            notes=task.notes,
            qualified=task.qualified,
        )
        for strategy in ("cheap_topk", "oneshot", "bo_like", "conflict_aware", "target_only"):
            a = replay_task(task, strategies=(strategy,), rounds=1, batch_size=1, seeds=(42,))
            b = replay_task(shuffled, strategies=(strategy,), rounds=1, batch_size=1, seeds=(42,))
            self.assertEqual(a.iloc[0]["selected"], b.iloc[0]["selected"], strategy)

    def test_later_rounds_use_revealed_labels_only(self) -> None:
        task = _toy_task()
        table = replay_task(task, strategies=("bo_like",), rounds=3, batch_size=1, seeds=(0,))
        selected = table.iloc[0]["selected"].split(",")
        self.assertEqual(len(set(selected)), 3)

    def test_cheap_feature_leak_detected(self) -> None:
        self.assertIn("cheap_efficiency_prior", leak_columns(["pbs_length", "cheap_efficiency_prior"]))
        with self.assertRaises(ValueError):
            assert_no_forbidden_model_features(["pbs_length", "cheap_efficiency_prior"])

    def test_unique_row_ids(self) -> None:
        task = _toy_task()
        self.assertEqual(len(task.candidate_ids), len(set(task.candidate_ids)))

    def test_dld1_still_blocked(self) -> None:
        with self.assertRaises(SealedDomainError):
            assert_no_sealed_cells(pd.DataFrame({"cell": ["DLD1"]}))

    def test_target_only_first_action_ignores_cheap(self) -> None:
        task = _toy_task()
        cheap_shuffled = AppTask(
            task_id=task.task_id,
            intended_edit=task.intended_edit,
            joint_condition_shift=task.joint_condition_shift,
            candidate_ids=task.candidate_ids,
            features=task.features,
            y_cheap=np.array([0.1, 0.9, 0.8, 0.7]),
            y_expensive=task.y_expensive,
            hit_threshold=task.hit_threshold,
            threshold_rule=task.threshold_rule,
            notes=task.notes,
            qualified=task.qualified,
        )
        a = replay_task(task, strategies=("target_only",), rounds=1, batch_size=1, seeds=(42,))
        b = replay_task(cheap_shuffled, strategies=("target_only",), rounds=1, batch_size=1, seeds=(42,))
        self.assertEqual(a.iloc[0]["selected"], b.iloc[0]["selected"])
        cheap_a = replay_task(task, strategies=("cheap_topk",), rounds=1, batch_size=1, seeds=(42,))
        cheap_b = replay_task(cheap_shuffled, strategies=("cheap_topk",), rounds=1, batch_size=1, seeds=(42,))
        self.assertNotEqual(cheap_a.iloc[0]["selected"], cheap_b.iloc[0]["selected"])

    def test_sousa_v2_restores_pe6c_and_records_pairing(self) -> None:
        v1 = load_sousa_16hbe_task()
        v2 = load_sousa_16hbe_task_v2()
        c1 = feature_collisions(v1.features, list(v1.features.columns))
        c2 = feature_collisions(v2.features, list(v2.features.columns))
        self.assertEqual(c1["n_colliding_rows"], 8)
        self.assertEqual(c2["n_colliding_rows"], 0)
        self.assertEqual(c2["n_unique_feature_rows"], 16)
        self.assertIn("editor_pe6c", v2.features.columns)
        self.assertEqual(len(v2.pairing_audit), 16)
        self.assertTrue(any(row["rule"] == "exact_pair_keys" for row in v2.pairing_audit))
        self.assertTrue(any(row["rule"] == "nearest_feature_nn" for row in v2.pairing_audit))
        self.assertTrue(all("distance" in row and "n_ties" in row for row in v2.pairing_audit))


if __name__ == "__main__":
    unittest.main()
