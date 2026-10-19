# Unify TFM: Tabular Foundation Models under Distribution Shift

## Run the measured GPU benchmark

From the repository root:

```bash
python 干实验/域适配与迁移/unify-tfm/run_real_benchmark.py --output results/ --gpus 0 1 2
```

The default input is the existing OptiPrime Supplementary Table 4 workbook
(`--data` overrides it). The runner uses real paired HEK293T PE2 and HeLa PE2
measurements, with percentages as the outcome unit. It holds out 25% of whole
spacer-target groups from both source training and target adaptation. Seeds
42, 123 and 456 generate nested 1/2/4/8/16-shot adaptation sets. All held-out rows
are evaluated. The source context budget is 512 for every TabPFN transfer method;
the importance-weighted tree baseline uses the full permitted source partition.
BFQC may inspect unlabeled query features when selecting source rows.

The nine methods are importance-weighted GBDT, target-only TabPFN, concatenated
source/target TabPFN, the original BFQC with domain markers and prior regularization,
plain domain markers, OT selection, continuous soft prompting, residual gating,
and the combined next-generation method. Gates use four-fold group-disjoint
validation within the observed target shots. Each validation group's target outcomes are excluded
from its prediction context. One/two-shot gating recipes retain the new
method's target-anchored scale correction and shrinkage. All selection and gate
diagnostics are exported. No tree-model substitution occurs in this real runner.
Results include actual Spearman rank correlation, per-row predictions, complete
split IDs, and transfer value relative to target-only TabPFN. The historical
nearest-neighbor proxy called an LLM is excluded from this evaluation.

TabPFN defaults to eight ensemble members, float32, explicit local v3 weights,
and GPU inference. `--model-path` or `TFM_TABPFN_WEIGHTS` selects weights. The
`resident` backend keeps weights loaded and preprocesses every context independently,
using the existing monorepo inference implementation with TabPFN 8.2.0. It batches
all query rows sharing one context. `--backend public` selects the official API.
Multiple GPUs split independent seeds between persistent worker processes.

Artifacts go to `results/unify_tfm/`. Every finished evaluation is checkpointed.
Re-running identical arguments resumes a matching input/config/code manifest;
changed inputs or settings require another output directory. `progress_gpu*.json`
contains completed work and an elapsed-time estimate. `complete.json` is written
only after all evaluations and aggregate outputs succeed.

`run_benchmark.py` retains the general simulation/multi-dataset interface.
The real-data GPU protocol above is implemented by `run_real_benchmark.py`.
The experiment matrix and scientific limits are documented in
[`NEXTGEN_REAL_EXPERIMENT.md`](NEXTGEN_REAL_EXPERIMENT.md).

This project investigates how Tabular Foundation Models (TFMs, e.g., TabPFN, TabICL) can diagnose, adapt to, and generalize across diverse distribution shifts (Covariate Shift vs. Concept Shift) in low-sample (few-shot) regimes.

## Key Modules

- `diagnostics`: Quantitative tools to dissect distribution shifts (WhyShift decomposition, Transfer Value $V_{s \to t}$, Jacobian feature sensitivity).
- `adaptation`: In-context learning adaptation strategies:
  - **Balanced Floor Query Cover (BFQC)**: Quantile-balanced retrieval ensuring target context isn't swamped by source data.
  - **Domain Markers**: Relative markers ($d_{\text{src}}=0, d_{\text{shot}}=1, d_{\text{query}}=1$) and continuous shift metrics (Wasserstein/MMD distance).
  - **Prior-Regularized Attention**: Stabilization for extreme few-shot ($k \le 2$) preventing noisy attention collapse.
  - **Fallback Router**: Automated detection of negative transfer ($V_{s \to t} < 0$) with fail-safe fallback to target-only or blend.
- `benchmarks`: Standard evaluation suite covering TableShift (ACSIncome, HELOC, etc.), WhyShift, and baseline comparisons (XGBoost, FT-Transformer, TabPFN3, TabLLM).
