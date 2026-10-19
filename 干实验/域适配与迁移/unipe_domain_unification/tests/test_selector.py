from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.selector import grouped_shot_risks, select_by_shot_cv


class SelectorTests(unittest.TestCase):
    def test_too_few_shots_uncertain(self) -> None:
        x = np.array([[0.0], [1.0]])
        y = np.array([0.2, 0.8])
        pred = np.array([0.1, 0.9])
        decision = select_by_shot_cv(
            shot_x=x[:1],
            shot_y=y[:1],
            shot_pred_source=pred[:1],
            seed=0,
        )
        self.assertEqual(decision.status, "uncertain")
        self.assertEqual(decision.name, "uncertain")

    def test_risk_scale_normalized(self) -> None:
        rng = np.random.default_rng(1)
        x = rng.normal(size=(12, 3))
        y = np.linspace(0.1, 0.9, 12)
        pred = y + 0.05 * rng.normal(size=12)
        a = grouped_shot_risks(shot_x=x, shot_y=y, shot_pred_source=pred, seed=0, backend="ridge")
        b = grouped_shot_risks(shot_x=x, shot_y=y * 100, shot_pred_source=pred * 100, seed=0, backend="ridge")
        self.assertEqual(a["status"], "ok")
        for name in a["risks"]:
            if np.isfinite(a["risks"][name]) and np.isfinite(b["risks"][name]):
                self.assertAlmostEqual(a["risks"][name], b["risks"][name], places=5)

    def test_picks_target_on_nonaffine_conflict(self) -> None:
        rng = np.random.default_rng(2)
        x = np.linspace(0, 1, 16).reshape(-1, 1)
        y = np.linspace(0.1, 0.9, 16)
        # Permutation is not an affine map, so affine_source should not rescue.
        pred = rng.permutation(y)
        decision = select_by_shot_cv(
            shot_x=x,
            shot_y=y,
            shot_pred_source=pred,
            backend="ridge",
            seed=0,
            min_gap=0.0,
        )
        self.assertIn(decision.name, {"target", "fixed_blend", "uncertain"})
        self.assertNotIn(decision.name, {"source", "affine_source"})


if __name__ == "__main__":
    unittest.main()
