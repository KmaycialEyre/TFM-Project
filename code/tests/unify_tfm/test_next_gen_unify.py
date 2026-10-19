
from tfm_pe.paths import REPOSITORY_ROOT
import sys
from pathlib import Path

_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_SRC_DIR = _PROJECT_DIR / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

import unittest
import numpy as np

from unify_tfm.adaptation.ot_alignment import (
    compute_sinkhorn_transport,
    OptimalTransportContextSelector,
)
from unify_tfm.adaptation.soft_prompting import (
    inject_soft_domain_prompt,
    SoftPromptConfig,
)
from unify_tfm.adaptation.attention_gate import (
    DynamicAttentionGate,
    DynamicAttentionGateConfig,
)


class TestNextGenUnify(unittest.TestCase):
    def test_sinkhorn_transport(self):
        np.random.seed(42)
        X_s = np.random.randn(30, 4)
        X_t = np.random.randn(10, 4) + 1.0

        res = compute_sinkhorn_transport(X_s, X_t, epsilon=0.2, max_iter=100)
        self.assertTrue(res.converged)
        self.assertEqual(res.transport_plan.shape, (30, 10))
        self.assertAlmostEqual(np.sum(res.transport_plan), 1.0, places=4)
        self.assertGreater(res.wasserstein_distance, 0.0)
        self.assertEqual(len(res.source_transport_costs), 30)

    def test_ot_context_selector(self):
        np.random.seed(42)
        X_s = np.random.randn(50, 4)
        X_t = np.random.randn(10, 4)

        selector = OptimalTransportContextSelector(budget=16)
        sel = selector.select(X_s, X_t)
        self.assertEqual(len(sel.indices), 16)
        self.assertEqual(len(np.unique(sel.indices)), 16)

    def test_soft_prompting_identical_distribution(self):
        np.random.seed(42)
        X_s = np.random.randn(40, 5)
        X_shot = np.random.randn(4, 5)
        X_query = np.random.randn(10, 5)

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query)
        self.assertEqual(frame.X_source.shape, (40, 6))
        self.assertEqual(frame.X_shot.shape, (4, 6))
        self.assertEqual(frame.X_query.shape, (10, 6))
        self.assertTrue(np.all(np.isfinite(frame.X_source)))
        self.assertTrue(np.all(np.isfinite(frame.X_shot)))
        self.assertTrue(np.all(np.isfinite(frame.X_query)))

    def test_dynamic_attention_gate(self):
        gate = DynamicAttentionGate()

        # Case 1: k < 4 (extreme few-shot) -> gate defaults to 1.0 (unified model)
        dec_k2 = gate.compute_gate(
            y_shot=np.array([1.0, 2.0]),
            pred_unified_on_shot=np.array([1.1, 1.9]),
        )
        self.assertEqual(dec_k2.gate_weight, 1.0)
        self.assertFalse(dec_k2.is_fallback_active)

        # Case 2: k = 8, unified model has high transfer rank and low risk -> high gate weight
        y_shot = np.arange(8, dtype=float)
        pred_unified = y_shot + 0.1
        pred_target = y_shot + 1.0  # target-only is worse
        dec_good = gate.compute_gate(y_shot, pred_unified, pred_target)
        self.assertGreater(dec_good.gate_weight, 0.7)

        # Case 3: Severe concept shift (unified model inverts/fails, target-only is much better)
        pred_unified_bad = -y_shot + 10.0
        pred_target_good = y_shot + 0.05
        dec_bad = gate.compute_gate(y_shot, pred_unified_bad, pred_target_good)
        self.assertLess(dec_bad.gate_weight, 0.5)
        self.assertTrue(dec_bad.is_fallback_active)


if __name__ == "__main__":
    unittest.main()
