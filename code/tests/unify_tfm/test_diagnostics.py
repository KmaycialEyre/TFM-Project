
from tfm_pe.paths import REPOSITORY_ROOT
import sys
from pathlib import Path

_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_SRC_DIR = _PROJECT_DIR / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

import unittest
import numpy as np
from unify_tfm.diagnostics.whyshift import decompose_distribution_shift, estimate_density_ratios
from unify_tfm.diagnostics.transfer_value import compute_transfer_value, negative_transfer_risk
from unify_tfm.diagnostics.jacobian import compute_jacobian_sensitivity


class TestDiagnostics(unittest.TestCase):
    def test_estimate_density_ratios(self):
        np.random.seed(42)
        X_s = np.random.randn(100, 3)
        X_t = np.random.randn(80, 3) + 1.0  # shifted
        ratios = estimate_density_ratios(X_s, X_t)
        self.assertEqual(len(ratios), 100)
        self.assertTrue(np.all(ratios > 0))

    def test_decompose_distribution_shift(self):
        np.random.seed(42)
        X_s = np.random.randn(100, 4)
        y_s = X_s[:, 0] * 2.0 + np.random.randn(100) * 0.1
        X_t = np.random.randn(50, 4) + 0.5
        y_t = X_t[:, 0] * 2.0 + 3.0 + np.random.randn(50) * 0.1  # Concept shift: +3.0

        predict_fn = lambda X: X[:, 0] * 2.0
        decomp = decompose_distribution_shift(X_s, y_s, X_t, y_t, predict_fn)
        self.assertTrue(np.isfinite(decomp.delta_covariate))
        self.assertTrue(np.isfinite(decomp.delta_concept))
        self.assertGreater(decomp.delta_concept, 0)

    def test_transfer_value(self):
        report_pos = compute_transfer_value(risk_target_only=1.5, risk_with_source=1.0, k_shots=4)
        self.assertTrue(report_pos.is_positive_transfer)
        self.assertAlmostEqual(report_pos.transfer_value, 0.5)

        report_neg = compute_transfer_value(risk_target_only=0.8, risk_with_source=1.2, k_shots=4)
        self.assertFalse(report_neg.is_positive_transfer)
        self.assertAlmostEqual(report_neg.transfer_value, -0.4)

    def test_jacobian_sensitivity(self):
        shot_y = np.array([1.0, 2.0, 3.0])
        predict_fn = lambda y: np.array([y[0] * 0.5 + y[1] * 0.5, y[2] * 1.0])
        report = compute_jacobian_sensitivity(predict_fn, shot_y)
        self.assertEqual(report.jacobian_matrix.shape, (2, 3))
        self.assertAlmostEqual(report.jacobian_matrix[0, 0], 0.5, places=3)
        self.assertAlmostEqual(report.jacobian_matrix[1, 2], 1.0, places=3)


if __name__ == "__main__":
    unittest.main()
