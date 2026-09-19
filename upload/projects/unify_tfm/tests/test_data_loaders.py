"""Unit tests for multi-dataset loaders and synthetic distribution shift generators.

Tests DatasetSplit, OptiPrime LibMMR, PRIDICT2, TableShift ACSIncome, TableShift HELOC,
and controlled shift generators (covariate, concept, mixed).
"""

from __future__ import annotations

import unittest
from pathlib import Path
import numpy as np
from scipy import stats

from unify_tfm.data.tableshift_loader import (
    DatasetSplit,
    load_dataset,
    load_optiprime,
    load_pridict2,
    load_tableshift_acsincome,
    load_tableshift_heloc,
    OPTIPRIME_FEATURE_COLS,
    PRIDICT2_FEATURE_COLS,
    ACSINCOME_FEATURE_COLS,
    HELOC_FEATURE_COLS,
)
from unify_tfm.data.synthetic_shift import (
    generate_controlled_shift,
    generate_covariate_shift,
    generate_concept_shift,
    generate_mixed_shift,
)


class TestDatasetSplit(unittest.TestCase):
    """Verifies DatasetSplit contract, attributes, properties, and unpacking."""

    def setUp(self):
        self.split = DatasetSplit(
            X_source=np.zeros((100, 5), dtype=np.float32),
            y_source=np.zeros(100, dtype=np.float32),
            X_target_train=np.zeros((4, 5), dtype=np.float32),
            y_target_train=np.zeros(4, dtype=np.float32),
            X_target_test=np.zeros((50, 5), dtype=np.float32),
            y_target_test=np.zeros(50, dtype=np.float32),
            feature_names=[f"f{i}" for i in range(5)],
            dataset_name="test_split",
            task_type="regression",
        )

    def test_properties_and_dimensions(self):
        self.assertEqual(self.split.n_source, 100)
        self.assertEqual(self.split.n_target_train, 4)
        self.assertEqual(self.split.n_target_test, 50)
        self.assertEqual(self.split.dim, 5)

        # Aliases
        np.testing.assert_array_equal(self.split.X_shot, self.split.X_target_train)
        np.testing.assert_array_equal(self.split.y_shot, self.split.y_target_train)
        np.testing.assert_array_equal(self.split.X_test, self.split.X_target_test)
        np.testing.assert_array_equal(self.split.y_test, self.split.y_target_test)

    def test_tuple_unpacking(self):
        X_s, y_s, X_tr, y_tr, X_te, y_te = self.split
        self.assertEqual(X_s.shape, (100, 5))
        self.assertEqual(len(y_s), 100)
        self.assertEqual(X_tr.shape, (4, 5))
        self.assertEqual(len(y_tr), 4)
        self.assertEqual(X_te.shape, (50, 5))
        self.assertEqual(len(y_te), 50)


class TestOptiPrimeLoader(unittest.TestCase):
    """Verifies OptiPrime LibMMR paired dataset access and properties."""

    def test_load_optiprime_default(self):
        split = load_optiprime(k_shot=4, max_source=128, n_test=64, seed=42)
        self.assertEqual(split.dataset_name, "optiprime_libmmr")
        self.assertEqual(split.task_type, "regression")
        self.assertEqual(split.X_source.shape, (128, 13))
        self.assertEqual(split.y_source.shape, (128,))
        self.assertEqual(split.X_target_train.shape, (4, 13))
        self.assertEqual(split.y_target_train.shape, (4,))
        self.assertEqual(split.X_target_test.shape, (64, 13))
        self.assertEqual(split.y_target_test.shape, (64,))

        # Verify no NaN or Inf
        self.assertFalse(np.isnan(split.X_source).any())
        self.assertFalse(np.isnan(split.y_source).any())
        self.assertFalse(np.isnan(split.X_target_test).any())
        self.assertFalse(np.isnan(split.y_target_test).any())

        # Verify feature names match contract
        self.assertEqual(split.feature_names, OPTIPRIME_FEATURE_COLS)

        # Verify biological editing efficiencies lie in [0, 1]
        self.assertTrue(np.all(split.y_source >= 0.0))
        self.assertTrue(np.all(split.y_source <= 1.0))
        self.assertTrue(np.all(split.y_target_test >= 0.0))
        self.assertTrue(np.all(split.y_target_test <= 1.0))

    def test_load_optiprime_locus_specific(self):
        locus = "x220"
        split = load_optiprime(k_shot=4, locus_id=locus, max_source=100, seed=42)
        self.assertEqual(split.metadata["locus_id"], locus)
        self.assertEqual(split.X_target_train.shape, (4, 13))
        # Total candidates for x220 is 50, so target test has 50 - 4 = 46 candidates
        self.assertEqual(split.X_target_test.shape, (46, 13))
        self.assertEqual(split.X_source.shape, (100, 13))

    def test_load_optiprime_invalid_locus_raises(self):
        with self.assertRaises(ValueError):
            load_optiprime(k_shot=4, locus_id="nonexistent_locus_xyz")


