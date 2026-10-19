# Project: TFM Unify Next-Generation Adaptation and Empirical Attribution

## Architecture
TFM Unify provides an end-to-end framework for in-context distribution shift adaptation across tabular and biological sequence design tasks.
- `projects/unify_tfm/src/unify_tfm/adaptation/`: Core adaptation algorithms:
  - `ot_alignment.py`: Optimal Transport (Sinkhorn-Knopp) manifold alignment and sample re-weighting with log-domain stabilization.
  - `soft_domain_prompt.py`: Continuous soft domain prompting and adaptive scale gating ($\lambda = \tanh(W_1 / \tau)$).
  - `residual_gate.py`: Dynamic attention gating and residual blending with validation transfer value fallback.
  - Legacy adaptation: `bfqc.py`, `domain_markers.py`, `prior_regularized.py`, `prior_regularized_attention.py`, `fallback_router.py`.
- `projects/unify_tfm/src/unify_tfm/data/`:
  - `tableshift_loader.py`: Unified multi-dataset access for TableShift (ACSIncome, HELOC), OptiPrime LibMMR, and PRIDICT2.
  - `synthetic_shift.py`: Controlled covariate-only vs concept-only shift dynamics generators.
- `projects/unify_tfm/src/unify_tfm/benchmarks/`: Model wrappers for TabPFN, LightGBM, naive concatenation, and next-gen Unify models (`nextgen_models.py`).
- `projects/unify_tfm/run_benchmark.py`: Unified benchmark execution entry point supporting `--methods`, `--dataset`, `--quick`, `--seeds`, `--device`.
- `projects/unify_tfm/tests/` (151 unit tests) and root `tests/` (30 unit tests): 100% passing test suite.
- `scripts/`: Local smoke test (`run_smoke_test.sh`), server GPU multi-run (`run_gpu_benchmark.sh`), and results aggregator (`aggregate_results.py`).
- `ATTRIBUTION_REPORT.md`: Comprehensive empirical attribution analysis.

## Feature Inventory
| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | TableShift ACSIncome Loader | Geographical covariate shift benchmark loader (income classification) with offline fallback | M1 | ORIGINAL_REQUEST §R1 |
| 2 | TableShift HELOC Loader | High-dimensional credit risk feature shift benchmark loader with offline fallback | M1 | ORIGINAL_REQUEST §R1 |
| 3 | OptiPrime LibMMR Bio Loader | Prime editing paired benchmark loader (HEK293T -> HeLa) from interim parquet | M1 | ORIGINAL_REQUEST §R1 |
| 4 | PRIDICT2 Bio Loader | Multi-cell across-site prime editing benchmark loader (HEK293T -> AdV / K562) | M1 | ORIGINAL_REQUEST §R1 |
| 5 | Controlled Shift Simulator | Synthetic benchmark generating pure covariate shift vs pure concept shift vs mixed | M1 | ORIGINAL_REQUEST §R1 |
| 6 | Empirical Failure Attribution | Deep diagnostic report attributing naive concatenation vs discrete markers on 3 axes | M1 | ORIGINAL_REQUEST §R1, AC |
| 7 | Optimal Transport Manifold Alignment | Sinkhorn-Knopp OT re-weighting without external POT dependency | M2 | ORIGINAL_REQUEST §R2(1) |
| 8 | Continuous Soft Domain Prompting | Continuous manifold distance embedding and adaptive domain divergence scaling factor | M2 | ORIGINAL_REQUEST §R2(2) |
| 9 | Dynamic Attention Gating & Residual Blend | Confidence & transfer-value weighted blending between source-augmented and target-only | M2 | ORIGINAL_REQUEST §R2(3) |
| 10 | Benchmark Integration | Seamless integration of OT, soft prompt, and gate models into `run_benchmark.py` | M2 | ORIGINAL_REQUEST §R3 |
| 11 | Root Unittest Bridge | Bridge root `tests/` to run `python -m unittest discover -s tests` with 100% pass rate | M3 | ORIGINAL_REQUEST §R3, AC |
| 12 | One-Click Local Smoke Suite | Fast smoke test script runnable in `ai_env_1` in seconds | M3 | ORIGINAL_REQUEST §R3 |
| 13 | Multi-GPU Server Full-Run Suite | CUDA multi-GPU batch execution script and automatic results aggregation script | M3 | ORIGINAL_REQUEST §R3 |
| 14 | Statistical Advantage Verification | Empirical proof that next-gen Unify beats naive concatenation (MAE drop >=5% or Spearman +0.03) | M4 | ORIGINAL_REQUEST AC |
| 15 | E2E Opaque-Box Test Suite | Comprehensive 4-tier test suite verifying all features independently | E2E Track | Project Pattern |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| E2E | E2E Testing Track | Requirement-driven opaque-box test suite (Tiers 1-4) & `TEST_READY.md` | none | DONE |
| 1 | Benchmark Access & Empirical Attribution | TableShift, OptiPrime, PRIDICT2 loaders, shift dynamics simulator, and deep attribution report | none | DONE |
| 2 | Next-Gen Unify Mechanisms Implementation | Pure PyTorch/NumPy OT alignment, soft prompting, dynamic attention gating, and benchmark integration | M1 | DONE |
| 3 | Test Suite Bridge, Smoke & GPU Suite | Root `tests/` unittest discovery fix, 1-click local smoke test, GPU execution & aggregation scripts | M2 | DONE |
| 4 | Final Milestone & Empirical Validation | 100% pass of E2E suite (Tiers 1-4), adversarial hardening (Tier 5), and statistical advantage verification | E2E, M3 | DONE |

