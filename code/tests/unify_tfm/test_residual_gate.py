"""Tier 1 & Tier 2 Unit Tests for Dynamic Attention Gating & Residual Blending (Feature 9).

Tests:
- Transfer value estimation V_{s -> t} = 1 - Loss(unified) / Loss(target)
- Automatic fallback (g -> 0) under negative transfer
- Blending bounds: y_hat in [min(y_u, y_t), max(y_u, y_t)]
- Extreme few-shot safety (k < 4 defaults to unified prior)
- End-to-end predict() method
"""

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path
import sys
import unittest
import numpy as np
import torch

_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_SRC_DIR = _PROJECT_DIR / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from unify_tfm.adaptation.residual_gate import (
    DynamicAttentionGate,
    DynamicAttentionGateConfig,
    GatingDecision,
)


class TestDynamicAttentionGate(unittest.TestCase):
    """Unit tests for Dynamic Attention Gating and Residual Blending."""

    def setUp(self):
        self.gate = DynamicAttentionGate()

    def test_estimate_transfer_value_positive(self):
        """Tier 1.1: Verify transfer value is positive when unified model has lower loss."""
        y_true = np.array([1.0, 2.0, 3.0, 4.0])
        pred_unified = np.array([1.1, 2.1, 2.9, 4.1])  # MAE = 0.1
        pred_target = np.array([1.5, 2.8, 3.5, 4.9])   # MAE = 0.675

        v = self.gate.estimate_transfer_value(y_true, pred_unified, pred_target)
        self.assertGreater(v, 0.0)
        self.assertLessEqual(v, 1.0)

    def test_estimate_transfer_value_negative(self):
        """Tier 1.2: Verify transfer value is negative when unified model has higher loss."""
        y_true = np.array([1.0, 2.0, 3.0, 4.0])
        pred_unified = np.array([5.0, 6.0, 7.0, 8.0])  # MAE = 4.0
        pred_target = np.array([1.1, 2.1, 2.9, 4.1])   # MAE = 0.1

        v = self.gate.estimate_transfer_value(y_true, pred_unified, pred_target)
        self.assertLess(v, 0.0)

    def test_gate_extreme_few_shot_k_under_4(self):
        """Tier 1.3: Under extreme few-shot (k < 4), gate defaults safely to unified model (g = 1.0)."""
        y_shot = np.array([1.0, 2.0])
        pred_u = np.array([1.5, 2.5])
        pred_t = np.array([1.0, 2.0])

        dec = self.gate.compute_gate(y_shot, pred_u, pred_t)
        self.assertEqual(dec.gate_weight, 1.0)
        self.assertFalse(dec.is_fallback_active)

    def test_gate_fallback_on_severe_negative_transfer(self):
        """Tier 1.4: When V_{s -> t} < 0 (severe concept inversion), gate triggers fallback (g < 0.5)."""
        y_shot = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        # Severe concept inversion on unified model
        pred_unified = -y_shot + 15.0
        pred_target = y_shot + 0.05

        dec = self.gate.compute_gate(y_shot, pred_unified, pred_target)
        self.assertLess(dec.gate_weight, 0.5)
        self.assertTrue(dec.is_fallback_active)
        self.assertLess(dec.transfer_value, 0.0)

    def test_gate_high_confidence_positive_transfer(self):
        """Tier 1.5: When unified model is accurate and strongly correlated, gate assigns high weight."""
        y_shot = np.arange(8, dtype=float)
        pred_unified = y_shot + 0.05
        pred_target = y_shot + 1.5

        dec = self.gate.compute_gate(y_shot, pred_unified, pred_target)
        self.assertGreater(dec.gate_weight, 0.7)
        self.assertFalse(dec.is_fallback_active)

    def test_blending_bounds_convex_hull(self):
        """Tier 1.6: Blended predictions must strictly lie within [min, max] of the two components."""
        y_u = np.array([10.0, 20.0, 30.0])
        y_t = np.array([15.0, 10.0, 25.0])

        for g in [0.0, 0.25, 0.5, 0.75, 1.0]:
            blended = self.gate.blend(y_u, y_t, g)
            lower = np.minimum(y_u, y_t)
            upper = np.maximum(y_u, y_t)
            self.assertTrue(np.all(blended >= lower - 1e-6))
            self.assertTrue(np.all(blended <= upper + 1e-6))

    def test_predict_end_to_end_with_shots(self):
        """Tier 1.7: End-to-end predict() method blends based on shot validation performance."""
        y_shot = np.array([1.0, 2.0, 3.0, 4.0])
        pred_u_shot = y_shot + 0.1
        pred_t_shot = y_shot + 1.0

        X_test = np.random.randn(5, 3)
        pred_u_test = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        pred_t_test = np.array([0.0, 0.0, 0.0, 0.0, 0.0])

        blended = self.gate.predict(
            X_target_test=X_test,
            pred_unified=pred_u_test,
            pred_target_only=pred_t_test,
            y_shot=y_shot,
            pred_unified_shot=pred_u_shot,
            pred_target_shot=pred_t_shot,
        )
        self.assertEqual(len(blended), 5)
        self.assertTrue(np.all(np.isfinite(blended)))
        # Since unified was much better on shots, blended should be closer to pred_u_test
        self.assertGreater(blended[0], 0.5)

    def test_torch_tensor_inputs(self):
        """Tier 2.1: Verify method handles PyTorch tensor inputs seamlessly."""
        y_true = torch.tensor([1.0, 2.0, 3.0, 4.0])
        pred_u = torch.tensor([1.1, 2.1, 3.1, 4.1])
        pred_t = torch.tensor([1.5, 2.5, 3.5, 4.5])

        v = self.gate.estimate_transfer_value(y_true, pred_u, pred_t)
        self.assertIsInstance(v, float)
        self.assertGreater(v, 0.0)

        dec = self.gate.compute_gate(y_true, pred_u, pred_t)
        self.assertIsInstance(dec, GatingDecision)
        self.assertTrue(0.0 <= dec.gate_weight <= 1.0)

    def test_constant_predictions_handle_cleanly(self):
        """Tier 2.2: Constant predictions (zero variance) do not trigger NaN in Spearman."""
        y_shot = np.array([1.0, 1.0, 1.0, 1.0])
        pred_u = np.array([2.0, 2.0, 2.0, 2.0])
        pred_t = np.array([1.0, 1.0, 1.0, 1.0])

        dec = self.gate.compute_gate(y_shot, pred_u, pred_t)
        self.assertFalse(np.isnan(dec.gate_weight))
        self.assertFalse(np.isnan(dec.transfer_spearman))

    def test_empty_shot_boundary(self):
        """Tier 2.3: Empty shot array (k=0) safely defaults to unified model."""
        y_shot = np.empty(0)
        pred_u = np.empty(0)

        dec = self.gate.compute_gate(y_shot, pred_u)
        self.assertEqual(dec.gate_weight, 1.0)
        self.assertFalse(dec.is_fallback_active)


if __name__ == "__main__":
    unittest.main()