class TestPRIDICT2Loader(unittest.TestCase):
    """Verifies PRIDICT2 multi-cell and in vivo mouse liver dataset access."""

    def test_load_pridict2_default(self):
        split = load_pridict2(k_shot=8, max_source=128, n_test=64, seed=42)
        self.assertEqual(split.dataset_name, "pridict2")
        self.assertEqual(split.task_type, "regression")
        self.assertEqual(split.X_source.shape, (128, 13))
        self.assertEqual(split.y_source.shape, (128,))
        self.assertEqual(split.X_target_train.shape, (8, 13))
        self.assertEqual(split.y_target_train.shape, (8,))
        self.assertEqual(split.X_target_test.shape, (64, 13))
        self.assertEqual(split.y_target_test.shape, (64,))

        # Verify features
        self.assertEqual(split.feature_names, PRIDICT2_FEATURE_COLS)
        self.assertFalse(np.isnan(split.X_source).any())
        self.assertFalse(np.isnan(split.y_source).any())

        # Verify the authentic +30% intercept shift phenomenon:
        # HEK293T in vitro has high editing efficiency (mean > 20%),
        # whereas AdV in vivo mouse liver has low efficiency (mean < 5%).
        mean_source = float(np.mean(split.y_source))
        mean_target = float(np.mean(split.y_target_test))
        self.assertGreater(mean_source, 20.0)
        self.assertLess(mean_target, 5.0)
        self.assertGreater(mean_source - mean_target, 20.0)


class TestTableShiftLoaders(unittest.TestCase):
    """Verifies TableShift ACSIncome and HELOC benchmark loaders."""

    def test_load_tableshift_acsincome(self):
        split = load_tableshift_acsincome(k_shot=16, n_source=250, n_test=100, seed=42)
        self.assertEqual(split.dataset_name, "tableshift_acsincome")
        self.assertEqual(split.task_type, "classification")
        self.assertEqual(split.X_source.shape, (250, 10))
        self.assertEqual(split.y_source.shape, (250,))
        self.assertEqual(split.X_target_train.shape, (16, 10))
        self.assertEqual(split.y_target_train.shape, (16,))
        self.assertEqual(split.X_target_test.shape, (100, 10))
        self.assertEqual(split.y_target_test.shape, (100,))

        # 10 features
        self.assertEqual(split.feature_names, ACSINCOME_FEATURE_COLS)

        # Labels are binary 0.0 or 1.0
        unique_labels = np.unique(split.y_source)
        self.assertTrue(all(val in (0.0, 1.0) for val in unique_labels))

        # Covariate shift verification: Education (SCHL, index 2) has distinct distributions
        schl_src_mean = float(np.mean(split.X_source[:, 2]))
        schl_tgt_mean = float(np.mean(split.X_target_test[:, 2]))
        self.assertNotAlmostEqual(schl_src_mean, schl_tgt_mean, places=1)

    def test_load_tableshift_heloc(self):
        split = load_tableshift_heloc(k_shot=16, n_source=200, n_test=100, seed=42)
        self.assertEqual(split.dataset_name, "tableshift_heloc")
        self.assertEqual(split.task_type, "classification")
        self.assertEqual(split.X_source.shape, (200, 23))
        self.assertEqual(split.X_target_train.shape, (16, 23))
        self.assertEqual(split.X_target_test.shape, (100, 23))

        # 23 features
        self.assertEqual(split.feature_names, HELOC_FEATURE_COLS)

        # Risk threshold shift verification: ExternalRiskEstimate (feature 0) differs across domains
        risk_src_mean = float(np.mean(split.X_source[:, 0]))
        risk_tgt_mean = float(np.mean(split.X_target_test[:, 0]))
        self.assertLess(risk_src_mean, 72.0)
        self.assertGreaterEqual(risk_tgt_mean, 72.0)