## Interface Contracts
### `unify_tfm.adaptation.ot_alignment`
- `compute_sinkhorn_transport(X_source: np.ndarray, X_target: np.ndarray, reg: float = 0.05, max_iter: int = 100) -> np.ndarray`:
  Computes entropy-regularized optimal transport matrix $\gamma \in \mathbb{R}^{N_s \times N_t}$.
- `class OptimalTransportContextSelector`:
  - `fit_transform(X_source, y_source, X_target, k_select: int = 128) -> Tuple[np.ndarray, np.ndarray, np.ndarray]`:
    Returns aligned source features, aligned targets, and sample weights $w \in \mathbb{R}^{k}$.

### `unify_tfm.adaptation.soft_domain_prompt`
- `class ContinuousSoftPrompt`:
  - `compute_domain_divergence(X_source: np.ndarray, X_target: np.ndarray) -> float`:
    Wasserstein-1 or MMD distance between source and target distributions.
  - `transform(X_source: np.ndarray, X_target: np.ndarray, beta_scale: Optional[float] = None) -> Tuple[np.ndarray, np.ndarray]`:
    Appends continuous soft prompt column scaled by $\beta \in [0, 1]$. When divergence $\approx 0$, $\beta \to 0$ (recovering naive concatenation).

### `unify_tfm.adaptation.residual_gate`
- `class DynamicAttentionGate`:
  - `estimate_transfer_value(y_true_target: np.ndarray, y_pred_source: np.ndarray, y_pred_target: np.ndarray) -> float`:
    Calculates $V_{s \to t} \in [-1, 1]$.
  - `predict(X_target_test: np.ndarray, pred_unified: np.ndarray, pred_target_only: np.ndarray) -> np.ndarray`:
    Residual blended prediction $y = g \cdot \hat{y}_{unified} + (1 - g) \cdot \hat{y}_{target}$.

### `unify_tfm.data.tableshift_loader`
- `load_dataset(name: str, source_split: str, target_split: str) -> DatasetSplit`:
  Returns structured `DatasetSplit` containing `X_source, y_source, X_target_train, y_target_train, X_target_test, y_target_test`.

## Code Layout
- `projects/unify_tfm/src/unify_tfm/adaptation/`:
  - `ot_alignment.py`
  - `soft_domain_prompt.py`
  - `residual_gate.py`
  - `prior_regularized_attention.py`
  - `__init__.py`
- `projects/unify_tfm/src/unify_tfm/data/`:
  - `tableshift_loader.py`
  - `synthetic_shift.py`
  - `__init__.py`
- `projects/unify_tfm/tests/`:
  - `test_ot_alignment.py`
  - `test_soft_domain_prompt.py`
  - `test_residual_gate.py`
  - `test_data_loaders.py`
  - `test_benchmark_integration.py`
  - `test_e2e_tiers.py`
- `tests/`:
  - `test_unify_integration.py`
  - `test_milestone_m3.py`
  - `test_adversarial_challenge.py`
- `scripts/`:
  - `run_smoke_test.sh`
  - `run_gpu_benchmark.sh`
  - `aggregate_results.py`
- `ATTRIBUTION_REPORT.md`
