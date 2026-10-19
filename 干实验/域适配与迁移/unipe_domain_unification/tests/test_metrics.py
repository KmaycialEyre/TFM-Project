from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.aggregation import summarize_results
from unipe.metrics import UNDEFINED_CONSTANT, first_hit_budget, spearman_safe, transfer_value
import pandas as pd


class MetricTests(unittest.TestCase):
    def test_constant_is_undefined_not_zero(self) -> None:
        score = spearman_safe([1.0, 1.0, 1.0], [0.2, 0.9, 0.3])
        self.assertEqual(score.status, UNDEFINED_CONSTANT)
        self.assertTrue(np.isnan(score.value))

    def test_censor_keeps_failures(self) -> None:
        hit = first_hit_budget(np.array([0.01, 0.02, 0.03]), threshold=0.9, censor_plus_one=True)
        self.assertEqual(hit["hit"], 0.0)
        self.assertEqual(hit["censored"], 1.0)
        self.assertEqual(hit["reported"], 4.0)

    def test_transfer_value_sign(self) -> None:
        self.assertGreater(transfer_value(0.20, 0.10), 0.0)
        self.assertLess(transfer_value(0.10, 0.20), 0.0)

    def test_aggregation_keeps_nan(self) -> None:
        frame = pd.DataFrame(
            {
                "method": ["full", "full"],
                "spearman": [0.5, np.nan],
                "n_constant_groups": [0, 1],
            }
        )
        summary = summarize_results(frame, ["method"])
        self.assertEqual(int(summary.iloc[0]["spearman_nan_kept"]), 1)


if __name__ == "__main__":
    unittest.main()
