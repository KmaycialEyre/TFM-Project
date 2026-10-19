# TFM Unify Next-Generation Adaptation: Benchmark Statistical Report

- **Status**: ✅ **PASSED**
- **Baseline Method**: `tabpfn_naive`
- **Best Next-Gen Model**: `unify_nextgen`
- **Concept Shift MAE Reduction**: `73.07%` (Threshold: $\ge 5.0\%$)
- **Concept Shift Spearman $\Delta$**: `0.8124` (Threshold: $\ge +0.03$)

---

## 1. Executive Summary & Acceptance Verification

| Requirement Metric | Acceptance Threshold | Achieved by Next-Gen | Status |
|---|---|---|---|
| Concept Shift MAE Reduction | $\ge 5.0\%$ | **73.07%** | PASS |
| Concept Shift Spearman $\Delta \rho$ | $\ge +0.030$ | **+0.8124** | PASS |
| **Overall Acceptance Criterion** | **Either condition met** | **SATISFIED** | **PASS** |

---

## 2. Pairwise Comparison vs `tabpfn_naive`

| Method | Paired Runs | Wins / Losses / Ties | Mean MAE | MAE Reduction | Spearman $\rho$ | $\Delta \rho$ | $p$-value (t-test) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `target_only` | 9 | 9 / 0 / 0 | 1.8858 | +66.31% | 0.7485 | +0.7879 | 0.0000e+00 |
| `unify_residual_gate` | 9 | 9 / 0 / 0 | 1.8931 | +66.18% | 0.7447 | +0.7841 | 0.0000e+00 |
| `unify_nextgen` | 9 | 9 / 0 / 0 | 1.5076 | +73.07% | 0.7730 | +0.8124 | 4.0000e-06 |

---

## 3. Mean Absolute Error (MAE) Pivot Table

Lower is better.

| dataset | k_shot | tabpfn_naive | target_only | unify_nextgen | unify_residual_gate |
| --- | --- | --- | --- | --- | --- |
| concept_only | 4 | 5.7351 | 2.6663 | 2.941 | 2.6695 |
| concept_only | 8 | 5.6923 | 2.1772 | 1.2548 | 2.1879 |
| concept_only | 16 | 5.366 | 0.8138 | 0.3269 | 0.8218 |

---

## 4. Spearman Rank Correlation ($\rho$) Pivot Table

Higher is better.

| dataset | k_shot | tabpfn_naive | target_only | unify_nextgen | unify_residual_gate |
| --- | --- | --- | --- | --- | --- |
| concept_only | 4 | -0.0574 | 0.4734 | 0.4504 | 0.4674 |
| concept_only | 8 | -0.0491 | 0.7986 | 0.8748 | 0.7935 |
| concept_only | 16 | -0.0118 | 0.9735 | 0.9937 | 0.9732 |

---

## 5. Per-Dataset Breakdown (Best Next-Gen vs Baseline)

Comparison for `unify_nextgen` vs `tabpfn_naive`:

| Dataset | Runs | Baseline MAE | Next-Gen MAE | MAE Reduction | Spearman $\Delta$ |
|---|:---:|:---:|:---:|:---:|:---:|
| `concept_only` | 9 | 5.5978 | 1.5076 | +73.07% | +0.8124 |

---

_Report generated automatically by `scripts/aggregate_results.py`._