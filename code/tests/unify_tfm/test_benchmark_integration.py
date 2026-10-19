"""Unit and Integration Tests for Benchmark Models and Runner (Feature 10).

Tests:
- TabPFNWithOTAlignment (.fit, .predict, .predict_in_context)
- TabPFNWithSoftPrompt (.fit, .predict, .predict_in_context)
- TabPFNWithResidualGate (.fit, .predict, .predict_in_context)
- TabPFNNextGenUnify (.fit, .predict, .predict_in_context)
- TargetOnlyModel
- evaluate_model across all next-gen benchmark methods
- End-to-end benchmark execution dry run
"""

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import numpy as np

_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_SRC_DIR = _PROJECT_DIR / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))
if str(_PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(_PROJECT_DIR))

from unify_tfm.benchmarks import (
    TargetOnlyModel,
    TabPFNWithOTAlignment,
    TabPFNWithSoftPrompt,
    TabPFNWithResidualGate,
    TabPFNNextGenUnify,
)
from run_benchmark import evaluate_model, run_benchmark, DEFAULT_METHODS


class TestBenchmarkIntegration(unittest.TestCase):
    """Integration test suite for benchmark models and evaluation runner."""

    def setUp(self):
        rng = np.random.default_rng(42)
        self.D = 4
        self.X_src = rng.normal(0.0, 1.0, size=(40, self.D)).astype(np.float32)
        self.y_src = (self.X_src[:, 0] * 2.0 + rng.normal(0, 0.1, 40)).astype(np.float32)

        self.X_shot = rng.normal(0.5, 1.0, size=(8, self.D)).astype(np.float32)
        self.y_shot = (self.X_shot[:, 0] * 2.0 + rng.normal(0, 0.1, 8)).astype(np.float32)

        self.X_test = rng.normal(0.5, 1.0, size=(15, self.D)).astype(np.float32)
        self.y_test = (self.X_test[:, 0] * 2.0 + rng.normal(0, 0.1, 15)).astype(np.float32)

    def test_target_only_model(self):
        """Tier 1.1: TargetOnlyModel handles 0-shot, 1-shot, and normal shot budgets."""
        model = TargetOnlyModel(device="cpu")

        # 0-shot
        model.fit(np.empty((0, self.D)), np.empty(0))
        preds_0 = model.predict(self.X_test)
        self.assertEqual(len(preds_0), len(self.X_test))

        # 1-shot
        model.fit(self.X_shot[:1], self.y_shot[:1])
        preds_1 = model.predict(self.X_test)
        self.assertEqual(len(preds_1), len(self.X_test))
        self.assertAlmostEqual(float(preds_1[0]), float(self.y_shot[0]))

        # Normal shots
        model.fit(self.X_shot, self.y_shot)
        preds_k = model.predict(self.X_test)
        self.assertEqual(len(preds_k), len(self.X_test))
        self.assertTrue(np.all(np.isfinite(preds_k)))

    def test_tabpfn_with_ot_alignment_e2e(self):
        """Tier 1.2: TabPFNWithOTAlignment fits and performs in-context prediction."""
        model = TabPFNWithOTAlignment(device="cpu", budget=16)

        # Standard fit & predict
        model.fit(self.X_src, self.y_src)
        preds_std = model.predict(self.X_test)
        self.assertEqual(len(preds_std), len(self.X_test))
        self.assertTrue(np.all(np.isfinite(preds_std)))

        # In-context prediction
        preds_ctx = model.predict_in_context(
            self.X_src, self.y_src, self.X_shot, self.y_shot, self.X_test
        )
        self.assertEqual(len(preds_ctx), len(self.X_test))
        self.assertTrue(np.all(np.isfinite(preds_ctx)))

    def test_tabpfn_with_soft_prompt_e2e(self):
        """Tier 1.3: TabPFNWithSoftPrompt performs in-context soft prompt inference."""
        model = TabPFNWithSoftPrompt(device="cpu", tau_w=1.0)
        preds = model.predict_in_context(
            self.X_src, self.y_src, self.X_shot, self.y_shot, self.X_test
        )
        self.assertEqual(len(preds), len(self.X_test))
        self.assertTrue(np.all(np.isfinite(preds)))

    def test_tabpfn_with_residual_gate_e2e(self):
        """Tier 1.4: TabPFNWithResidualGate runs under both small and large shot regimes."""
        model = TabPFNWithResidualGate(device="cpu", min_k_eval=4)

        # Small shot (k=2 < min_k_eval)
        preds_k2 = model.predict_in_context(
            self.X_src, self.y_src, self.X_shot[:2], self.y_shot[:2], self.X_test
        )
        self.assertEqual(len(preds_k2), len(self.X_test))
        self.assertTrue(np.all(np.isfinite(preds_k2)))

        # Large shot (k=8 >= min_k_eval)
        preds_k8 = model.predict_in_context(
            self.X_src, self.y_src, self.X_shot, self.y_shot, self.X_test
        )
        self.assertEqual(len(preds_k8), len(self.X_test))
        self.assertTrue(np.all(np.isfinite(preds_k8)))

    def test_tabpfn_nextgen_unify_e2e(self):
        """Tier 1.5: TabPFNNextGenUnify executes full composite pipeline."""
        model = TabPFNNextGenUnify(device="cpu", budget=20, tau_w=1.0)
        preds = model.predict_in_context(
            self.X_src, self.y_src, self.X_shot, self.y_shot, self.X_test
        )
        self.assertEqual(len(preds), len(self.X_test))
        self.assertTrue(np.all(np.isfinite(preds)))

    def test_evaluate_model_all_methods(self):
        """Tier 1.6: evaluate_model executes across all methods in DEFAULT_METHODS."""
        for method in DEFAULT_METHODS:
            res = evaluate_model(
                model_name=method,
                X_source=self.X_src,
                y_source=self.y_src,
                X_shot=self.X_shot,
                y_shot=self.y_shot,
                X_test=self.X_test,
                y_test=self.y_test,
                k_shot=len(self.X_shot),
            )
            self.assertIn("mae", res)
            self.assertIn("rmse", res)
            self.assertIn("spearman_rho", res)
            self.assertIn("runtime_sec", res)
            self.assertTrue(np.isfinite(res["mae"]))
            self.assertTrue(np.isfinite(res["rmse"]))
            self.assertTrue(res["runtime_sec"] >= 0.0)

    def test_run_benchmark_dry_run(self):
        """Tier 1.7: run_benchmark executes end-to-end and outputs structured summary files."""
        temp_dir = Path(tempfile.mkdtemp(prefix="unify_test_bench_"))
        try:
            df = run_benchmark(
                output_dir=temp_dir,
                shift_types=["covariate_only"],
                shot_regimes=[2],
                models=["tabpfn_naive", "unify_nextgen"],
                n_reps=1,
            )
            self.assertFalse(df.empty)
            self.assertTrue((temp_dir / "unify_tfm_benchmark_results.csv").exists())
            self.assertTrue((temp_dir / "unify_tfm_mae_pivot.csv").exists())
            self.assertTrue((temp_dir / "benchmark_meta.json").exists())
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
