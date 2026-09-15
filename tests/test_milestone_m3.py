"""Unit and Integration Tests for Milestone M3: Smoke Test, Multi-GPU Runner & Aggregation Suite.

Covers:
- Feature 12: One-Click Local Smoke Suite (scripts/run_smoke_test.sh)
- Feature 13: Multi-GPU Server Full-Run Suite (scripts/run_gpu_benchmark.sh)
- Feature 14: Statistical Advantage Verification & Results Aggregation (scripts/aggregate_results.py)
"""

from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
_UNIFY_SRC = _REPO_ROOT / "projects" / "unify_tfm" / "src"

for p in (_REPO_ROOT, _SCRIPTS_DIR, _UNIFY_SRC):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from scripts.aggregate_results import (
    aggregate_results,
    build_pivot_tables,
    compute_summary_metrics,
    df_to_markdown,
    load_raw_results,
    perform_statistical_comparison,
)


class TestMilestoneM3Features(unittest.TestCase):
    """Test suite covering Milestone M3 deliverables."""

    def setUp(self):
        self.smoke_script = _SCRIPTS_DIR / "run_smoke_test.sh"
        self.gpu_script = _SCRIPTS_DIR / "run_gpu_benchmark.sh"
        self.agg_script = _SCRIPTS_DIR / "aggregate_results.py"

    # =========================================================================
    # Feature 12: One-Click Local Smoke Suite
    # =========================================================================

    def test_smoke_script_exists_and_executable(self):
        """Feature 12.1: scripts/run_smoke_test.sh exists and has execute bit set."""
        self.assertTrue(self.smoke_script.is_file(), "scripts/run_smoke_test.sh missing")
        self.assertTrue(os.access(self.smoke_script, os.X_OK), "run_smoke_test.sh is not executable")

    def test_smoke_script_contains_required_steps(self):
        """Feature 12.2: scripts/run_smoke_test.sh includes discovery and runner steps."""
        content = self.smoke_script.read_text()
        self.assertIn("-m unittest discover -s tests", content)
        self.assertIn("projects/unify_tfm/tests", content)
        self.assertIn("run_benchmark.py", content)
        self.assertIn("aggregate_results.py", content)
        self.assertIn("pipefail", content)

    def test_smoke_script_python_fallback(self):
        """Feature 12.3: scripts/run_smoke_test.sh specifies ai_env_1 and python3 fallback."""
        content = self.smoke_script.read_text()
        self.assertIn("ai_env_1", content)
        self.assertIn("python3", content)

    # =========================================================================
    # Feature 13: Multi-GPU Server Full-Run Suite
    # =========================================================================

    def test_gpu_script_exists_and_executable(self):
        """Feature 13.1: scripts/run_gpu_benchmark.sh exists and has execute bit set."""
        self.assertTrue(self.gpu_script.is_file(), "scripts/run_gpu_benchmark.sh missing")
        self.assertTrue(os.access(self.gpu_script, os.X_OK), "run_gpu_benchmark.sh is not executable")

    def test_gpu_script_dry_run_execution(self):
        """Feature 13.2: scripts/run_gpu_benchmark.sh --dry-run exits with code 0."""
        res = subprocess.run(
            [str(self.gpu_script), "--dry-run", "--datasets", "synthetic_covariate", "--shots", "4", "--seeds", "1"],
            cwd=str(_REPO_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30,
        )
        self.assertEqual(res.returncode, 0, f"Dry-run failed: {res.stderr}")
        self.assertIn("DRY RUN", res.stdout)
        self.assertIn("Task Execution Plan", res.stdout)

    def test_gpu_script_contains_gpu_and_checkpoint_logic(self):
        """Feature 13.3: scripts/run_gpu_benchmark.sh includes GPU detection and checkpointing."""
        content = self.gpu_script.read_text()
        self.assertIn("nvidia-smi", content)
        self.assertIn("CUDA_VISIBLE_DEVICES", content)
        self.assertIn("SKIPPED_TASKS", content)
        self.assertIn("aggregate_results.py", content)

    # =========================================================================
    # Feature 14: Results Aggregation & Statistical Verification
    # =========================================================================

    def test_aggregate_results_compute_summary_metrics(self):
        """Feature 14.1: compute_summary_metrics accurately computes mean, std, sem."""
        mock_data = pd.DataFrame([
            {"dataset": "test_ds", "method": "method_a", "k_shot": 4, "mae": 1.0, "rmse": 1.2, "spearman_rho": 0.8},
            {"dataset": "test_ds", "method": "method_a", "k_shot": 4, "mae": 3.0, "rmse": 3.2, "spearman_rho": 0.9},
        ])
        summary = compute_summary_metrics(mock_data)
        self.assertFalse(summary.empty)

        mae_row = summary[(summary["metric_name"] == "mae") & (summary["method"] == "method_a")].iloc[0]
        self.assertAlmostEqual(mae_row["mean"], 2.0, places=5)
        self.assertAlmostEqual(mae_row["std"], float(np.std([1.0, 3.0], ddof=1)), places=5)
        self.assertAlmostEqual(mae_row["sem"], float(np.std([1.0, 3.0], ddof=1) / np.sqrt(2)), places=5)
        self.assertEqual(mae_row["count"], 2)

    def test_aggregate_results_build_pivot_tables(self):
        """Feature 14.2: build_pivot_tables structures MAE and Spearman tables."""
        mock_data = pd.DataFrame([
            {"dataset": "ds1", "method": "m1", "k_shot": 4, "mae": 0.5, "spearman_rho": 0.9},
            {"dataset": "ds1", "method": "m2", "k_shot": 4, "mae": 0.4, "spearman_rho": 0.95},
        ])
        pivot_mae, pivot_sp = build_pivot_tables(mock_data)
        self.assertIn("m1", pivot_mae.columns)
        self.assertIn("m2", pivot_mae.columns)
        self.assertEqual(pivot_mae.loc[("ds1", 4), "m1"], 0.5)
        self.assertEqual(pivot_mae.loc[("ds1", 4), "m2"], 0.4)

    def test_statistical_comparison_evaluates_acceptance_criteria(self):
        """Feature 14.3: perform_statistical_comparison calculates MAE reduction and acceptance criterion."""
        mock_data = pd.DataFrame([
            {"dataset": "synthetic_concept", "method": "tabpfn_naive", "k_shot": 4, "seed": 1, "mae": 1.0, "spearman_rho": 0.5},
            {"dataset": "synthetic_concept", "method": "tabpfn_naive", "k_shot": 4, "seed": 2, "mae": 1.2, "spearman_rho": 0.4},
            {"dataset": "synthetic_concept", "method": "unify_nextgen", "k_shot": 4, "seed": 1, "mae": 0.8, "spearman_rho": 0.7},
            {"dataset": "synthetic_concept", "method": "unify_nextgen", "k_shot": 4, "seed": 2, "mae": 0.9, "spearman_rho": 0.6},
        ])
        stats = perform_statistical_comparison(mock_data, baseline_method="tabpfn_naive")
        self.assertIn("comparisons", stats)
        self.assertIn("unify_nextgen", stats["comparisons"])

        cand = stats["comparisons"]["unify_nextgen"]
        self.assertGreater(cand["mae_reduction_pct"], 5.0)
        self.assertGreater(cand["spearman_delta"], 0.03)

        acceptance = stats["acceptance_evaluation"]
        self.assertTrue(acceptance["acceptance_criterion_satisfied"])
        self.assertEqual(acceptance["verdict"], "PASS")

    def test_aggregate_results_end_to_end_file_generation(self):
        """Feature 14.4: aggregate_results writes all required CSV, JSON, and MD files."""
        temp_dir = Path(tempfile.mkdtemp(prefix="unify_agg_test_"))
        out_dir = temp_dir / "summary"
        try:
            # Create a mock benchmark result CSV
            raw_csv = temp_dir / "unify_tfm_benchmark_results.csv"
            raw_csv.write_text(
                "dataset,k_shot,seed,method,mae,rmse,spearman_rho\n"
                "synthetic_covariate,4,1,tabpfn_naive,0.5,0.7,0.9\n"
                "synthetic_covariate,4,1,unify_nextgen,0.4,0.6,0.95\n"
            )
            res = aggregate_results(temp_dir, out_dir)
            self.assertIn("acceptance_evaluation", res)
            self.assertTrue((out_dir / "summary_metrics.csv").exists())
            self.assertTrue((out_dir / "pivot_mae.csv").exists())
            self.assertTrue((out_dir / "pivot_spearman.csv").exists())
            self.assertTrue((out_dir / "statistical_comparison.json").exists())
            self.assertTrue((out_dir / "statistical_comparison.md").exists())

            md_text = (out_dir / "statistical_comparison.md").read_text()
            self.assertIn("TFM Unify Next-Generation Adaptation", md_text)
            self.assertIn("Executive Summary", md_text)
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    def test_aggregate_results_allow_empty_on_empty_and_missing_dir(self):
        """Tier 5.3: aggregate_results with allow_empty handles empty and missing dirs cleanly."""
        temp_dir = Path(tempfile.mkdtemp(prefix="unify_empty_test_"))
        out_dir = temp_dir / "summary"
        try:
            # Empty directory with allow_empty=True
            res_empty = aggregate_results(temp_dir, out_dir, allow_empty=True)
            self.assertEqual(res_empty.get("status"), "no_records_found")
            self.assertTrue((out_dir / "statistical_comparison.json").exists())
            self.assertTrue((out_dir / "summary_metrics.csv").exists())

            # Missing directory with allow_empty=True
            nonexistent = temp_dir / "nonexistent"
            out_dir_ne = temp_dir / "summary_ne"
            res_ne = aggregate_results(nonexistent, out_dir_ne, allow_empty=True)
            self.assertEqual(res_ne.get("status"), "no_records_found")
            self.assertTrue((out_dir_ne / "statistical_comparison.json").exists())

            # Without allow_empty, must raise FileNotFoundError on missing dir
            with self.assertRaises(FileNotFoundError):
                aggregate_results(nonexistent, out_dir_ne, allow_empty=False)

            # Without allow_empty, must raise ValueError on empty dir
            with self.assertRaises(ValueError):
                aggregate_results(temp_dir, out_dir, allow_empty=False)
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    def test_df_to_markdown_formatting(self):
        """Feature 14.5: df_to_markdown outputs compliant markdown tables without external deps."""
        df = pd.DataFrame({"A": [1, 2], "B": ["x", "y"]})
        md = df_to_markdown(df)
        self.assertIn("| A | B |", md)
        self.assertIn("| 1 | x |", md)
        self.assertIn("| 2 | y |", md)


if __name__ == "__main__":
    unittest.main()
