"""Tier 1 & Tier 2 Opaque-Box Tests for Optimal Transport Manifold Alignment (Feature 7).

Interface: unify_tfm.adaptation.ot_alignment
- compute_sinkhorn_transport(X_source, X_target, epsilon, max_iter, tol)
- OptimalTransportContextSelector(budget, epsilon).select(X_source, X_target)
"""

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path
import sys

_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_SRC_DIR = _PROJECT_DIR / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

import unittest
import numpy as np

from unify_tfm.adaptation.ot_alignment import (
    compute_sinkhorn_transport,
    OptimalTransportContextSelector,
    SinkhornTransportResult,
    OTContextSelection,
)


class TestOptimalTransportAlignment(unittest.TestCase):
    """Tier 1 & Tier 2 tests for OT manifold alignment and Sinkhorn context selection."""

    # -------------------------------------------------------------------------
    # Tier 1: Feature Coverage (>=5 tests)
    # -------------------------------------------------------------------------

    def test_sinkhorn_transport_convergence_and_plan_shapes(self):
        """Tier 1.1: Verify Sinkhorn-Knopp algorithm converges and returns valid plan shape."""
        rng = np.random.default_rng(42)
        X_s = rng.normal(0.0, 1.0, size=(40, 6)).astype(np.float32)
        X_t = rng.normal(0.5, 1.0, size=(15, 6)).astype(np.float32)

        result = compute_sinkhorn_transport(X_s, X_t, epsilon=0.2, max_iter=150)
        self.assertIsInstance(result, SinkhornTransportResult)
        self.assertTrue(result.converged, "Sinkhorn failed to converge on standard normal inputs")
        self.assertEqual(result.transport_plan.shape, (40, 15))
        self.assertEqual(result.cost_matrix.shape, (40, 15))
        self.assertAlmostEqual(float(np.sum(result.transport_plan)), 1.0, places=5)
        self.assertGreater(result.wasserstein_distance, 0.0)
        self.assertEqual(len(result.source_transport_costs), 40)

    def test_sinkhorn_transport_plan_marginals_conservation(self):
        """Tier 1.2: Verify row marginals sum to 1/N_s and col marginals to 1/N_t."""
        rng = np.random.default_rng(101)
        n_s, n_t = 25, 10
        X_s = rng.normal(0.0, 1.0, size=(n_s, 4))
        X_t = rng.normal(1.0, 1.0, size=(n_t, 4))

        result = compute_sinkhorn_transport(X_s, X_t, epsilon=0.1, max_iter=200)
        row_sums = np.sum(result.transport_plan, axis=1)
        col_sums = np.sum(result.transport_plan, axis=0)

        # Uniform marginals
        expected_row = 1.0 / n_s
        expected_col = 1.0 / n_t
        np.testing.assert_allclose(row_sums, expected_row, rtol=1e-2, atol=1e-3)
        np.testing.assert_allclose(col_sums, expected_col, rtol=1e-2, atol=1e-3)

    def test_wasserstein_distance_increases_with_distribution_shift(self):
        """Tier 1.3: Verify Wasserstein distance strictly increases as target mean shifts away."""
        rng = np.random.default_rng(202)
        X_s = rng.normal(0.0, 1.0, size=(50, 4))

        shifts = [0.0, 1.5, 4.0, 8.0]
        w_dists = []
        for shift in shifts:
            X_t = rng.normal(shift, 1.0, size=(20, 4))
            res = compute_sinkhorn_transport(X_s, X_t, epsilon=0.2)
            w_dists.append(res.wasserstein_distance)

        for i in range(len(w_dists) - 1):
            self.assertLess(
                w_dists[i],
                w_dists[i + 1],
                f"Wasserstein distance did not increase: {w_dists[i]} >= {w_dists[i+1]}",
            )

    def test_ot_context_selector_respects_budget_and_uniqueness(self):
        """Tier 1.4: Verify selector extracts exactly budget unique source indices."""
        rng = np.random.default_rng(303)
        X_s = rng.normal(0.0, 1.0, size=(60, 5))
        X_t = rng.normal(0.2, 1.0, size=(12, 5))

        budget = 16
        selector = OptimalTransportContextSelector(budget=budget, epsilon=0.2)
        selection = selector.select(X_s, X_t)

        self.assertIsInstance(selection, OTContextSelection)
        self.assertEqual(len(selection.indices), budget)
        self.assertEqual(len(np.unique(selection.indices)), budget)
        self.assertEqual(len(selection.transport_costs), budget)
        self.assertTrue(np.all(selection.indices >= 0))
        self.assertTrue(np.all(selection.indices < 60))

    def test_ot_context_selector_prioritizes_geometrically_close_samples(self):
        """Tier 1.5: Verify selector prefers source points overlapping target over far outliers."""
        # 20 points near target mean=5.0, 30 points near mean=0.0
        X_near = np.random.normal(5.0, 0.2, size=(20, 3))
        X_far = np.random.normal(0.0, 0.2, size=(30, 3))
        X_s = np.vstack([X_far, X_near])  # indices 0..29 are far, 30..49 are near
        X_t = np.random.normal(5.0, 0.2, size=(10, 3))

        selector = OptimalTransportContextSelector(budget=15, epsilon=0.2)
        selection = selector.select(X_s, X_t)

        # All 15 chosen indices should come from the near cluster (indices >= 30)
        near_chosen_count = np.sum(selection.indices >= 30)
        self.assertGreaterEqual(
            near_chosen_count,
            12,
            f"Expected predominantly near samples selected, got {near_chosen_count}/15",
        )

    # -------------------------------------------------------------------------
    # Tier 2: Boundary & Corner Cases (>=5 tests)
    # -------------------------------------------------------------------------

    def test_empty_input_raises_value_error(self):
        """Tier 2.1: Verify empty source or target array raises ValueError."""
        empty = np.empty((0, 4))
        valid = np.ones((10, 4))

        with self.assertRaises(ValueError):
            compute_sinkhorn_transport(empty, valid)
        with self.assertRaises(ValueError):
            compute_sinkhorn_transport(valid, empty)

    def test_single_sample_inputs_n1(self):
        """Tier 2.2: Verify N_s=1 or N_t=1 boundary handles transport calculation cleanly."""
        X_s = np.array([[1.0, 2.0, 3.0]])
        X_t = np.array([[1.5, 2.5, 3.5]])

        res = compute_sinkhorn_transport(X_s, X_t, epsilon=0.2)
        self.assertEqual(res.transport_plan.shape, (1, 1))
        self.assertAlmostEqual(float(res.transport_plan[0, 0]), 1.0, places=5)
        self.assertTrue(np.isfinite(res.wasserstein_distance))

    def test_extreme_scale_divergence_100x(self):
        """Tier 2.3: Verify numerical stability when features are scaled 100x apart."""
        rng = np.random.default_rng(404)
        X_s = rng.normal(0.0, 100.0, size=(20, 3))
        X_t = rng.normal(0.0, 0.01, size=(10, 3))

        res = compute_sinkhorn_transport(X_s, X_t, epsilon=0.2, max_iter=100)
        self.assertTrue(np.all(np.isfinite(res.transport_plan)))
        self.assertTrue(np.isfinite(res.wasserstein_distance))
        self.assertAlmostEqual(float(np.sum(res.transport_plan)), 1.0, places=4)

    def test_collinear_zero_variance_features(self):
        """Tier 2.4: Verify constant / zero-variance feature columns do not produce NaN."""
        X_s = np.ones((25, 4)) * 7.0
        X_t = np.ones((10, 4)) * 7.0

        res = compute_sinkhorn_transport(X_s, X_t, epsilon=0.2)
        self.assertTrue(np.all(np.isfinite(res.transport_plan)))
        self.assertTrue(np.all(np.isfinite(res.source_transport_costs)))
        self.assertFalse(np.isnan(res.wasserstein_distance))

    def test_budget_greater_than_source_size(self):
        """Tier 2.5: Verify when budget >= N_s, all source indices are returned without crash."""
        X_s = np.random.randn(15, 3)
        X_t = np.random.randn(5, 3)

        selector = OptimalTransportContextSelector(budget=50)  # budget > 15
        selection = selector.select(X_s, X_t)

        self.assertEqual(len(selection.indices), 15)
        np.testing.assert_array_equal(selection.indices, np.arange(15))

    def test_log_stabilized_sinkhorn_small_epsilon(self):
        """Tier 2.6: Verify log-stabilized Sinkhorn operates without overflow on tiny epsilon=0.01."""
        from unify_tfm.adaptation.ot_alignment import compute_sinkhorn_log_stabilized
        rng = np.random.default_rng(505)
        X_s = rng.normal(0.0, 1.0, size=(25, 4))
        X_t = rng.normal(2.0, 1.0, size=(10, 4))

        res = compute_sinkhorn_log_stabilized(X_s, X_t, epsilon=0.01, max_iter=100)
        self.assertTrue(np.all(np.isfinite(res.transport_plan)))
        self.assertAlmostEqual(float(np.sum(res.transport_plan)), 1.0, places=5)
        self.assertGreater(res.wasserstein_distance, 0.0)

    def test_cost_matrix_metrics_and_cosine(self):
        """Tier 2.7: Verify cost matrix supports sqeuclidean, euclidean, and cosine."""
        from unify_tfm.adaptation.ot_alignment import compute_cost_matrix
        X_s = np.array([[1.0, 0.0], [0.0, 1.0]])
        X_t = np.array([[1.0, 0.0], [-1.0, 0.0]])

        C_sq = compute_cost_matrix(X_s, X_t, metric="sqeuclidean")
        C_euc = compute_cost_matrix(X_s, X_t, metric="euclidean")
        C_cos = compute_cost_matrix(X_s, X_t, metric="cosine")

        self.assertEqual(C_sq.shape, (2, 2))
        self.assertEqual(C_euc.shape, (2, 2))
        self.assertEqual(C_cos.shape, (2, 2))
        self.assertTrue(np.all(np.isfinite(C_cos)))

    def test_ot_context_selector_fit_transform(self):
        """Tier 2.8: Verify fit_transform returns aligned X, y, and sample weights."""
        X_s = np.random.randn(50, 4)
        y_s = np.random.randn(50)
        X_t = np.random.randn(10, 4)

        selector = OptimalTransportContextSelector(budget=20, epsilon=0.2)
        X_sel, y_sel, w_sel = selector.fit_transform(X_s, y_s, X_t, k_select=20)

        self.assertEqual(X_sel.shape, (20, 4))
        self.assertEqual(y_sel.shape, (20,))
        self.assertEqual(w_sel.shape, (20,))
        self.assertAlmostEqual(float(np.sum(w_sel)), 1.0, places=5)

    def test_pytorch_tensor_inputs(self):
        """Tier 2.9: Verify PyTorch tensor inputs are processed correctly."""
        import torch
        X_s = torch.randn(20, 3)
        X_t = torch.randn(10, 3)

        res = compute_sinkhorn_transport(X_s, X_t, epsilon=0.2)
        self.assertEqual(res.transport_plan.shape, (20, 10))
        self.assertAlmostEqual(float(np.sum(res.transport_plan)), 1.0, places=5)


if __name__ == "__main__":
    unittest.main()

