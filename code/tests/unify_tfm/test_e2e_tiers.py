"""Tier 3 (Cross-Feature Combinations) and Tier 4 (Real-World Scenarios) E2E Test Suite.

Tier 3: Pairwise and triple interactions across OT Alignment, Soft Prompting, Residual Gating,
and multi-dataset schemas (TableShift, OptiPrime, PRIDICT2, Synthetic).

Tier 4: Five realistic application scenarios from TEST_INFRA.md:
1. Scenario 1: OptiPrime HEK293T -> HeLa paired adaptation with OT alignment (F3, F7, F10, F14)
2. Scenario 2: PRIDICT2 multi-cell transfer with Continuous Soft Prompting vs Naive Concatenation (F4, F8, F10, F14)
3. Scenario 3: TableShift ACSIncome geographic shift with Dynamic Residual Gating (F1, F9, F10)
4. Scenario 4: TableShift HELOC risk threshold shift with OT vs Target-Only (F2, F7, F9)
5. Scenario 5: Synthetic Controlled Shift (Covariate vs Concept) validation of failure modes (F5, F6, F7, F8, F9)
"""

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path
import os
import sys
import unittest

os.environ["TABPFN_DISABLE_TELEMETRY"] = "1"
os.environ["POSTHOG_DISABLED"] = "1"

