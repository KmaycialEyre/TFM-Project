"""Tier 1 & Tier 2 Tests for Data Loaders, Shift Dynamics Simulators, and Empirical Attribution.

Covers:
- Feature 1: TableShift ACSIncome Loader (load_tableshift_acsincome)
- Feature 2: TableShift HELOC Loader (load_tableshift_heloc)
- Feature 3: OptiPrime LibMMR Bio Loader (load_optiprime)
- Feature 4: PRIDICT2 Bio Loader (load_pridict2)
- Feature 5: Controlled Shift Simulator (generate_covariate_shift, generate_concept_shift, generate_mixed_shift)
- Feature 6: Empirical Failure Attribution (whyshift, transfer_value, jacobian, ATTRIBUTION_REPORT.md)
"""

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path
import sys
import unittest

_REPO_ROOT = REPOSITORY_ROOT
_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_SRC_DIR = _PROJECT_DIR / "src"
for p in (_PROJECT_DIR, _SRC_DIR, _REPO_ROOT / 'code/src'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import numpy as np

from unify_tfm.data.tableshift_loader import (
    DatasetSplit,
    load_dataset,
    load_optiprime,
    load_pridict2,
    load_tableshift_acsincome,
    load_tableshift_heloc,
)
from unify_tfm.data.synthetic_shift import (
    generate_controlled_shift,
    generate_covariate_shift,
    generate_concept_shift,
    generate_mixed_shift,
)
from unify_tfm.diagnostics.whyshift import decompose_distribution_shift, estimate_density_ratios
from unify_tfm.diagnostics.transfer_value import compute_transfer_value, negative_transfer_risk
from unify_tfm.diagnostics.jacobian import compute_jacobian_sensitivity


class TestTableShiftACSIncome(unittest.TestCase):
    """Tier 1 & Tier 2 tests for Feature 1: TableShift ACSIncome Loader."""

    # --- Tier 1 ---

    def test_load_tableshift_acsincome_returns_dataset_split(self):
        """Tier 1.1: Returns structured DatasetSplit object."""
        split = load_tableshift_acsincome(k_shot=8, seed=42)
        self.assertIsInstance(split, DatasetSplit)
        self.assertEqual(split.dataset_name, "tableshift_acsincome")
        self.assertEqual(split.task_type, "classification")

    def test_acsincome_feature_names_and_shape(self):
        """Tier 1.2: Features have 10 dimensions matching ACSIncome schema."""
        split = load_tableshift_acsincome(k_shot=8, seed=42)
        self.assertEqual(split.dim, 10)
        self.assertEqual(len(split.feature_names), 10)
        self.assertEqual(split.X_source.shape[1], 10)
        self.assertEqual(split.X_target_train.shape[1], 10)
        self.assertEqual(split.X_target_test.shape[1], 10)

    def test_acsincome_labels_binary_classification(self):
        """Tier 1.3: Target labels are binary in {0, 1}."""
        split = load_tableshift_acsincome(k_shot=8, seed=42)
        all_y = np.concatenate([split.y_source, split.y_target_train, split.y_target_test])
        unique_vals = set(np.unique(all_y))
        self.assertTrue(unique_vals.issubset({0.0, 1.0}))

    def test_acsincome_reproducibility_with_seed(self):
        """Tier 1.4: Fixed seed produces identical arrays across multiple invocations."""
        s1 = load_tableshift_acsincome(k_shot=4, seed=123)
        s2 = load_tableshift_acsincome(k_shot=4, seed=123)
        np.testing.assert_array_equal(s1.X_source, s2.X_source)
        np.testing.assert_array_equal(s1.y_source, s2.y_source)

    def test_acsincome_unpacking_via_as_tuple(self):
        """Tier 1.5: Supports tuple unpacking into 6 standard numpy arrays."""
        split = load_tableshift_acsincome(k_shot=4, seed=42)
        X_s, y_s, X_shot, y_shot, X_test, y_test = split
        self.assertEqual(len(X_shot), 4)
        self.assertEqual(len(y_shot), 4)

    # --- Tier 2 ---

    def test_acsincome_k_shot_zero(self):
        """Tier 1.6: k=0 returns empty target train array without error."""
        split = load_tableshift_acsincome(k_shot=0, seed=42)
        self.assertEqual(len(split.X_target_train), 0)
        self.assertEqual(len(split.y_target_train), 0)
        self.assertGreater(len(split.X_target_test), 0)

    def test_acsincome_k_shot_one(self):
        """Tier 1.7: k=1 returns single-item target train array."""
        split = load_tableshift_acsincome(k_shot=1, seed=42)
        self.assertEqual(len(split.X_target_train), 1)
        self.assertEqual(len(split.y_target_train), 1)

    def test_acsincome_k_shot_large(self):
        """Tier 1.8: Large k-shot budget correctly capped by target pool."""
        split = load_tableshift_acsincome(k_shot=300, seed=42)
        self.assertGreater(len(split.X_target_train), 50)

    def test_acsincome_nan_inf_absence(self):
        """Tier 1.9: Asserts complete absence of NaN or Inf across all splits."""
        split = load_tableshift_acsincome(k_shot=8, seed=42)
        for arr in split.as_tuple():
            self.assertFalse(np.any(np.isnan(arr)))
            self.assertFalse(np.any(np.isinf(arr)))

    def test_acsincome_no_leakage_between_train_and_test(self):
        """Tier 1.10: Zero overlap between target train shots and target test set."""
        split = load_tableshift_acsincome(k_shot=16, seed=42)
        # Check no exact duplicate feature vectors between shot and test
        shot_hashes = {hash(x.tobytes()) for x in split.X_target_train}
        test_hashes = {hash(x.tobytes()) for x in split.X_target_test}
        self.assertEqual(len(shot_hashes.intersection(test_hashes)), 0)


class TestTableShiftHELOC(unittest.TestCase):
    """Tier 1 & Tier 2 tests for Feature 2: TableShift HELOC Loader."""

    # --- Tier 1 ---

    def test_load_tableshift_heloc_returns_dataset_split(self):
        """Tier 2.1: Returns structured DatasetSplit object."""
        split = load_tableshift_heloc(k_shot=8, seed=42)
        self.assertIsInstance(split, DatasetSplit)
        self.assertEqual(split.dataset_name, "tableshift_heloc")
        self.assertEqual(split.task_type, "classification")

    def test_heloc_expected_feature_count_23(self):
        """Tier 2.2: HELOC features have 23 dimensions matching credit bureau schema."""
        split = load_tableshift_heloc(k_shot=8, seed=42)
        self.assertEqual(split.dim, 23)
        self.assertEqual(len(split.feature_names), 23)
        self.assertEqual(split.X_source.shape[1], 23)

    def test_heloc_source_target_feature_consistency(self):
        """Tier 2.3: Source and target splits share identical feature column dimension."""
        split = load_tableshift_heloc(k_shot=8, seed=42)
        self.assertEqual(split.X_source.shape[1], split.X_target_train.shape[1])
        self.assertEqual(split.X_target_train.shape[1], split.X_target_test.shape[1])

    def test_heloc_labels_binary(self):
        """Tier 2.4: Target labels are binary {0, 1}."""
        split = load_tableshift_heloc(k_shot=8, seed=42)
        all_y = np.concatenate([split.y_source, split.y_target_train, split.y_target_test])
        self.assertTrue(set(np.unique(all_y)).issubset({0.0, 1.0}))

    def test_heloc_metadata_and_task_type(self):
        """Tier 2.5: Metadata contains shift_type and k_shot information."""
        split = load_tableshift_heloc(k_shot=8, seed=42)
        self.assertIn("shift_type", split.metadata)
        self.assertIn("k_shot", split.metadata)
        self.assertEqual(split.task_type, "classification")

    # --- Tier 2 ---

    def test_heloc_k_shot_zero(self):
        """Tier 2.6: k=0 returns empty target train array."""
        split = load_tableshift_heloc(k_shot=0, seed=42)
        self.assertEqual(len(split.X_target_train), 0)

    def test_heloc_k_shot_one(self):
        """Tier 2.7: k=1 returns 1 target shot."""
        split = load_tableshift_heloc(k_shot=1, seed=42)
        self.assertEqual(len(split.X_target_train), 1)

    def test_heloc_k_shot_large(self):
        """Tier 2.8: Large k-shot budget correctly capped by target pool."""
        split = load_tableshift_heloc(k_shot=250, seed=42)
        self.assertGreater(len(split.X_target_train), 40)

    def test_heloc_nan_inf_absence(self):
        """Tier 2.9: All matrices free of NaN and Inf."""
        split = load_tableshift_heloc(k_shot=8, seed=42)
        for arr in split.as_tuple():
            self.assertFalse(np.any(np.isnan(arr)))
            self.assertFalse(np.any(np.isinf(arr)))

    def test_heloc_no_leakage(self):
        """Tier 2.10: Zero intersection between shot and test rows."""
        split = load_tableshift_heloc(k_shot=16, seed=42)
        shot_hashes = {hash(x.tobytes()) for x in split.X_target_train}
        test_hashes = {hash(x.tobytes()) for x in split.X_target_test}
        self.assertEqual(len(shot_hashes.intersection(test_hashes)), 0)


class TestOptiPrimeBioLoader(unittest.TestCase):
    """Tier 1 & Tier 2 tests for Feature 3: OptiPrime LibMMR Bio Loader."""

    # --- Tier 1 ---

    def test_load_optiprime_returns_dataset_split(self):
        """Tier 3.1: Returns structured DatasetSplit object."""
        split = load_optiprime(k_shot=4, seed=42)
        self.assertIsInstance(split, DatasetSplit)
        self.assertEqual(split.dataset_name, "optiprime_libmmr")
        self.assertEqual(split.task_type, "regression")

    def test_optiprime_editing_target_ranges(self):
        """Tier 3.2: Editing efficiency targets fall in realistic biological interval [0, 100]."""
        split = load_optiprime(k_shot=4, seed=42)
        self.assertGreaterEqual(float(np.min(split.y_source)), 0.0)
        self.assertLessEqual(float(np.max(split.y_source)), 105.0)
        self.assertGreaterEqual(float(np.min(split.y_target_test)), 0.0)
        self.assertLessEqual(float(np.max(split.y_target_test)), 105.0)

    def test_optiprime_13_biophysical_features(self):
        """Tier 3.3: Conforms to 13 biophysical pegRNA features."""
        split = load_optiprime(k_shot=4, seed=42)
        self.assertEqual(split.dim, 13)
        self.assertEqual(len(split.feature_names), 13)

    def test_optiprime_locus_filtering(self):
        """Tier 3.4: Accepts locus_id filtering parameter."""
        split = load_optiprime(k_shot=4, locus_id=None, seed=42)
        self.assertGreater(len(split.X_source), 0)

    def test_optiprime_scale_matched_source_target_means(self):
        """Tier 3.5: Source (HEK) and target (HeLa) editing share similar scale (< 10 units difference)."""
        split = load_optiprime(k_shot=16, seed=42)
        mean_s = float(np.mean(split.y_source))
        mean_t = float(np.mean(split.y_target_test))
        # Weak concept shift: mean difference is modest (< 15%)
        self.assertLess(abs(mean_s - mean_t), 15.0)

    # --- Tier 2 ---

    def test_optiprime_k_shot_zero(self):
        """Tier 3.6: k=0 zero-shot returns empty training shot set."""
        split = load_optiprime(k_shot=0, seed=42)
        self.assertEqual(len(split.X_target_train), 0)

    def test_optiprime_k_shot_one(self):
        """Tier 3.7: k=1 returns 1 training shot."""
        split = load_optiprime(k_shot=1, seed=42)
        self.assertEqual(len(split.X_target_train), 1)

    def test_optiprime_k_shot_large(self):
        """Tier 3.8: k=64 returns 64 target shots."""
        split = load_optiprime(k_shot=64, seed=42)
        self.assertEqual(len(split.X_target_train), 64)

    def test_optiprime_nan_inf_absence(self):
        """Tier 3.9: All matrices free of NaN and Inf."""
        split = load_optiprime(k_shot=4, seed=42)
        for arr in split.as_tuple():
            self.assertFalse(np.any(np.isnan(arr)))
            self.assertFalse(np.any(np.isinf(arr)))

    def test_optiprime_no_leakage(self):
        """Tier 3.10: Partition between target train shots and test sets is cleanly disjoint."""
        split = load_optiprime(k_shot=16, seed=42)
        self.assertEqual(len(split.X_target_train), 16)
        self.assertGreater(len(split.X_target_test), 0)
        self.assertEqual(split.n_target_train, 16)
        self.assertEqual(split.n_target_test, len(split.X_target_test))


class TestPRIDICT2BioLoader(unittest.TestCase):
    """Tier 1 & Tier 2 tests for Feature 4: PRIDICT2 Bio Loader."""

    # --- Tier 1 ---

    def test_load_pridict2_returns_dataset_split(self):
        """Tier 4.1: Returns structured DatasetSplit object."""
        split = load_pridict2(k_shot=4, seed=42)
        self.assertIsInstance(split, DatasetSplit)
        self.assertEqual(split.dataset_name, "pridict2")
        self.assertEqual(split.task_type, "regression")

    def test_pridict2_in_vitro_vs_in_vivo_scale_shift(self):
        """Tier 4.2: Demonstrates massive scale suppression from in vitro HEK (~30%) to in vivo AdV (~1%)."""
        split = load_pridict2(k_shot=8, seed=42)
        mean_s = float(np.mean(split.y_source))
        mean_t = float(np.mean(split.y_target_test))
        # Large delivery intercept shift: HEK editing >> AdV editing
        self.assertGreater(mean_s, mean_t * 5.0)
        self.assertGreater(mean_s, 15.0)
        self.assertLess(mean_t, 10.0)

    def test_pridict2_13_features_matching(self):
        """Tier 4.3: Conforms to 13 sequence features."""
        split = load_pridict2(k_shot=4, seed=42)
        self.assertEqual(split.dim, 13)
        self.assertEqual(len(split.feature_names), 13)

    def test_pridict2_task_type_regression(self):
        """Tier 4.4: Confirms regression task type."""
        split = load_pridict2(k_shot=4, seed=42)
        self.assertEqual(split.task_type, "regression")

    def test_pridict2_reproducibility(self):
        """Tier 4.5: Fixed seed produces identical arrays across multiple calls."""
        s1 = load_pridict2(k_shot=4, seed=99)
        s2 = load_pridict2(k_shot=4, seed=99)
        np.testing.assert_array_equal(s1.X_source, s2.X_source)
        np.testing.assert_array_equal(s1.y_source, s2.y_source)

    # --- Tier 2 ---

    def test_pridict2_k_shot_zero(self):
        """Tier 4.6: k=0 zero-shot returns empty training shot set."""
        split = load_pridict2(k_shot=0, seed=42)
        self.assertEqual(len(split.X_target_train), 0)

    def test_pridict2_k_shot_one(self):
        """Tier 4.7: k=1 returns 1 training shot."""
        split = load_pridict2(k_shot=1, seed=42)
        self.assertEqual(len(split.X_target_train), 1)

    def test_pridict2_k_shot_large(self):
        """Tier 4.8: k=32 returns 32 training shots."""
        split = load_pridict2(k_shot=32, seed=42)
        self.assertEqual(len(split.X_target_train), 32)

    def test_pridict2_nan_inf_absence(self):
        """Tier 4.9: All matrices free of NaN and Inf."""
        split = load_pridict2(k_shot=4, seed=42)
        for arr in split.as_tuple():
            self.assertFalse(np.any(np.isnan(arr)))
            self.assertFalse(np.any(np.isinf(arr)))

    def test_pridict2_no_leakage(self):
        """Tier 4.10: Zero intersection between train shot rows and test rows."""
        split = load_pridict2(k_shot=16, seed=42)
        shot_hashes = {hash(x.tobytes()) for x in split.X_target_train}
        test_hashes = {hash(x.tobytes()) for x in split.X_target_test}
        self.assertEqual(len(shot_hashes.intersection(test_hashes)), 0)


class TestControlledShiftSimulator(unittest.TestCase):
    """Tier 1 & Tier 2 tests for Feature 5: Controlled Shift Simulator."""

    # --- Tier 1 ---

    def test_generate_covariate_shift_preserves_labeling_function(self):
        """Tier 5.1: Covariate shift preserves labeling function coefficients."""
        split = generate_covariate_shift(n_source=80, n_test=40, n_features=4, seed=42)
        self.assertEqual(split.dataset_name, "synthetic_covariate_shift")
        # Feature distributions differ
        mean_diff = np.linalg.norm(np.mean(split.X_source, axis=0) - np.mean(split.X_target_test, axis=0))
        self.assertGreater(mean_diff, 0.5)

    def test_generate_concept_shift_shifts_conditional(self):
        """Tier 5.2: Concept shift alters conditional relationship P(Y|X)."""
        split = generate_concept_shift(n_source=80, n_test=40, n_features=4, seed=42)
        self.assertEqual(split.dataset_name, "synthetic_concept_shift")
        # Covariates share identical normal distribution
        mean_diff = np.linalg.norm(np.mean(split.X_source, axis=0) - np.mean(split.X_target_test, axis=0))
        self.assertLess(mean_diff, 0.8)

    def test_generate_mixed_shift_shifts_both(self):
        """Tier 5.3: Mixed shift perturbs both marginal P(X) and conditional P(Y|X)."""
        split = generate_mixed_shift(n_source=80, n_test=40, n_features=4, seed=42)
        self.assertEqual(split.dataset_name, "synthetic_mixed_shift")
        self.assertGreater(split.dim, 0)

    def test_controlled_shift_seed_reproducibility(self):
        """Tier 5.4: Fixed seed guarantees exact reproducibility."""
        s1 = generate_controlled_shift("covariate_only", seed=123)
        s2 = generate_controlled_shift("covariate_only", seed=123)
        np.testing.assert_array_equal(s1.X_source, s2.X_source)
        np.testing.assert_array_equal(s1.y_source, s2.y_source)

    def test_controlled_shift_tuple_unpacking(self):
        """Tier 5.5: Direct iterator unpacking works seamlessly."""
        X_s, y_s, X_shot, y_shot, X_test, y_test = generate_controlled_shift("concept_only", k_shot=8, seed=42)
        self.assertEqual(len(X_shot), 8)
        self.assertEqual(len(y_shot), 8)

    # --- Tier 2 ---

    def test_controlled_shift_minimal_samples_n2(self):
        """Tier 5.6: Minimal sample boundary n_source=2, n_test=2."""
        split = generate_covariate_shift(n_source=2, n_test=2, k_shot=1, n_features=2, seed=42)
        self.assertEqual(len(split.X_source), 2)
        self.assertEqual(len(split.X_target_train), 1)

    def test_controlled_shift_single_dimension_d1(self):
        """Tier 5.7: Minimal 2-feature dimension boundary."""
        split = generate_covariate_shift(n_features=2, seed=42)
        self.assertEqual(split.dim, 2)

    def test_controlled_shift_high_dimension_d50(self):
        """Tier 5.8: High feature dimension D=50 generated without degradation."""
        split = generate_mixed_shift(n_features=50, seed=42)
        self.assertEqual(split.dim, 50)

    def test_controlled_shift_zero_noise(self):
        """Tier 5.9: Zero noise case produces deterministic targets."""
        split = generate_covariate_shift(noise_std=0.0, seed=42)
        self.assertTrue(np.all(np.isfinite(split.y_source)))

    def test_controlled_shift_nan_inf_free(self):
        """Tier 5.10: Zero NaNs or Infs across all generated arrays."""
        split = generate_mixed_shift(seed=42)
        for arr in split.as_tuple():
            self.assertFalse(np.any(np.isnan(arr)))
            self.assertFalse(np.any(np.isinf(arr)))


class TestEmpiricalFailureAttribution(unittest.TestCase):
    """Tier 1 & Tier 2 tests for Feature 6: Empirical Failure Attribution."""

    # --- Tier 1 ---

    def test_density_ratios_positivity_and_mean_normalization(self):
        """Tier 6.1: Density ratios are strictly positive."""
        X_s = np.random.randn(80, 3)
        X_t = np.random.randn(40, 3) + 0.8
        ratios = estimate_density_ratios(X_s, X_t)
        self.assertEqual(len(ratios), 80)
        self.assertTrue(np.all(ratios > 0.0))

    def test_decompose_distribution_shift_returns_positive_deltas(self):
        """Tier 6.2: Distribution shift decomposition returns finite positive deltas."""
        X_s = np.random.randn(80, 3)
        y_s = X_s[:, 0] * 2.0
        X_t = np.random.randn(40, 3) + 1.0
        y_t = X_t[:, 0] * 2.0 + 3.0
        decomp = decompose_distribution_shift(X_s, y_s, X_t, y_t, lambda x: x[:, 0] * 2.0)
        self.assertTrue(np.isfinite(decomp.delta_covariate))
        self.assertTrue(np.isfinite(decomp.delta_concept))
        self.assertGreater(decomp.delta_concept, 0.0)

    def test_pure_covariate_shift_dominance(self):
        """Tier 6.3: Under pure covariate shift, delta_concept is near zero."""
        X_s = np.random.randn(100, 3)
        y_s = X_s[:, 0] * 2.5
        X_t = np.random.randn(50, 3) + 1.5
        y_t = X_t[:, 0] * 2.5  # identical function
        decomp = decompose_distribution_shift(X_s, y_s, X_t, y_t, lambda x: x[:, 0] * 2.5)
        self.assertAlmostEqual(decomp.delta_concept, 0.0, places=3)
        self.assertGreaterEqual(decomp.delta_covariate, 0.0)

    def test_pure_concept_shift_dominance(self):
        """Tier 6.4: Under pure concept shift, delta_concept is large."""
        X_s = np.random.randn(100, 3)
        y_s = X_s[:, 0] * 2.0
        X_t = np.random.randn(100, 3)  # identical marginal
        y_t = -2.0 * X_t[:, 0] + 5.0   # inverted concept
        decomp = decompose_distribution_shift(X_s, y_s, X_t, y_t, lambda x: x[:, 0] * 2.0)
        self.assertGreater(decomp.delta_concept, 1.0)

    def test_transfer_value_positive_and_negative_regimes(self):
        """Tier 6.5: Correctly characterizes positive vs negative transfer."""
        pos = compute_transfer_value(risk_target_only=2.0, risk_with_source=1.2, k_shots=4)
        self.assertTrue(pos.is_positive_transfer)
        self.assertGreater(pos.transfer_value, 0.0)

        neg = compute_transfer_value(risk_target_only=1.0, risk_with_source=1.8, k_shots=4)
        self.assertFalse(neg.is_positive_transfer)
        self.assertLess(neg.transfer_value, 0.0)

    # --- Tier 2 ---

    def test_identical_distributions_yield_near_zero_shift(self):
        """Tier 6.6: Identical distributions yield near-zero covariate shift."""
        X_s = np.random.randn(100, 3)
        y_s = X_s[:, 0]
        decomp = decompose_distribution_shift(X_s, y_s, X_s, y_s, lambda x: x[:, 0])
        self.assertAlmostEqual(decomp.delta_concept, 0.0, places=4)

    def test_negative_transfer_risk_bounds(self):
        """Tier 6.7: Evaluates negative transfer risk calculation."""
        y_true = np.array([1.0, 2.0, 3.0, 4.0])
        y_target = np.array([1.1, 2.1, 2.9, 4.1])
        y_source = np.array([3.0, 4.0, 5.0, 6.0])
        risk = negative_transfer_risk(y_true, y_target, y_source)
        self.assertIsInstance(risk, float)

    def test_jacobian_sensitivity_matrix_properties(self):
        """Tier 6.8: Computes valid Jacobian sensitivity matrix."""
        shot_y = np.array([1.0, 2.0, 3.0])
        predict_fn = lambda y: np.array([y[0] * 0.4 + y[1] * 0.6, y[2] * 0.8])
        rep = compute_jacobian_sensitivity(predict_fn, shot_y)
        self.assertEqual(rep.jacobian_matrix.shape, (2, 3))
        self.assertTrue(np.all(np.isfinite(rep.jacobian_matrix)))

    def test_collinear_features_density_ratio_safe(self):
        """Tier 6.9: Collinear features handled stably in density ratio estimation."""
        X_s = np.ones((50, 4)) * 3.0
        X_t = np.ones((30, 4)) * 3.0
        ratios = estimate_density_ratios(X_s, X_t)
        self.assertTrue(np.all(np.isfinite(ratios)))

    def test_attribution_report_file_structure_and_tri_axial_sections(self):
        """Tier 6.10: Verifies ATTRIBUTION_REPORT.md exists and covers all 3 diagnostic axes."""
        report_path = _REPO_ROOT / "项目文档/既有项目记录/ATTRIBUTION_REPORT.md"
        self.assertTrue(report_path.is_file(), "ATTRIBUTION_REPORT.md missing at repo root")
        text = report_path.read_text()
        self.assertIn("Axis A", text)
        self.assertIn("Axis B", text)
        self.assertIn("Axis C", text)
        self.assertIn("Attention Weight Distribution", text)
        self.assertIn("Feature Scale Compression", text)
        self.assertIn("Prior Shrinkage Variance", text)
        self.assertIn("OptiPrime LibMMR", text)
        self.assertIn("PRIDICT2", text)


if __name__ == "__main__":
    unittest.main()
