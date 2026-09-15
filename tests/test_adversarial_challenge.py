"""Adversarial Challenge and Stress-Testing Suite for TFM Unify Next-Generation Adaptation.

Authored by challenger_unify_1.
Empirically stress-tests:
1. Sinkhorn OT under extreme numerical regimes (tiny epsilon, zero cost, D=100, Ns=1000 vs Nt=4).
2. Continuous Soft Domain Prompting on identical vs extreme distributions.
3. Dynamic Residual Gate under adversarial negative transfer (inverted source labels).
4. Statistical advantage verification over tabpfn_naive on concept shift intervals.
"""

from pathlib import Path
import sys
import unittest
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parents[1]
_UNIFY_SRC = _REPO_ROOT / "projects" / "unify_tfm" / "src"
for p in (_REPO_ROOT, _UNIFY_SRC):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from unify_tfm.adaptation.ot_alignment import (
    compute_sinkhorn_transport,
    compute_sinkhorn_log_stabilized,
    compute_cost_matrix,
    OptimalTransportContextSelector,
)
from unify_tfm.adaptation.soft_domain_prompt import (
    ContinuousSoftPrompt,
    SoftPromptConfig,
    inject_soft_domain_prompt,
    compute_mmd,
)
from unify_tfm.adaptation.residual_gate import (
    DynamicAttentionGate,
    DynamicAttentionGateConfig,
    GatingDecision,
)
from unify_tfm.benchmarks.nextgen_models import (
    TabPFNWithResidualGate,
    TabPFNNextGenUnify,
    TargetOnlyModel,
)


class TestAdversarialSinkhornOT(unittest.TestCase):
    """Adversarial stress-tests for Sinkhorn Optimal Transport."""

    def test_ot_small_regularization_epsilon(self):
        """Stress Test 1.1: Epsilon = 0.001 and 1e-6 must not produce NaN, Inf, or crash."""
        rng = np.random.default_rng(42)
        Xs = rng.normal(0, 1, size=(50, 10))
        Xt = rng.normal(1, 1, size=(20, 10))

        for eps in (0.001, 1e-6):
            res = compute_sinkhorn_transport(Xs, Xt, epsilon=eps, max_iter=80)
            self.assertFalse(np.isnan(res.transport_plan).any(), f"NaN in transport plan for eps={eps}")
            self.assertFalse(np.isinf(res.transport_plan).any(), f"Inf in transport plan for eps={eps}")
            self.assertTrue(np.all(res.transport_plan >= 0.0), f"Negative values in plan for eps={eps}")
            self.assertAlmostEqual(float(np.sum(res.transport_plan)), 1.0, places=5)
            self.assertTrue(np.isfinite(res.wasserstein_distance))

    def test_ot_zero_cost_matrix(self):
        """Stress Test 1.2: Zero cost matrix (identical features or constant)."""
        Xs = np.ones((30, 5), dtype=np.float64)
        Xt = np.ones((10, 5), dtype=np.float64)

        res = compute_sinkhorn_transport(Xs, Xt, epsilon=0.1)
        self.assertFalse(np.isnan(res.transport_plan).any())
        self.assertFalse(np.isinf(res.transport_plan).any())
        self.assertAlmostEqual(float(np.sum(res.transport_plan)), 1.0, places=5)
        self.assertAlmostEqual(res.wasserstein_distance, 0.0, places=5)

    def test_ot_large_feature_dimension(self):
        """Stress Test 1.3: Large feature dimensions D = 100 and D = 500."""
        rng = np.random.default_rng(123)
        for D in (100, 500):
            Xs = rng.normal(0, 1, size=(40, D))
            Xt = rng.normal(0.5, 1, size=(15, D))
            res = compute_sinkhorn_transport(Xs, Xt, epsilon=0.05)
            self.assertFalse(np.isnan(res.transport_plan).any())
            self.assertFalse(np.isinf(res.transport_plan).any())
            self.assertAlmostEqual(float(np.sum(res.transport_plan)), 1.0, places=5)

    def test_ot_highly_unbalanced_sample_sizes(self):
        """Stress Test 1.4: Highly unbalanced sizes N_s = 1000, N_t = 4."""
        rng = np.random.default_rng(777)
        Xs = rng.normal(0, 1, size=(1000, 8))
        Xt = rng.normal(1, 1, size=(4, 8))

        res = compute_sinkhorn_transport(Xs, Xt, epsilon=0.05)
        self.assertEqual(res.transport_plan.shape, (1000, 4))
        self.assertFalse(np.isnan(res.transport_plan).any())
        self.assertAlmostEqual(float(np.sum(res.transport_plan)), 1.0, places=5)

        selector = OptimalTransportContextSelector(budget=64, epsilon=0.05)
        selection = selector.select(Xs, Xt)
        self.assertEqual(len(selection.indices), 64)
        self.assertTrue(np.all(selection.indices >= 0) and np.all(selection.indices < 1000))
        self.assertAlmostEqual(float(np.sum(selection.sample_weights)), 1.0, places=5)


