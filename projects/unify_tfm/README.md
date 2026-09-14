# Unify TFM: Tabular Foundation Models under Distribution Shift

This project investigates how Tabular Foundation Models (TFMs, e.g., TabPFN, TabICL) can diagnose, adapt to, and generalize across diverse distribution shifts (Covariate Shift vs. Concept Shift) in low-sample (few-shot) regimes.

## Key Modules

- `diagnostics`: Quantitative tools to dissect distribution shifts (WhyShift decomposition, Transfer Value $V_{s \to t}$, Jacobian feature sensitivity).
- `adaptation`: In-context learning adaptation strategies:
  - **Balanced Floor Query Cover (BFQC)**: Quantile-balanced retrieval ensuring target context isn't swamped by source data.
  - **Domain Markers**: Relative markers ($d_{\text{src}}=0, d_{\text{shot}}=1, d_{\text{query}}=1$) and continuous shift metrics (Wasserstein/MMD distance).
  - **Prior-Regularized Attention**: Stabilization for extreme few-shot ($k \le 2$) preventing noisy attention collapse.
  - **Fallback Router**: Automated detection of negative transfer ($V_{s \to t} < 0$) with fail-safe fallback to target-only or blend.
- `benchmarks`: Standard evaluation suite covering TableShift (ACSIncome, HELOC, etc.), WhyShift, and baseline comparisons (XGBoost, FT-Transformer, TabPFN3, TabLLM).