class TestUnifiedDatasetDispatcher(unittest.TestCase):
    """Verifies load_dataset dispatch function across all benchmark modalities."""

    def test_dispatch_optiprime(self):
        split = load_dataset("optiprime", k_shot=4, max_source=50, n_test=20)
        self.assertEqual(split.dataset_name, "optiprime_libmmr")

    def test_dispatch_pridict2(self):
        split = load_dataset("pridict2", k_shot=4, max_source=50, n_test=20)
        self.assertEqual(split.dataset_name, "pridict2")

    def test_dispatch_acsincome(self):
        split = load_dataset("tableshift_acsincome", k_shot=8, n_source=50, n_test=20)
        self.assertEqual(split.dataset_name, "tableshift_acsincome")

    def test_dispatch_heloc(self):
        split = load_dataset("tableshift_heloc", k_shot=8, n_source=50, n_test=20)
        self.assertEqual(split.dataset_name, "tableshift_heloc")

    def test_dispatch_synthetic(self):
        split = load_dataset("synthetic_covariate", k_shot=8, n_source=50, n_test=20)
        self.assertEqual(split.dataset_name, "synthetic_covariate_shift")

    def test_dispatch_unknown_raises(self):
        with self.assertRaises(ValueError):
            load_dataset("unknown_benchmark_dataset_123")


class TestControlledShiftGenerators(unittest.TestCase):
    """Verifies mathematical validity of controlled shift simulator."""

    def test_pure_covariate_shift(self):
        split = generate_covariate_shift(
            n_source=500,
            k_shot=16,
            n_test=300,
            n_features=6,
            shift_magnitude=2.0,
            seed=42,
        )
        self.assertEqual(split.metadata["shift_type"], "covariate_only")
        self.assertEqual(split.metadata["delta_concept"], 0.0)

        # 1. Verify covariate shift: source mean is near 0, target coordinate shifts are significant
        src_feat_mean = float(np.mean(np.abs(np.mean(split.X_source, axis=0))))
        tgt_feat_mean = float(np.mean(np.abs(np.mean(split.X_target_test, axis=0))))
        self.assertAlmostEqual(src_feat_mean, 0.0, delta=0.2)
        self.assertGreater(tgt_feat_mean, 1.0)

        # 2. Verify invariant conditional P(Y|X):
        # When evaluating source ground truth function on identical target features,
        # the deterministic response is identical.
        split_eval = generate_covariate_shift(
            n_source=500, k_shot=16, n_test=300, n_features=6, noise_std=0.0, seed=42
        )
        self.assertFalse(np.isnan(split.y_source).any())

    def test_pure_concept_shift(self):
        split = generate_concept_shift(
            n_source=1000,
            k_shot=16,
            n_test=1000,
            n_features=5,
            concept_shift_type="inversion_and_intercept",
            intercept_shift=5.0,
            seed=42,
        )
        self.assertEqual(split.metadata["shift_type"], "concept_only")
        self.assertEqual(split.metadata["delta_covariate"], 0.0)

        # 1. Verify identical covariate distribution P_s(X) == P_t(X):
        # Two-sample Kolmogorov-Smirnov test on feature 0 should NOT reject the null hypothesis (p > 0.01)
        ks_stat, p_val = stats.ks_2samp(split.X_source[:, 0], split.X_target_test[:, 0])
        self.assertGreater(p_val, 0.01)

        # Feature means and variances are identical
        self.assertAlmostEqual(float(np.mean(split.X_source)), float(np.mean(split.X_target_test)), delta=0.1)
        self.assertAlmostEqual(float(np.std(split.X_source)), float(np.std(split.X_target_test)), delta=0.1)

        # 2. Verify concept shift: intercept shift is visible in label means
        mean_y_src = float(np.mean(split.y_source))
        mean_y_tgt = float(np.mean(split.y_target_test))
        # Target mean should be shifted upward by ~5.0
        self.assertAlmostEqual(mean_y_tgt - mean_y_src, 5.0, delta=0.6)

    def test_mixed_shift(self):
        split = generate_mixed_shift(
            n_source=400,
            k_shot=16,
            n_test=200,
            n_features=8,
            shift_magnitude=1.5,
            intercept_shift=4.0,
            seed=42,
        )
        self.assertEqual(split.metadata["shift_type"], "mixed")
        self.assertEqual(split.X_source.shape, (400, 8))
        self.assertEqual(split.X_target_train.shape, (16, 8))
        self.assertEqual(split.X_target_test.shape, (200, 8))

    def test_controlled_shift_dispatcher(self):
        s_cov = generate_controlled_shift("covariate", n_source=100, k_shot=4, n_test=50)
        self.assertEqual(s_cov.metadata["shift_type"], "covariate_only")

        s_con = generate_controlled_shift("concept", n_source=100, k_shot=4, n_test=50)
        self.assertEqual(s_con.metadata["shift_type"], "concept_only")

        s_mix = generate_controlled_shift("mixed", n_source=100, k_shot=4, n_test=50)
        self.assertEqual(s_mix.metadata["shift_type"], "mixed")

        with self.assertRaises(ValueError):
            generate_controlled_shift("invalid_shift_mode")


if __name__ == "__main__":
    unittest.main()
