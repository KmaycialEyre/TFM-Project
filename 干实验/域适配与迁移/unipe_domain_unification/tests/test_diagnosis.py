from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.diagnosis import inventory, locus_table
from unipe.paths import CROSS_LIT_64


class DiagnosisTests(unittest.TestCase):
    def test_inventory_flags_missing_source_only(self) -> None:
        if not (CROSS_LIT_64 / 'analysis/predictions_seed_42.parquet').is_file():
            self.skipTest("64-shot analysis parquet not on this machine")
        inv = inventory()
        self.assertTrue(inv["missing_row_level_source_only"])
        self.assertFalse(inv["has_source_only_column"])
        self.assertEqual(inv["k_values"], [64])
        self.assertFalse(inv["source_pool_has_features"])

    def test_singleton_loci_are_not_rankable(self) -> None:
        frame = pd.DataFrame(
            {
                "target_locus_id": ["a", "b", "b", "c"],
                "y_true": [0.1, 0.2, 0.8, 0.3],
                "in_context_policy": [0.2, 0.1, 0.9, 0.4],
                "target_only": [0.15, 0.25, 0.7, 0.35],
            }
        )
        table = locus_table(frame)
        by_id = table.set_index("target_locus_id")
        self.assertFalse(bool(by_id.loc["a", "within_locus_rankable"]))
        self.assertTrue(bool(by_id.loc["b", "within_locus_rankable"]))
        self.assertTrue(np.isnan(by_id.loc["a", "delta_spearman"]))


if __name__ == "__main__":
    unittest.main()
