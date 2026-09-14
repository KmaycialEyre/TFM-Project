"""Tier 1 & Tier 2 Opaque-Box Tests for Continuous Soft Domain Prompting (Feature 8).

Interface: unify_tfm.adaptation.soft_prompting
- inject_soft_domain_prompt(X_source, X_shot, X_query, config)
- SoftPromptConfig(epsilon, tau_w, target_prompt_coord)
- SoftPromptFrame(X_source, X_shot, X_query, prompt_scale, wasserstein_distance)
"""

from pathlib import Path
import sys

_PROJECT_DIR = Path(__file__).resolve().parents[1]
_SRC_DIR = _PROJECT_DIR / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

import unittest
import numpy as np

from unify_tfm.adaptation.soft_prompting import (
    inject_soft_domain_prompt,
    SoftPromptConfig,
    SoftPromptFrame,
)


class TestSoftDomainPrompting(unittest.TestCase):
    """Tier 1 & Tier 2 tests for Continuous Soft Domain Prompting and adaptive scale gating."""

    # -------------------------------------------------------------------------
    # Tier 1: Feature Coverage (>=5 tests)
    # -------------------------------------------------------------------------

    def test_soft_prompt_dimension_expansion_d_plus_one(self):
        """Tier 1.1: Verify feature dimension expands from D to D+1 across all splits."""
        rng = np.random.default_rng(42)
        D = 7
        X_s = rng.normal(0.0, 1.0, size=(50, D)).astype(np.float32)
        X_shot = rng.normal(0.5, 1.0, size=(8, D)).astype(np.float32)
        X_query = rng.normal(0.5, 1.0, size=(20, D)).astype(np.float32)

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query)
        self.assertIsInstance(frame, SoftPromptFrame)
        self.assertEqual(frame.X_source.shape, (50, D + 1))
        self.assertEqual(frame.X_shot.shape, (8, D + 1))
        self.assertEqual(frame.X_query.shape, (20, D + 1))
        # Original features preserved in first D columns
        np.testing.assert_allclose(frame.X_source[:, :D], X_s)
        np.testing.assert_allclose(frame.X_shot[:, :D], X_shot)
        np.testing.assert_allclose(frame.X_query[:, :D], X_query)

    def test_soft_prompt_target_coordinate_exactness(self):
        """Tier 1.2: Target shot and query prompt tokens match lambda_prompt * target_prompt_coord."""
        X_s = np.random.randn(30, 4)
        X_shot = np.random.randn(6, 4) + 1.0
        X_query = np.random.randn(10, 4) + 1.0

        cfg = SoftPromptConfig(target_prompt_coord=1.0)
        frame = inject_soft_domain_prompt(X_s, X_shot, X_query, config=cfg)

        expected_coord = frame.prompt_scale * cfg.target_prompt_coord
        np.testing.assert_allclose(frame.X_shot[:, -1], expected_coord, rtol=1e-5)
        np.testing.assert_allclose(frame.X_query[:, -1], expected_coord, rtol=1e-5)

    def test_soft_prompt_monotonicity_with_transport_cost(self):
        """Tier 1.3: Verify source prompt coords decrease with increasing transport distance."""
        # Target centered at 0
        X_t = np.zeros((10, 2))
        # Source points ordered strictly by increasing Euclidean distance from target
        distances = np.array([0.2, 0.5, 1.0, 1.5, 2.0])
        X_s = np.zeros((len(distances), 2))
        X_s[:, 0] = distances

        frame = inject_soft_domain_prompt(X_s, X_t[:4], X_t[4:], config=SoftPromptConfig(epsilon=0.3))
        source_prompts = frame.X_source[:, -1]

        for i in range(len(source_prompts) - 1):
            self.assertGreater(
                source_prompts[i],
                source_prompts[i + 1],
                f"Prompt coordinate was not strictly decreasing at index {i}",
            )

    def test_prompt_scale_shrinks_to_zero_for_identical_distributions(self):
        """Tier 1.4: When source and target share identical distribution, prompt_scale vanishes."""
        rng = np.random.default_rng(123)
        X_s = rng.normal(0.0, 1.0, size=(200, 4))
        X_shot = rng.normal(0.0, 1.0, size=(50, 4))
        X_query = rng.normal(0.0, 1.0, size=(50, 4))

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query, config=SoftPromptConfig(tau_w=2.0))
        # Wasserstein distance between identical distributions should be small
        self.assertLess(frame.prompt_scale, 0.45)

    def test_prompt_scale_approaches_one_for_distant_distributions(self):
        """Tier 1.5: When source and target are widely separated, prompt_scale approaches 1.0."""
        rng = np.random.default_rng(456)
        X_s = rng.normal(0.0, 0.5, size=(50, 3))
        X_shot = rng.normal(15.0, 0.5, size=(10, 3))
        X_query = rng.normal(15.0, 0.5, size=(10, 3))

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query, config=SoftPromptConfig(tau_w=1.0))
        self.assertGreater(frame.prompt_scale, 0.85)

    # -------------------------------------------------------------------------
    # Tier 2: Boundary & Corner Cases (>=5 tests)
    # -------------------------------------------------------------------------

    def test_empty_source_input_handling(self):
        """Tier 2.1: Empty source input (N_s=0) returns empty source array with D+1 columns."""
        X_s = np.empty((0, 5))
        X_shot = np.random.randn(4, 5)
        X_query = np.random.randn(8, 5)

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query)
        self.assertEqual(frame.X_source.shape, (0, 6))
        self.assertEqual(frame.X_shot.shape, (4, 6))
        self.assertEqual(frame.X_query.shape, (8, 6))

    def test_zero_shot_k0_query_only(self):
        """Tier 2.2: Zero-shot (N_shot=0) handles prompt generation using query set as reference."""
        X_s = np.random.randn(30, 4)
        X_shot = np.empty((0, 4))
        X_query = np.random.randn(15, 4)

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query)
        self.assertEqual(frame.X_shot.shape, (0, 5))
        self.assertEqual(frame.X_source.shape, (30, 5))
        self.assertEqual(frame.X_query.shape, (15, 5))
        self.assertTrue(np.all(np.isfinite(frame.X_query)))

    def test_extreme_scale_divergence_100x(self):
        """Tier 2.3: Scale difference of 100x does not corrupt soft prompt values."""
        X_s = np.random.randn(20, 3) * 100.0
        X_shot = np.random.randn(5, 3) * 0.01
        X_query = np.random.randn(10, 3) * 0.01

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query, config=SoftPromptConfig(epsilon=0.3))
        self.assertTrue(np.all(np.isfinite(frame.X_source)))
        self.assertTrue(np.all(np.isfinite(frame.X_shot)))
        self.assertTrue(np.all(np.isfinite(frame.X_query)))
        self.assertGreaterEqual(frame.prompt_scale, 0.0)
        self.assertLessEqual(frame.prompt_scale, 1.0)

    def test_nan_and_inf_absence_in_all_output_matrices(self):
        """Tier 2.4: Asserts absolute absence of NaN and Inf across all outputs."""
        rng = np.random.default_rng(789)
        X_s = rng.uniform(-1e3, 1e3, size=(40, 4))
        X_shot = rng.uniform(-1e3, 1e3, size=(8, 4))
        X_query = rng.uniform(-1e3, 1e3, size=(12, 4))

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query, config=SoftPromptConfig(epsilon=0.2))
        self.assertFalse(np.any(np.isnan(frame.X_source)))
        self.assertFalse(np.any(np.isnan(frame.X_shot)))
        self.assertFalse(np.any(np.isnan(frame.X_query)))
        self.assertFalse(np.any(np.isinf(frame.X_source)))
        self.assertFalse(np.any(np.isinf(frame.X_shot)))
        self.assertFalse(np.any(np.isinf(frame.X_query)))

    def test_large_shot_k500_numerical_stability(self):
        """Tier 2.5: Large shot regime (k=500) executes without memory or numerical breakdown."""
        rng = np.random.default_rng(999)
        X_s = rng.normal(0.0, 1.0, size=(100, 4))
        X_shot = rng.normal(0.5, 1.0, size=(500, 4))
        X_query = rng.normal(0.5, 1.0, size=(50, 4))

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query)
        self.assertEqual(frame.X_shot.shape, (500, 5))
        self.assertTrue(np.all(np.isfinite(frame.X_shot)))


if __name__ == "__main__":
    unittest.main()