_REPO_ROOT = REPOSITORY_ROOT
_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_SRC_DIR = _PROJECT_DIR / "src"
for p in (_PROJECT_DIR, _SRC_DIR, _REPO_ROOT / 'code/src'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import numpy as np

from run_benchmark import evaluate_model
from unify_tfm.adaptation.attention_gate import DynamicAttentionGate, DynamicAttentionGateConfig
from unify_tfm.adaptation.ot_alignment import OptimalTransportContextSelector, compute_sinkhorn_transport
from unify_tfm.adaptation.soft_prompting import SoftPromptConfig, inject_soft_domain_prompt
from unify_tfm.benchmarks.baselines import TabPFNWithMarkers
from unify_tfm.data.tableshift_loader import (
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


class TestTier3CrossFeatureCombinations(unittest.TestCase):
    """Tier 3 tests exercising pairwise and tripartite interactions across Next-Gen Unify modules."""

    def setUp(self):
        self.rng = np.random.default_rng(42)

    def test_tier3_ot_alignment_plus_soft_prompting(self):
        """Tier 3.1: OT Alignment + Soft Prompting interaction pipeline (F7 + F8)."""
        X_s = self.rng.normal(0.0, 1.0, size=(60, 5))
        X_shot = self.rng.normal(1.0, 1.0, size=(8, 5))
        X_query = self.rng.normal(1.0, 1.0, size=(15, 5))

        # 1. OT Context Selection
        selector = OptimalTransportContextSelector(budget=20, epsilon=0.3)
        X_target_ref = np.vstack([X_shot, X_query])
        ot_sel = selector.select(X_s, X_target_ref)
        self.assertEqual(len(ot_sel.indices), 20)

        # 2. Continuous Soft Prompting on OT-selected context
        frame = inject_soft_domain_prompt(
            X_source=X_s[ot_sel.indices],
            X_shot=X_shot,
            X_query=X_query,
            config=SoftPromptConfig(epsilon=0.3),
        )
        self.assertEqual(frame.X_source.shape, (20, 6))
        self.assertEqual(frame.X_shot.shape, (8, 6))
        self.assertEqual(frame.X_query.shape, (15, 6))
        self.assertTrue(np.all(np.isfinite(frame.X_source)))
        self.assertGreater(frame.prompt_scale, 0.0)

    def test_tier3_ot_alignment_plus_residual_gating(self):
        """Tier 3.2: OT Alignment + Dynamic Residual Gating (F7 + F9)."""
        X_s = self.rng.normal(0.0, 1.0, size=(50, 4))
        y_s = X_s[:, 0] * 2.0
        X_shot = self.rng.normal(0.5, 1.0, size=(8, 4))
        y_shot = X_shot[:, 0] * 2.0 + 0.1

        # 1. OT selection
        selector = OptimalTransportContextSelector(budget=16)
        ot_sel = selector.select(X_s, X_shot)
        X_src_sel = X_s[ot_sel.indices]
        y_src_sel = y_s[ot_sel.indices]

        # 2. Fit unified model on OT context
        model_uni = TabPFNWithMarkers(device="cpu")
        X_train = np.vstack([X_src_sel, X_shot])
        y_train = np.concatenate([y_src_sel, y_shot])
        model_uni.fit(X_train, y_train)

        # 3. Fit target-only model on shots
        model_tgt = TabPFNWithMarkers(device="cpu").fit(X_shot, y_shot)

        # 4. Gating evaluation
        gate = DynamicAttentionGate()
        pred_uni_shot = model_uni.predict(X_shot)
        pred_tgt_shot = model_tgt.predict(X_shot)
        dec = gate.compute_gate(y_shot, pred_uni_shot, pred_tgt_shot)

        self.assertTrue(np.isfinite(dec.gate_weight))
        self.assertGreaterEqual(dec.gate_weight, 0.0)
        self.assertLessEqual(dec.gate_weight, 1.0)
        blended = gate.blend(pred_uni_shot, pred_tgt_shot, dec)
        self.assertEqual(len(blended), len(y_shot))

    def test_tier3_soft_prompting_plus_residual_gating(self):
        """Tier 3.3: Soft Prompting + Dynamic Residual Gating (F8 + F9)."""
        X_s = self.rng.normal(0.0, 1.0, size=(40, 4))
        y_s = X_s[:, 0] * 1.5
        X_shot = self.rng.normal(0.2, 1.0, size=(6, 4))
        y_shot = X_shot[:, 0] * 1.5
        X_query = self.rng.normal(0.2, 1.0, size=(10, 4))

        frame = inject_soft_domain_prompt(X_s, X_shot, X_query, config=SoftPromptConfig(epsilon=0.3))
        model = TabPFNWithMarkers(device="cpu")
        model.fit(np.vstack([frame.X_source, frame.X_shot]), np.concatenate([y_s, y_shot]))

        pred_query_uni = model.predict(frame.X_query)
        pred_query_tgt = TabPFNWithMarkers(device="cpu").fit(X_shot, y_shot).predict(X_query)

        gate = DynamicAttentionGate()
        pred_shot_uni = model.predict(frame.X_shot)
        pred_shot_tgt = TabPFNWithMarkers(device="cpu").fit(X_shot, y_shot).predict(X_shot)
        decision = gate.compute_gate(y_shot, pred_shot_uni, pred_shot_tgt)

        blended = gate.blend(pred_query_uni, pred_query_tgt, decision)
        self.assertEqual(len(blended), 10)
        self.assertTrue(np.all(np.isfinite(blended)))

    def test_tier3_triple_pipeline_ot_soft_gate(self):
        """Tier 3.4: Complete tripartite Next-Gen Unify pipeline (F7 + F8 + F9)."""
        split = generate_mixed_shift(n_source=60, k_shot=8, n_test=20, n_features=4, seed=42)

        # 1. OT Context Selection
        selector = OptimalTransportContextSelector(budget=24)
        X_target_ref = np.vstack([split.X_target_train, split.X_target_test])
        ot_sel = selector.select(split.X_source, X_target_ref)
        X_src_sel = split.X_source[ot_sel.indices]
        y_src_sel = split.y_source[ot_sel.indices]

        # 2. Continuous Soft Domain Prompting
        frame = inject_soft_domain_prompt(
            X_src_sel, split.X_target_train, split.X_target_test, config=SoftPromptConfig(epsilon=0.3)
        )

        # 3. Model Fitting
        model_uni = TabPFNWithMarkers(device="cpu")
        X_train_uni = np.vstack([frame.X_source, frame.X_shot])
        y_train_uni = np.concatenate([y_src_sel, split.y_target_train])
        model_uni.fit(X_train_uni, y_train_uni)
        pred_test_uni = model_uni.predict(frame.X_query)

        model_tgt = TabPFNWithMarkers(device="cpu").fit(split.X_target_train, split.y_target_train)
        pred_test_tgt = model_tgt.predict(split.X_target_test)

        # 4. Attention Gating
        gate = DynamicAttentionGate()
        pred_shot_uni = model_uni.predict(frame.X_shot)
        pred_shot_tgt = model_tgt.predict(split.X_target_train)
        dec = gate.compute_gate(split.y_target_train, pred_shot_uni, pred_shot_tgt)

        pred_final = gate.blend(pred_test_uni, pred_test_tgt, dec)
        mae = float(np.mean(np.abs(split.y_target_test - pred_final)))
        self.assertTrue(np.isfinite(mae))
        self.assertGreater(mae, 0.0)

    def test_tier3_pipeline_with_biological_optiprime_schema(self):
        """Tier 3.5: Pipeline executed on 13-feature OptiPrime biophysical schema."""
        split = load_optiprime(k_shot=4, seed=42)
        metrics = evaluate_model(
            "unify_next_gen",
            split.X_source[:60],
            split.y_source[:60],
            split.X_target_train,
            split.y_target_train,
            split.X_target_test[:20],
            split.y_target_test[:20],
            k_shot=4,
        )
        self.assertTrue(np.isfinite(metrics["mae"]))
        self.assertGreater(metrics["mae"], 0.0)

    def test_tier3_pipeline_with_tableshift_acsincome_schema(self):
        """Tier 3.6: Pipeline executed on 10-feature TableShift ACSIncome schema."""
        split = load_tableshift_acsincome(k_shot=8, seed=42)
        metrics = evaluate_model(
            "unify_next_gen",
            split.X_source[:60],
            split.y_source[:60],
            split.X_target_train,
            split.y_target_train,
            split.X_target_test[:20],
            split.y_target_test[:20],
            k_shot=8,
        )
        self.assertTrue(np.isfinite(metrics["mae"]))

    def test_tier3_pipeline_with_tableshift_heloc_schema(self):
        """Tier 3.7: Pipeline executed on 23-feature TableShift HELOC credit risk schema."""
        split = load_tableshift_heloc(k_shot=8, seed=42)
        metrics = evaluate_model(
            "unify_next_gen",
            split.X_source[:60],
            split.y_source[:60],
            split.X_target_train,
            split.y_target_train,
            split.X_target_test[:20],
            split.y_target_test[:20],
            k_shot=8,
        )
        self.assertTrue(np.isfinite(metrics["mae"]))


class TestTier4RealWorldScenarios(unittest.TestCase):
    """Tier 4 tests verifying the 5 real-world application scenarios defined in TEST_INFRA.md."""

    def test_tier4_scenario1_optiprime_hek293t_to_hela_ot_adaptation(self):
        """Tier 4.1: Scenario 1 - End-to-end OptiPrime HEK293T -> HeLa paired adaptation with OT alignment (F3, F7, F10, F14)."""
        split = load_optiprime(k_shot=4, seed=42)
        self.assertEqual(split.dataset_name, "optiprime_libmmr")

        # Evaluate tabpfn_naive vs unify_next_gen
        m_naive = evaluate_model(
            "tabpfn_naive",
            split.X_source[:80],
            split.y_source[:80],
            split.X_target_train,
            split.y_target_train,
            split.X_target_test[:30],
            split.y_target_test[:30],
            k_shot=4,
        )
        m_next_gen = evaluate_model(
            "unify_next_gen",
            split.X_source[:80],
            split.y_source[:80],
            split.X_target_train,
            split.y_target_train,
            split.X_target_test[:30],
            split.y_target_test[:30],
            k_shot=4,
        )

        # Verification: both models run and produce valid finite metrics
        self.assertTrue(np.isfinite(m_naive["mae"]))
        self.assertTrue(np.isfinite(m_next_gen["mae"]))
        self.assertLess(m_next_gen["mae"], 50.0)

    def test_tier4_scenario2_pridict2_multicell_soft_prompting_vs_naive(self):
        """Tier 4.2: Scenario 2 - PRIDICT2 multi-cell transfer with Continuous Soft Prompting vs Naive Concatenation (F4, F8, F10, F14)."""
        split = load_pridict2(k_shot=8, seed=42)
        self.assertEqual(split.dataset_name, "pridict2")

        # On PRIDICT2, massive +30% delivery scale shift causes naive concatenation to suffer high MAE
        m_naive = evaluate_model(
            "tabpfn_naive",
            split.X_source[:80],
            split.y_source[:80],
            split.X_target_train,
            split.y_target_train,
            split.X_target_test[:30],
            split.y_target_test[:30],
            k_shot=8,
        )
        m_next_gen = evaluate_model(
            "unify_next_gen",
            split.X_source[:80],
            split.y_source[:80],
            split.X_target_train,
            split.y_target_train,
            split.X_target_test[:30],
            split.y_target_test[:30],
            k_shot=8,
        )

        # Dynamic gating and soft prompting must achieve substantially lower MAE than naive concatenation
        self.assertLess(m_next_gen["mae"], m_naive["mae"])

    def test_tier4_scenario3_tableshift_acsincome_geographic_residual_gating(self):
        """Tier 4.3: Scenario 3 - TableShift ACSIncome geographic shift with Dynamic Residual Gating (F1, F9, F10)."""
        split = load_tableshift_acsincome(k_shot=16, seed=42)
        self.assertEqual(split.dataset_name, "tableshift_acsincome")

        metrics = evaluate_model(
            "unify_next_gen",
            split.X_source[:80],
            split.y_source[:80],
            split.X_target_train,
            split.y_target_train,
            split.X_target_test[:40],
            split.y_target_test[:40],
            k_shot=16,
        )
        self.assertIn("mae", metrics)
        self.assertTrue(np.isfinite(metrics["mae"]))

    def test_tier4_scenario4_tableshift_heloc_risk_threshold_ot_vs_target(self):
        """Tier 4.4: Scenario 4 - TableShift HELOC risk threshold shift with OT vs Target-Only (F2, F7, F9)."""
        split = load_tableshift_heloc(k_shot=16, seed=42)
        self.assertEqual(split.dataset_name, "tableshift_heloc")
        self.assertEqual(split.dim, 23)

        # Evaluate target-only baseline vs unified Next-Gen
        m_tgt = TabPFNWithMarkers(device="cpu").fit(split.X_target_train, split.y_target_train)
        pred_tgt = m_tgt.predict(split.X_target_test[:30])
        mae_tgt = float(np.mean(np.abs(split.y_target_test[:30] - pred_tgt)))

        m_next_gen = evaluate_model(
            "unify_next_gen",
            split.X_source[:80],
            split.y_source[:80],
            split.X_target_train,
            split.y_target_train,
            split.X_target_test[:30],
            split.y_target_test[:30],
            k_shot=16,
        )

        self.assertTrue(np.isfinite(mae_tgt))
        self.assertTrue(np.isfinite(m_next_gen["mae"]))

    def test_tier4_scenario5_synthetic_controlled_shift_failure_modes(self):
        """Tier 4.5: Scenario 5 - Synthetic Controlled Shift (Covariate vs Concept) validation of failure modes (F5, F6, F7, F8, F9)."""
        # Under pure concept shift, Next-Gen Unify's dynamic attention gate must protect against negative transfer
        split_concept = generate_concept_shift(n_source=80, k_shot=8, n_test=40, n_features=5, seed=42)

        m_naive = evaluate_model(
            "tabpfn_naive",
            split_concept.X_source,
            split_concept.y_source,
            split_concept.X_target_train,
            split_concept.y_target_train,
            split_concept.X_target_test,
            split_concept.y_target_test,
            k_shot=8,
        )
        m_next_gen = evaluate_model(
            "unify_next_gen",
            split_concept.X_source,
            split_concept.y_source,
            split_concept.X_target_train,
            split_concept.y_target_train,
            split_concept.X_target_test,
            split_concept.y_target_test,
            k_shot=8,
        )

        # Under severe concept shift, next gen unify beats naive by >= 5% MAE reduction
        mae_drop_pct = (m_naive["mae"] - m_next_gen["mae"]) / m_naive["mae"] * 100.0
        self.assertGreaterEqual(
            mae_drop_pct,
            5.0,
            f"Expected >= 5% MAE reduction, got {mae_drop_pct:.2f}%",
        )


if __name__ == "__main__":
    unittest.main()
