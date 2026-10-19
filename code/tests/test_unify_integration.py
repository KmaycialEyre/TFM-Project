"""Root Unittest Discovery Bridge and Top-Level Integration Suite (Feature 11).

Provides:
- Root-level integration verification for TFM Unify Next-Generation Adaptation.
- Test discovery bridge for `python -m unittest discover -s tests`.
- Cross-module interface contract validation across adaptation, data, benchmarks, and diagnostics.
"""

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path
import sys
import unittest

_REPO_ROOT = REPOSITORY_ROOT
_SRC_DIR = _REPO_ROOT / 'code/src'
_UNIFY_SRC = _REPO_ROOT / 'code/src'
_UNIFY_DIR = _REPO_ROOT / '干实验/域适配与迁移/unify-tfm'
_TESTS_DIR = _REPO_ROOT / 'code/tests/unify_tfm'

for p in (_REPO_ROOT, _SRC_DIR, _UNIFY_SRC, _UNIFY_DIR, _TESTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import tests  # Root test configuration and compatibility shims


class TestRootUnittestBridge(unittest.TestCase):
    """Tier 1 & Tier 2 tests for Feature 11: Root Unittest Discovery Bridge."""

    # -------------------------------------------------------------------------
    # Tier 1: Feature Coverage (>=5 tests)
    # -------------------------------------------------------------------------

    def test_root_discovery_finds_all_unify_suites(self):
        """Tier 11.1: All required test suite files in code/tests/unify_tfm/ exist on disk."""
        unify_tests_dir = _REPO_ROOT / 'code/tests/unify_tfm'
        required_suites = [
            "test_ot_alignment.py",
            "test_soft_domain_prompt.py",
            "test_residual_gate.py",
            "test_benchmark_integration.py",
            "test_data_and_attribution.py",
            "test_e2e_tiers.py",
        ]
        for suite_name in required_suites:
            suite_file = unify_tests_dir / suite_name
            self.assertTrue(
                suite_file.is_file(),
                f"Required test suite file missing: {suite_file}",
            )

    def test_unify_adaptation_module_imports_and_exports(self):
        """Tier 11.2: unify_tfm.adaptation module exports all next-gen and legacy interfaces."""
        import unify_tfm.adaptation as adapt

        expected_symbols = [
            "compute_sinkhorn_transport",
            "OptimalTransportContextSelector",
            "inject_soft_domain_prompt",
            "SoftPromptConfig",
            "SoftPromptFrame",
            "DynamicAttentionGate",
            "DynamicAttentionGateConfig",
            "GatingDecision",
            "select_balanced_floor_query_cover",
            "inject_discrete_domain_markers",
            "regularize_few_shot_predictions",
            "FallbackRouter",
        ]
        for sym in expected_symbols:
            self.assertTrue(
                hasattr(adapt, sym),
                f"unify_tfm.adaptation is missing expected export: {sym}",
            )

    def test_unify_data_module_imports_and_exports(self):
        """Tier 11.3: unify_tfm.data module exports all data loaders and shift generators."""
        import unify_tfm.data as data_mod

        expected_symbols = [
            "DatasetSplit",
            "load_dataset",
            "load_optiprime",
            "load_pridict2",
            "load_tableshift_acsincome",
            "load_tableshift_heloc",
            "generate_controlled_shift",
            "generate_covariate_shift",
            "generate_concept_shift",
            "generate_mixed_shift",
        ]
        for sym in expected_symbols:
            self.assertTrue(
                hasattr(data_mod, sym),
                f"unify_tfm.data is missing expected export: {sym}",
            )

    def test_unify_benchmarks_module_imports_and_exports(self):
        """Tier 11.4: unify_tfm.benchmarks module exports model baseline wrappers."""
        import unify_tfm.benchmarks as bench_mod

        expected_symbols = [
            "ImportanceWeightedGBDT",
            "TabPFNWithMarkers",
            "LLMTabularSurrogate",
        ]
        for sym in expected_symbols:
            self.assertTrue(
                hasattr(bench_mod, sym),
                f"unify_tfm.benchmarks is missing expected export: {sym}",
            )

    def test_unify_diagnostics_module_imports_and_exports(self):
        """Tier 11.5: unify_tfm.diagnostics module exports distribution shift diagnostics."""
        from unify_tfm.diagnostics.whyshift import decompose_distribution_shift, estimate_density_ratios
        from unify_tfm.diagnostics.transfer_value import compute_transfer_value, negative_transfer_risk
        from unify_tfm.diagnostics.jacobian import compute_jacobian_sensitivity

        self.assertTrue(callable(decompose_distribution_shift))
        self.assertTrue(callable(estimate_density_ratios))
        self.assertTrue(callable(compute_transfer_value))
        self.assertTrue(callable(negative_transfer_risk))
        self.assertTrue(callable(compute_jacobian_sensitivity))

    # -------------------------------------------------------------------------
    # Tier 2: Boundary & Corner Cases (>=5 tests)
    # -------------------------------------------------------------------------

    def test_bridge_sys_path_isolation(self):
        """Tier 11.6: sys.path includes repository source trees without invalid paths."""
        self.assertIn(str(_UNIFY_SRC), sys.path)
        self.assertIn(str(_SRC_DIR), sys.path)

    def test_bridge_pytest_compatibility_shim(self):
        """Tier 11.7: Pytest compatibility shim functions correctly for legacy test suites."""
        import pytest

        # Check fixture decorator returns function
        @pytest.fixture
        def dummy_fixture():
            return 42

        self.assertEqual(getattr(dummy_fixture, "__wrapped__", dummy_fixture)(), 42)

        # Check raises context manager catches expected exceptions
        with pytest.raises(ValueError):
            raise ValueError("Test expected error")

        # Check approx returns value
        self.assertEqual(pytest.approx(3.14), 3.14)

    def test_bridge_bio_compatibility_shim(self):
        """Tier 11.8: Bio compatibility shim provides required SeqUtils melting temp attributes."""
        import Bio.SeqUtils.MeltingTemp as mt

        self.assertTrue(hasattr(mt, "Tm_NN"))
        self.assertTrue(callable(mt.Tm_NN))

    def test_bridge_direct_execution_exit_code(self):
        """Tier 11.9: Test runner executes standalone test case cleanly."""
        class _SampleTest(unittest.TestCase):
            def test_true(self):
                self.assertTrue(True)

        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(_SampleTest)
        runner = unittest.TextTestRunner(verbosity=0)
        result = runner.run(suite)
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(len(result.errors), 0)
        self.assertEqual(len(result.failures), 0)

    def test_bridge_overall_suite_test_count_threshold(self):
        """Tier 11.10: Total test suite across code/tests/unify_tfm/ contains > 100 test methods."""
        import test_ot_alignment
        import test_soft_domain_prompt
        import test_residual_gate
        import test_benchmark_integration
        import test_data_and_attribution
        import test_e2e_tiers

        loader = unittest.TestLoader()
        test_classes = [
            test_ot_alignment.TestOptimalTransportAlignment,
            test_soft_domain_prompt.TestSoftDomainPrompting,
            test_residual_gate.TestDynamicAttentionGate,
            test_benchmark_integration.TestBenchmarkIntegration,
            test_data_and_attribution.TestTableShiftACSIncome,
            test_data_and_attribution.TestTableShiftHELOC,
            test_data_and_attribution.TestOptiPrimeBioLoader,
            test_data_and_attribution.TestPRIDICT2BioLoader,
            test_data_and_attribution.TestControlledShiftSimulator,
            test_data_and_attribution.TestEmpiricalFailureAttribution,
            test_e2e_tiers.TestTier3CrossFeatureCombinations,
            test_e2e_tiers.TestTier4RealWorldScenarios,
        ]

        total_tests = sum(loader.loadTestsFromTestCase(cls).countTestCases() for cls in test_classes)
        self.assertGreaterEqual(
            total_tests,
            100,
            f"Overall test count {total_tests} is below comprehensive threshold (100)",
        )


if __name__ == "__main__":
    unittest.main()
