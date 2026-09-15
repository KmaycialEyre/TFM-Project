# TFM Unify Next-Generation Adaptation: Benchmark Statistical Report

- **Status**: ⚠️ **INVESTIGATE**
- **Baseline Method**: `tabpfn_naive`
- **Best Next-Gen Model**: `unify_nextgen`
- **Concept Shift MAE Reduction**: `-55822.97%` (Threshold: $\ge 5.0\%$)
- **Concept Shift Spearman $\Delta$**: `-0.1117` (Threshold: $\ge +0.03$)

---

## 1. Executive Summary & Acceptance Verification

| Requirement Metric | Acceptance Threshold | Achieved by Next-Gen | Status |
|---|---|---|---|
| Concept Shift MAE Reduction | $\ge 5.0\%$ | **-55822.97%** | CHECK |
| Concept Shift Spearman $\Delta \rho$ | $\ge +0.030$ | **-0.1117** | CHECK |
| **Overall Acceptance Criterion** | **Either condition met** | **NOT MET** | **INVESTIGATE** |

---

## 2. Pairwise Comparison vs `tabpfn_naive`

| Method | Paired Runs | Wins / Losses / Ties | Mean MAE | MAE Reduction | Spearman $\rho$ | $\Delta \rho$ | $p$-value (t-test) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `unify_nextgen` | 1 | 0 / 1 / 0 | 188.4031 | -55822.97% | 0.8844 | -0.1117 | 1.0000 |

---

## 3. Mean Absolute Error (MAE) Pivot Table

Lower is better.

| dataset | k_shot | tabpfn_naive | unify_nextgen |
| --- | --- | --- | --- |
| covariate_only | 1 | 0.3369 | 188.4031 |

---

## 4. Spearman Rank Correlation ($\rho$) Pivot Table

Higher is better.

| dataset | k_shot | tabpfn_naive | unify_nextgen |
| --- | --- | --- | --- |
| covariate_only | 1 | 0.9961 | 0.8844 |

---

## 5. Per-Dataset Breakdown (Best Next-Gen vs Baseline)

Comparison for `unify_nextgen` vs `tabpfn_naive`:

| Dataset | Runs | Baseline MAE | Next-Gen MAE | MAE Reduction | Spearman $\Delta$ |
|---|:---:|:---:|:---:|:---:|:---:|
| `covariate_only` | 1 | 0.3369 | 188.4031 | -55822.97% | -0.1117 |

---

_Report generated automatically by `scripts/aggregate_results.py`._