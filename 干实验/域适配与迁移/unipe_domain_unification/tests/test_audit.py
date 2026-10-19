from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.audit import recompute_cross_literature_64, recompute_formal_v1
from unipe.synthetic import MECHANISMS, generate_mechanism_bundle


class AuditTests(unittest.TestCase):
    def test_cross_lit_matches_published(self) -> None:
        result = recompute_cross_literature_64()
        self.assertTrue(result["matches_report"]["target_only_spearman_0.7407"])
        self.assertTrue(result["matches_report"]["mixed_spearman_0.6785"])
        self.assertLess(result["V_mae"], 0.0)
        self.assertEqual(result["protocol"]["shared_locus_exclusion"], 0)

    def test_formal_v1_ranking_stable(self) -> None:
        result = recompute_formal_v1()
        self.assertLess(result["max_abs_diff_vs_published_ranking"], 1e-12)
        self.assertGreater(result["policy_minus_random"], 0.05)

    def test_synthetic_mechanisms_are_seeded(self) -> None:
        for mechanism in MECHANISMS:
            a = generate_mechanism_bundle(mechanism=mechanism, seed=12)
            b = generate_mechanism_bundle(mechanism=mechanism, seed=12)
            self.assertTrue(a.target["editing_efficiency_fraction"].equals(b.target["editing_efficiency_fraction"]))
            self.assertEqual(a.notes, b.notes)


if __name__ == "__main__":
    unittest.main()
