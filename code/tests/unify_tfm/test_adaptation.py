
from tfm_pe.paths import REPOSITORY_ROOT
import sys
from pathlib import Path

_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_SRC_DIR = _PROJECT_DIR / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

import unittest
import numpy as np
from unify_tfm.adaptation.bfqc import (
    BalancedFloorQueryCoverConfig,
    select_balanced_floor_query_cover,
)
from unify_tfm.adaptation.domain_markers import (
    inject_discrete_domain_markers,
    inject_continuous_domain_shift,
)
from unify_tfm.adaptation.prior_regularized_attention import (
    regularize_few_shot_predictions,
)
from unify_tfm.adaptation.fallback_router import FallbackRouter


class TestAdaptation(unittest.TestCase):
    def test_bfqc_selection(self):
        np.random.seed(42)
        X_train = np.random.randn(50, 4)
        y_train = np.linspace(0, 10, 50)
        X_query = np.random.randn(10, 4)

        config = BalancedFloorQueryCoverConfig(budget=16, floor_fraction=0.5)
        selection = select_balanced_floor_query_cover(X_train, y_train, X_query, config)

        self.assertEqual(len(selection.indices), 16)
        self.assertEqual(len(np.unique(selection.indices)), 16)
        self.assertEqual(len(selection.floor_indices), 8)

    def test_domain_markers(self):
        X_src = np.ones((10, 3))
        X_shot = np.ones((5, 3)) * 2
        X_query = np.ones((2, 3)) * 3

        frame = inject_discrete_domain_markers(X_src, X_shot, X_query)
        self.assertEqual(frame.X_source.shape, (10, 4))
        self.assertTrue(np.all(frame.X_source[:, -1] == 0.0))
        self.assertTrue(np.all(frame.X_shot[:, -1] == 1.0))
        self.assertTrue(np.all(frame.X_query[:, -1] == 1.0))

        frame_cont = inject_continuous_domain_shift(X_src, X_shot, X_query)
        self.assertEqual(frame_cont.X_source.shape, (10, 4))
        self.assertTrue(np.all(frame_cont.X_source[:, -1] == 0.0))
        self.assertGreater(frame_cont.X_shot[0, -1], 0.0)

    def test_prior_regularized_attention(self):
        source_y = np.array([10.0, 10.0, 10.0])
        pred_in_context = np.array([20.0])

        reg_k1 = regularize_few_shot_predictions(pred_in_context, source_y, k_shots=1)
        self.assertLess(reg_k1[0], 18.0)

        reg_k20 = regularize_few_shot_predictions(pred_in_context, source_y, k_shots=20)
        self.assertAlmostEqual(reg_k20[0], 20.0, places=0)

    def test_prior_regularized_attention_zero_shot_variance_preserved(self):
        """Tier 5.1: 0-shot predictions must preserve ranking and prediction variance."""
        source_y = np.array([100.0, 100.0, 100.0])
        pred_in_context = np.array([5.0, 10.0, 15.0, 20.0])

        reg_k0 = regularize_few_shot_predictions(pred_in_context, source_y, k_shots=0)
        np.testing.assert_allclose(reg_k0, pred_in_context)
        self.assertGreater(float(np.std(reg_k0)), 1.0)

    def test_prior_regularized_attention_target_shot_anchoring(self):
        """Tier 5.2: k=1 shrinkage anchors to target shots when available to prevent scale bias."""
        source_y = np.array([100.0, 100.0, 100.0])
        pred_in_context = np.array([0.005, 0.006])
        target_y = np.array([0.005])

        reg_k1 = regularize_few_shot_predictions(pred_in_context, source_y, k_shots=1, target_y=target_y)
        self.assertLess(float(np.max(reg_k1)), 1.0)
        self.assertGreater(float(np.min(reg_k1)), 0.0)

    def test_fallback_router(self):
        router = FallbackRouter(min_shot_k=4)

        shot_y = np.array([1.0, 2.0, 3.0, 4.0])
        pred_src = np.array([5.0, 5.0, 5.0, 5.0])
        pred_tgt = np.array([1.1, 2.1, 2.9, 4.1])

        decision = router.route(shot_y, pred_src, pred_tgt)
        self.assertTrue(decision.is_fallback_triggered)
        self.assertEqual(decision.selected_mode, "target_only")


if __name__ == "__main__":
    unittest.main()