class TestAdversarialSoftPrompting(unittest.TestCase):
    """Adversarial stress-tests for Continuous Soft Domain Prompting."""

    def test_soft_prompt_identical_distributions(self):
        """Stress Test 2.1: Identical distributions (source == target)."""
        rng = np.random.default_rng(42)
        X_same = rng.normal(0, 1, size=(50, 6))

        # Under MMD divergence metric, identical empirical distributions yield divergence = 0.0
        prompter_mmd = ContinuousSoftPrompt(divergence_metric="mmd", tau_w=1.0)
        div_mmd = prompter_mmd.compute_domain_divergence(X_same, X_same)
        lam_mmd = prompter_mmd.compute_scaling_factor(div_mmd)
        self.assertAlmostEqual(div_mmd, 0.0, places=6)
        self.assertAlmostEqual(lam_mmd, 0.0, places=6)

        Xs_aug, Xt_aug = prompter_mmd.transform(X_same, X_same, beta_scale=0.0)
        # Original features are strictly preserved (up to float32 precision)
        np.testing.assert_allclose(Xs_aug[:, :-1], X_same.astype(np.float32), rtol=1e-6, atol=1e-6)
        np.testing.assert_allclose(Xt_aug[:, :-1], X_same.astype(np.float32), rtol=1e-6, atol=1e-6)
        # Prompt coordinate column is identically 0.0
        np.testing.assert_allclose(Xs_aug[:, -1], np.zeros(len(X_same)), atol=1e-7)
        np.testing.assert_allclose(Xt_aug[:, -1], np.zeros(len(X_same)), atol=1e-7)

    def test_soft_prompt_extreme_shift(self):
        """Stress Test 2.2: Extreme shift -> lambda -> 1 and bounded soft coordinates."""
        rng = np.random.default_rng(42)
        Xs = rng.normal(0, 1, size=(50, 6))
        Xt = Xs + 1000.0  # Massive shift

        prompter = ContinuousSoftPrompt(tau_w=1.0)
        div = prompter.compute_domain_divergence(Xs, Xt)
        lam = prompter.compute_scaling_factor(div)

        self.assertGreater(lam, 0.95, f"Expected lambda -> 1 under extreme shift, got {lam}")

        Xs_aug, Xt_aug = prompter.transform(Xs, Xt)
        # Verify coordinates are finite and bounded in [0, 1]
        self.assertTrue(np.all(np.isfinite(Xs_aug)))
        self.assertTrue(np.all(np.isfinite(Xt_aug)))
        self.assertTrue(np.all(Xs_aug[:, -1] >= 0.0) and np.all(Xs_aug[:, -1] <= 1.0))
        self.assertTrue(np.all(Xt_aug[:, -1] >= 0.0) and np.all(Xt_aug[:, -1] <= 1.0))


class TestAdversarialResidualGate(unittest.TestCase):
    """Adversarial stress-tests for Dynamic Attention Gating & Negative Transfer."""

    def test_negative_transfer_adversarial_inverted_labels(self):
        """Stress Test 3: Inverted source labels (y_src = -y_tgt).
        
        Must confirm V_{s -> t} < 0, gate g -> 0, and model falls back to target predictions.
        """
        rng = np.random.default_rng(42)
        k = 8
        y_true = rng.normal(5.0, 1.0, size=k)
        pred_unified_shot = -y_true  # Inverted predictions
        pred_target_shot = y_true + rng.normal(0, 0.05, size=k)  # Well-fitted target model

        gate = DynamicAttentionGate()
        decision = gate.compute_gate(y_true, pred_unified_shot, pred_target_shot)

        self.assertLess(decision.transfer_value, 0.0, f"Expected V_{{s->t}} < 0, got {decision.transfer_value}")
        self.assertLess(decision.gate_weight, 0.01, f"Expected gate g -> 0, got {decision.gate_weight}")
        self.assertTrue(decision.is_fallback_active)

        # Test blend behavior: blending should essentially match target predictions
        pred_u_test = np.array([-10.0, -20.0])
        pred_t_test = np.array([10.0, 20.0])
        blended = gate.blend(pred_u_test, pred_t_test, decision)
        np.testing.assert_allclose(blended, pred_t_test, rtol=1e-3, atol=1e-3)


class TestEmpiricalStatisticalAdvantage(unittest.TestCase):
    """Empirical verification of statistical edge over tabpfn_naive on concept shift."""

    def test_statistical_advantage_concept_shift_threshold(self):
        """Stress Test 4: Verify next-gen Unify achieves MAE drop >= 5% or Spearman increase >= 0.03."""
        stats_json_path = _REPO_ROOT / "results" / "challenge_benchmark_concept" / "summary" / "statistical_comparison.json"
        if not stats_json_path.is_file():
            self.skipTest(f"Statistical comparison file not found at {stats_json_path}")

        import json
        with open(stats_json_path, "r") as f:
            data = json.load(f)

        eval_info = data["acceptance_evaluation"]
        self.assertTrue(
            eval_info["acceptance_criterion_satisfied"],
            f"Acceptance criterion not met: {eval_info}",
        )
        self.assertEqual(eval_info["verdict"], "PASS")

        mae_red = eval_info["best_concept_mae_reduction_pct"]
        sp_delta = eval_info["best_concept_spearman_delta"]
        # Must satisfy MAE reduction >= 5.0% OR Spearman increase >= 0.03
        self.assertTrue(
            mae_red >= 5.0 or sp_delta >= 0.03,
            f"Neither MAE drop (got {mae_red}%) nor Spearman delta (got {sp_delta}) met thresholds",
        )


if __name__ == "__main__":
    unittest.main()
