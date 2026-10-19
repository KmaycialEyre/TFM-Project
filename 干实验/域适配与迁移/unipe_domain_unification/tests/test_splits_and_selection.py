from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.dld1 import SealedDomainError
from unipe.features import assert_no_forbidden_model_features
from unipe.selection import select_context
from unipe.splits import grouped_nested_split
from unipe.synthetic import generate_mechanism_bundle


class SplitSelectionTests(unittest.TestCase):
    def test_nested_and_disjoint(self) -> None:
        bundle = generate_mechanism_bundle(mechanism="control", seed=1, n_target=80, n_groups=20)
        split = grouped_nested_split(
            bundle.target,
            group_col="target_locus_id",
            seed=42,
            max_k=8,
            k_grid=(0, 2, 4, 8),
        )
        split.validate()
        self.assertTrue(set(split.nested_k_groups[2]).issubset(split.nested_k_groups[4]))
        self.assertFalse(set(split.calib_groups) & set(split.test_groups))

    def test_dld1_cannot_enter_split(self) -> None:
        frame = pd.DataFrame(
            {
                "target_locus_id": ["a", "b"],
                "cell_line": ["HEK293T", "DLD1"],
                "editing_efficiency_fraction": [0.1, 0.2],
            }
        )
        with self.assertRaises(SealedDomainError):
            grouped_nested_split(frame, group_col="target_locus_id", seed=0, max_k=1, k_grid=(0, 1))

    def test_budget_and_forced_shots(self) -> None:
        source_x = np.random.default_rng(0).normal(size=(40, 3))
        source_y = np.linspace(0, 1, 40)
        shot_x = np.random.default_rng(1).normal(size=(4, 3))
        query_x = np.random.default_rng(2).normal(size=(6, 3))
        selected = select_context(
            source_x,
            source_y,
            shot_x,
            query_x,
            budget=12,
            method="policy_like",
            seed=3,
        )
        self.assertTrue(selected.includes_all_target_shots)
        self.assertEqual(len(selected.target_shot_index), 4)
        self.assertLessEqual(len(selected.source_index) + 4, 12)
        self.assertEqual(len(np.unique(selected.source_index)), len(selected.source_index))

    def test_source_study_forbidden(self) -> None:
        with self.assertRaises(ValueError):
            assert_no_forbidden_model_features(["pbs_length", "source_study"])

    def test_reproducible_selection(self) -> None:
        rng = np.random.default_rng(4)
        source_x = rng.normal(size=(30, 2))
        source_y = rng.normal(size=30)
        shot_x = rng.normal(size=(3, 2))
        query_x = rng.normal(size=(5, 2))
        a = select_context(source_x, source_y, shot_x, query_x, budget=10, method="random", seed=9)
        b = select_context(source_x, source_y, shot_x, query_x, budget=10, method="random", seed=9)
        np.testing.assert_array_equal(a.source_index, b.source_index)


if __name__ == "__main__":
    unittest.main()
