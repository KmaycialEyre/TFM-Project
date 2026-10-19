# Modular Decoupling Architecture Plan: tfm-prime-editing

**Target Architecture**: 4 Standalone Python Packages under Monorepo / Multi-Package Structure  
**Document Version**: 1.0.0 (Authoritative Implementation Plan)  
**Date**: 2026-09-13  
**Status**: Approved for Staged Migration  

---

## 1. Executive Rationale & Decoupling Mandate

The `tfm-prime-editing` repository has evolved through rapid research exploration across four developer workspaces (`workspace/sunxiran`, `workspace/xudongran`, `workspace/wangheyi`) and an initial foundation library (`src/tfm_pe`). While scientifically rich, the current codebase exhibits structural friction typical of research prototypes:

1. **Workspace Coupling Anti-Patterns**:
   - The foundation library in `src/tfm_pe` references personal developer workspace paths. Specifically, `src/tfm_pe/paths.py` defines `WANGHEYI_WORKSPACE`, and `src/tfm_pe/data/split_policy.py` tests directly assert the presence of `workspace/wangheyi/configs/splits.yaml`. If any developer reorganizes their workspace, the core library breaks.
2. **Out-of-Tree Asset Siloing**:
   - The primary scientific engines—Bayesian Optimization (`insilico_bo/`), TabPFN/TabICL surrogate backends (`unipe/backends.py`), context retrieval algorithms (Balanced Floor Query Cover), and standard evaluation metrics (Spearman, top-k hit rate, regret)—do not exist in `src/tfm_pe/`. They live as isolated scripts inside `workspace/sunxiran/` and `workspace/xudongran/`, hindering reproducible installation and independent development.
3. **Environment and Dependency Friction**:
   - In `src/tfm_pe/data/unified/pipeline.py:13`, `from datetime import UTC` caused an immediate `ImportError` on Python 3.10 environments (such as the project's target `/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1`). [Resolved: patched with backwards-compatible `try...except ImportError` fallback].
   - Heavy C-extension dependencies (`ViennaRNA`, `primer3-py`, `biopython`) were previously coupled directly into core workflows even when running pure active learning simulations or tabular inference, creating high entry barriers for downstream users. Isolating them into optional extras enables lean installation in `ai_env_1`.

### The Decoupling Objective
Restructure the monolithic codebase into **four cleanly decoupled, standalone Python packages** with clear dependency boundaries, rigorous interface contracts, and pip-installable structures (`pip install -e packages/<name>`).

---

## 2. Target Architecture & Package Ecosystem

```
                      ┌──────────────────────────────┐
                      │         tfm-pe-core          │
                      │  (Contracts, Ingestion, F0/F1│
                      │   Features, Candidate Gen,   │
                      │   Split Policy, Metrics)     │
                      └──────────────┬───────────────┘
                                     │
                 ┌───────────────────┴───────────────────┐
                 ▼                                       ▼
  ┌──────────────────────────────┐       ┌──────────────────────────────┐
  │       tfm-pe-active-bo       │       │         tfm-pe-unipe         │
  │  (In-Silico BO Replay Loops, │       │  (TabPFN3/TabICL Backends,   │
  │   UCB+Diversity Acquisition, │       │   Balanced Floor Query Cover,│
  │   Surrogate Wrappers,        │       │   Domain Marker Binding,     │
  │   Cheap-to-Expensive Priors) │       │   Cross-Literature Calib)    │
  └──────────────┬───────────────┘       └──────────────┬───────────────┘
                 │                                      │
                 └───────────────────┬──────────────────┘
                                     ▼
                      ┌──────────────────────────────┐
                      │      tfm-pe-benchmarks       │
                      │  (Cross-Cell 64-Shot Eval,   │
                      │   DeepPrime/PRIDICT2 Baselines,│
                      │   Group-CV, Audit Suites,    │
                      │   Nature Figure Generators)  │
                      └──────────────────────────────┘
```

### Strict Architectural Invariants:
1. **Downward Dependency Flow**: Dependencies flow strictly downward.
   - `tfm-pe-core` has **zero** dependencies on any sibling package. Base dependencies are lean; heavy C-extensions (`ViennaRNA`, `primer3-py`, `biopython`) are optional extras (`[project.optional-dependencies] bio-features = [...]`), ensuring base installability in Python 3.10 / `ai_env_1`.
   - `tfm-pe-active-bo` depends **only** on `tfm-pe-core` (base). It defines an abstract `BaseSurrogateModel` ABC and lightweight surrogates (`ExtraTreesRegressor`), while concrete TabPFN inference can be imported from `tfm-pe-unipe` or enabled via optional dependencies (`[project.optional-dependencies] tabpfn = [...]`).
   - `tfm-pe-unipe` depends **only** on `tfm-pe-core` (base).
   - `tfm-pe-benchmarks` depends on `tfm-pe-core`, and optionally integrates `tfm-pe-active-bo` and `tfm-pe-unipe`.
2. **Zero Workspace Path Leaks**: No package code may contain path references to `workspace/sunxiran`, `workspace/xudongran`, or `workspace/wangheyi`. All configurations must reside in package-internal `configs/` directories or be injected via explicit API parameters.
3. **Zero Test Sealing Violations**: The DLD1 sealed test set is guarded at the `tfm-pe-core` data contract level, ensuring that no downstream package can accidentally inspect or train on sealed rows.

---

## 3. Package Specifications & Directory Layouts

### 3.1 Package 1: `tfm-pe-core`
- **Scope**: Foundation library providing canonical entity identifiers, raw data ingestion and Parquet dataset generation, frozen feature extraction (F0, F1 sequence, F1 context), model-free pegRNA candidate generation, strict split policy enforcement, and core evaluation metrics.
- **Dependencies**:
  - **Base Dependencies**: `numpy`, `pandas`, `pyarrow`, `scipy`, `scikit-learn`, `PyYAML`, `requests`, `tqdm`. (Lean, zero deep learning dependencies, zero heavy C-extensions; installable in standard Python 3.10 / `ai_env_1`).
  - **Optional Extras**: `[project.optional-dependencies] bio-features = ["ViennaRNA", "primer3-py", "biopython"]` (required only for de-novo raw feature extraction, RNA secondary structure folding, and primer melting temperature calculations; downstream tabular workflows and precomputed Parquet frames execute solely on base dependencies).
- **Target Directory Layout**:
  ```
  packages/tfm-pe-core/
  ├── pyproject.toml
  ├── README.md
  ├── configs/
  │   ├── data_contract_v1.yaml
  │   ├── data_dictionary_v1.yaml
  │   ├── feature_registry_v1.yaml
  │   └── splits_v1.yaml
  ├── src/
  │   └── tfm_pe_core/
  │       ├── __init__.py
  │       ├── contracts.py           # DesignID, TargetLocusID, ConditionID, ObservationID
  │       ├── paths.py               # Repository-relative dynamic path resolver (clean)
  │       ├── assets.py              # Download, safe extract, checksum verification
  │       ├── metrics.py             # Spearman, Pearson, Top-k, Regret, NDCG, MAE, RMSE
  │       ├── data/
  │       │   ├── __init__.py
  │       │   ├── split_policy.py    # Canonical cell aliasing, GroupKFold, DLD1 sealing guard
  │       │   ├── deepprime.py       # DeepPrime Table S2 parser
  │       │   ├── pridict2.py        # PRIDICT2 Table S2 parser
  │       │   └── unified/
  │       │       ├── __init__.py
  │       │       ├── workbooks.py   # Excel streaming, canonical sequences, condition hashing
  │       │       ├── features.py    # F0 (17) and F1 (73) feature engines, Tm & MFE
  │       │       └── pipeline.py    # Multi-table Parquet writer, 78 schema assertions
  │       └── generation/
  │           ├── __init__.py
  │           └── pridict2/          # Model-free candidate pegRNA generator
  │               ├── core.py        # Candidate enumeration, nicking guide classification
  │               ├── api.py         # Batch generator interface & feature framing
  │               └── cli.py         # Standalone generation CLI
  └── tests/
      ├── test_contracts.py
      ├── test_split_policy.py
      ├── test_features.py
      ├── test_generator.py
      └── test_metrics.py
  ```

#### Migration Source Mapping for `tfm-pe-core`:
| Target File in `tfm-pe-core` | Source File in Current Monolith | Required Action |
|---|---|---|
| `tfm_pe_core/metrics.py` | `workspace/sunxiran/experiments/unipe_domain_unification/unipe/metrics.py` | Promote out-of-tree metrics to core library |
| `tfm_pe_core/paths.py` | `src/tfm_pe/paths.py` | Remove `WANGHEYI_WORKSPACE`; make repository-relative |
| `tfm_pe_core/configs/splits_v1.yaml` | `workspace/wangheyi/configs/splits.yaml` | Move splits config into core package |
| `tfm_pe_core/data/split_policy.py` | `src/tfm_pe/data/split_policy.py` | Decouple from wangheyi workspace; use internal config |
| `tfm_pe_core/data/unified/pipeline.py`| `src/tfm_pe/data/unified/pipeline.py` | Verified backwards-compatible `datetime.UTC` fallback shim (Resolved) |
| `tfm_pe_core/generation/pridict2/*` | `src/tfm_pe/generation/pridict2/*` | Direct migration with golden fixture tests |

---

### 3.2 Package 2: `tfm-pe-active-bo`
- **Scope**: In-silico active learning and Bayesian optimization replay engine designed to solve the $Q_{accel}$ problem. Implements multi-round candidate selection, acquisition functions balancing exploration and diversity, surrogate model abstractions, and cheap-to-expensive prior conditioning.
- **Dependencies**:
  - **Base Dependencies**: `tfm-pe-core`, `scikit-learn`, `numpy`, `pandas`, `scipy`.
  - **Optional Extras**: `[project.optional-dependencies] tabpfn = ["torch>=2.0", "tabpfn>=8.0.8"]` (concrete TabPFN active surrogate integration can also be imported directly from sibling package `tfm-pe-unipe`).
- **Target Directory Layout**:
  ```
  packages/tfm-pe-active-bo/
  ├── pyproject.toml
  ├── README.md
  ├── configs/
  │   └── default_protocol.yaml
  ├── src/
  │   └── tfm_pe_active_bo/
  │       ├── __init__.py
  │       ├── protocols.py           # Protocol dataclasses, budget specs, batch sizing
  │       ├── acquisition.py         # UCB, Greedy Diversity, Thompson, Expected Improvement
  │       ├── surrogates/
  │       │   ├── __init__.py
  │       │   ├── base.py            # BaseSurrogateModel ABC (fit, predict_with_uncertainty)
  │       │   ├── extratrees.py      # ExtraTreesRegressor ensemble with tree variance (lightweight default)
  │       │   └── tabpfn_wrapper.py  # Abstract TabPFN surrogate adapter (delegates to tfm-pe-unipe or active via [tabpfn] extra)
  │       ├── strategies.py          # BO, Oneshot, Random, Rule-based centroid heuristic
  │       ├── prior.py               # Cheap-to-expensive prior conditioning & discounting
  │       ├── replay.py              # Multi-round simulation engine, state tracking, fail-closed guards
  │       └── reporting.py           # Curve generation, regret calculation, hit logs
  └── tests/
      ├── test_acquisition.py
      ├── test_surrogates.py
      ├── test_replay_leakage.py
      └── test_cheap_prior.py
  ```

#### Migration Source Mapping for `tfm-pe-active-bo`:
| Target File in `tfm-pe-active-bo` | Source File in Current Monolith | Required Action |
|---|---|---|
| `tfm_pe_active_bo/acquisition.py` | `workspace/sunxiran/experiments/in_silico_bo/insilico_bo/acquisition.py` | Standardize UCB + diversity formulation |
| `tfm_pe_active_bo/surrogates/` | `workspace/sunxiran/experiments/in_silico_bo/insilico_bo/surrogate.py` | Abstract `BaseSurrogateModel` ABC; provide ExtraTrees baseline and modular TabPFN adapter |
| `tfm_pe_active_bo/strategies.py` | `workspace/sunxiran/experiments/in_silico_bo/insilico_bo/strategies.py` | Unify BO, oneshot, and rule baselines |
| `tfm_pe_active_bo/replay.py` | `workspace/sunxiran/experiments/in_silico_bo/insilico_bo/replay.py` | Hardened candidate/context disjointness |
| `tfm_pe_active_bo/prior.py` | `workspace/xudongran/experiments/cheap_to_expensive_optimization/` | Integrate multi-locus prior conditioning |

---

### 3.3 Package 3: `tfm-pe-unipe`
- **Scope**: In-context representation learning, heterogeneous domain unification, and context retrieval. Houses backends for TabPFN3 and TabICL, the Balanced Floor Query Cover (BFQC) retriever, domain marker binding mechanisms, and cross-literature asymmetric error calibration.
- **Dependencies**: `tfm-pe-core`, `torch>=2.0`, `tabpfn>=8.0.8`, `tabicl>=2.1.1` (optional), `scikit-learn`.
- **Target Directory Layout**:
  ```
  packages/tfm-pe-unipe/
  ├── pyproject.toml
  ├── README.md
  ├── configs/
  │   ├── domains.yaml
  │   └── bfqc_defaults.yaml
  ├── src/
  │   └── tfm_pe_unipe/
  │       ├── __init__.py
  │       ├── backends/
  │       │   ├── __init__.py
  │       │   ├── base.py            # BaseInContextBackend (predict_in_context)
  │       │   ├── tabpfn3.py         # Official TabPFN 8.0.8 wrapper (GPU cache drift guard)
  │       │   └── tabicl.py          # TabICL 2.1.1 wrapper
  │       ├── retrieval/
  │       │   ├── __init__.py
  │       │   ├── bfqc.py            # Balanced Floor Query Cover (quantile floor + depthwise k-NN)
  │       │   └── stratified.py      # Random stratified context selector
  │       ├── domain_binding.py      # Query-relative domain marker injector (d_src=0, d_tgt=1)
  │       ├── calibration.py         # Asymmetric error calibration, quantile matching
  │       ├── conflict.py            # Transfer value diagnosis (V_MAE, V_rho), risk_compare shot-CV
  │       └── selector.py            # Context-aware surrogate routing and fallback rules
  └── tests/
      ├── test_bfqc.py
      ├── test_domain_marker.py
      ├── test_tabpfn_backend.py
      └── test_risk_compare.py
  ```

#### Migration Source Mapping for `tfm-pe-unipe`:
| Target File in `tfm-pe-unipe` | Source File in Current Monolith | Required Action |
|---|---|---|
| `tfm_pe_unipe/retrieval/bfqc.py` | `workspace/xudongran/modules/context_retrieval/balanced_floor_query_cover.py` | Promote BFQC algorithm to core package |
| `tfm_pe_unipe/backends/tabpfn3.py` | `workspace/sunxiran/experiments/unipe_domain_unification/unipe/nshot/backends.py` | Unify TabPFN3 CPU/GPU wrappers |
| `tfm_pe_unipe/domain_binding.py` | `workspace/sunxiran/experiments/unipe_domain_unification/unipe/nshot/` | Encapsulate query-relative domain markers |
| `tfm_pe_unipe/conflict.py` | `workspace/sunxiran/experiments/unipe_domain_unification/unipe/methods_v2.py` | Implement `risk_compare` shot-CV |

---

### 3.4 Package 4: `tfm-pe-benchmarks`
- **Scope**: Comprehensive benchmarking suite, baseline model wrappers, formal evaluation protocols, and publication figure reproduction pipelines.
- **Dependencies**: `tfm-pe-core`, `tfm-pe-active-bo`, `tfm-pe-unipe`, `matplotlib`, `seaborn`, `scikit-learn`. (External model weights: DeepPrime, PRIDICT2, OptiPrime).
- **Target Directory Layout**:
  ```
  packages/tfm-pe-benchmarks/
  ├── pyproject.toml
  ├── README.md
  ├── configs/
  │   ├── cross_cell_64shot.yaml
  │   ├── group_cv_5fold.yaml
  │   └── optiprime_eval.yaml
  ├── src/
  │   └── tfm_pe_benchmarks/
  │       ├── __init__.py
  │       ├── protocols/
  │       │   ├── __init__.py
  │       │   ├── cross_cell.py      # 64-shot cross-cell adaptation protocol
  │       │   ├── group_cv.py        # 5-fold GroupKFold by target locus protocol
  │       │   └── multi_locus_bo.py  # Multi-locus active optimization protocol
  │       ├── baselines/
  │       │   ├── __init__.py
  │       │   ├── deepprime.py       # DeepPrime baseline adapter
  │       │   ├── pridict2.py        # PRIDICT2 baseline adapter
  │       │   ├── optiprime.py       # OptiPrime ODE 5-checkpoint ensemble adapter
  │       │   ├── xgboost_model.py   # Retrained XGBoost baseline
  │       │   └── mlp_model.py       # SmallMLP baseline
  │       ├── audits/
  │       │   ├── __init__.py
  │       │   ├── contamination.py   # Training/evaluation overlap checker
  │       │   └── author_weights.py  # Reproduction assertion (Delta < 1e-6)
  │       └── figures/
  │           ├── __init__.py
  │           ├── cli.py             # `tfm-figures` command line entrypoint
  │           ├── fig1_cross_cell.py # Cross-cell benchmark generation
  │           ├── fig2_mechanism.py  # Context retrieval & causal mechanism generation
  │           └── fig_s1_group_cv.py # Group CV feasibility generation
  └── tests/
      ├── test_protocols.py
      ├── test_baseline_adapters.py
      └── test_figure_reproduction.py
  ```

#### Migration Source Mapping for `tfm-pe-benchmarks`:
| Target File in `tfm-pe-benchmarks` | Source File in Current Monolith | Required Action |
|---|---|---|
| `protocols/cross_cell.py` | `workspace/xudongran/experiments/hek293t_cross_cell_adaptation/run.py` | Formalize 64-shot protocol |
| `protocols/group_cv.py` | `workspace/wangheyi/scripts/benchmark_group_cv.py` | Standardize 5-fold GroupKFold |
| `baselines/optiprime.py` | `workspace/xudongran/experiments/optiprime_eval/` | Encapsulate OptiPrime 5-checkpoint ensemble |
| `figures/cli.py` | `workspace/xudongran/scripts/make_nature_figures.py` | Package into CLI: `tfm-figures --all` |
| `audits/contamination.py` | `workspace/xudongran/experiments/hek293t_cross_cell_adaptation/official_reference/` | Standalone audit assertion suite |

---

## 4. Interface Protocols & Inter-Package Contracts

To ensure complete modular independence, all inter-package interactions occur exclusively through explicit dataclasses and abstract base classes (ABCs).

### Contract 1: Data Contract <-> Surrogate Model
Defined in `tfm_pe_core.contracts`:
```python
@dataclass(frozen=True)
class DesignFeatureFrame:
    """Zero-shot feature matrix and associated entity lineage."""
    design_ids: np.ndarray          # (N,) SHA-256 string IDs
    target_locus_ids: np.ndarray    # (N,) SHA-256 target window IDs
    feature_matrix: np.ndarray      # (N, 73) float32 array (F1 sequence features)
    feature_names: list[str]        # 73 canonical feature names
    labels: np.ndarray | None       # (N,) float32 observed efficiency or None if unobserved

    def assert_zero_shot_compliance(self) -> None:
        """Enforces that target labels and cell identifiers are masked."""
        assert "cell_line" not in self.feature_names, "Leakage: cell_line in features"
        assert "observed_efficiency" not in self.feature_names, "Leakage: labels in features"
```

### Contract 2: Context Retriever <-> In-Context TFM
Defined in `tfm_pe_unipe.retrieval`:
```python
@dataclass(frozen=True)
class ContextSelection:
    """Selected in-context conditioning rows with audit metadata."""
    context_indices: np.ndarray     # (B_ctx,) row indices in candidate source pool
    floor_indices: np.ndarray       # (N_floor,) balanced quantile floor indices
    query_neighbor_indices: np.ndarray  # (B_ctx - N_floor,) nearest neighbor indices
    budget: int
    floor_fraction: float

class BaseContextRetriever(ABC):
    @abstractmethod
    def retrieve_context(
        self,
        X_source: np.ndarray,
        y_source: np.ndarray,
        X_query: np.ndarray,
        budget: int,
    ) -> ContextSelection:
        """Selects context rows without inspecting query labels."""
        pass
```

### Contract 3: Surrogate Model <-> Active Optimization Loop
Defined in `tfm_pe_active_bo.surrogates.base`:
```python
@dataclass(frozen=True)
class PredictionWithUncertainty:
    mean: np.ndarray                # (N,) point predictions
    uncertainty: np.ndarray         # (N,) standard deviation or interval half-width
    extra_metadata: dict[str, Any]  # Model-specific diagnostics

class BaseSurrogateModel(ABC):
    """Abstract base class for active optimization surrogate models.
    
    Decouples active acquisition loops from specific regression backends:
    - Lightweight default (ExtraTreesRegressor) requires only scikit-learn.
    - TabPFN active surrogates are abstracted: concrete inference can be imported
      from `tfm-pe-unipe` or enabled via optional extra `pip install tfm-pe-active-bo[tabpfn]`,
      preserving a lean, torch-free base installation for `tfm-pe-active-bo`.
    """
    @abstractmethod
    def fit(self, X: np.ndarray, y: np.ndarray) -> "BaseSurrogateModel":
        """Fits or conditions the surrogate model."""
        pass

    @abstractmethod
    def predict_with_uncertainty(self, X: np.ndarray) -> PredictionWithUncertainty:
        """Returns predictions with rigorous uncertainty estimates for acquisition."""
        pass
```

### Contract 4: Bayesian Optimization State Tracker
Defined in `tfm_pe_active_bo.replay`:
```python
@dataclass
class OptimizationState:
    round_idx: int
    observed_candidate_ids: list[str]
    observed_values: list[float]
    best_value: float
    history_log: list[dict[str, Any]]

    def assert_disjointness(self, unobserved_candidate_ids: list[str]) -> None:
        """Fail-closed assertion that observed and candidate IDs do not intersect."""
        observed_set = set(self.observed_candidate_ids)
        assert observed_set.isdisjoint(unobserved_candidate_ids), "Candidate pool contaminated!"
```

---

## 5. Step-by-Step Migration Roadmap

Migration is divided into four sequential, verifiable phases:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 1: Core Foundation Extraction & Environment Alignment                 │
│ - Create packages/tfm-pe-core/                                              │
│ - Promote metrics.py from workspace/sunxiran/ to tfm-pe-core                │
│ - Maintain datetime.UTC compatibility in pipeline.py for Python 3.10 (Done) │
│ - Separate heavy C-extensions into optional [bio-features] extra            │
│ - Remove WANGHEYI_WORKSPACE from paths.py; relocate splits.yaml             │
│ - Run tfm-pe-core test suite; verify `pip install -e packages/tfm-pe-core`   │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 2: Active BO & Replay Engine Decoupling                               │
│ - Create packages/tfm-pe-active-bo/                                         │
│ - Extract insilico_bo/ from workspace/sunxiran/ into tfm-pe-active-bo       │
│ - Provide BaseSurrogateModel ABC; decouple TabPFN via unipe / [tabpfn] extra│
│ - Extract multi-locus cheap prior logic from workspace/xudongran/           │
│ - Verify in-silico replay on synthetic and Sousa demo benchmarks           │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 3: UniPE Engine & Context Retrieval Encapsulation                     │
│ - Create packages/tfm-pe-unipe/                                             │
│ - Relocate BFQC retriever from workspace/xudongran/ to tfm-pe-unipe         │
│ - Encapsulate official TabPFN 8.0.8 backend with GPU KV-cache drift guards  │
│ - Standardize query-relative domain marker injector (d=0 vs d=1)            │
│ - Run Round 3 N-shot regression tests (verify Jacobian and marker binding)  │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 4: Benchmark Harmonization & Legacy Deprecation                       │
│ - Create packages/tfm-pe-benchmarks/                                        │
│ - Unify 64-shot cross-cell and Group-CV evaluation runners                  │
│ - Package make_nature_figures.py into standalone CLI `tfm-figures`          │
│ - Execute 15-file obsolete markdown deletion audit (R2)                     │
│ - Clean __pycache__ and transient build logs                                │
│ - Perform full dry-run smoke test in ai_env_1                               │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Forward-Looking Research Roadmap

Following the architectural decoupling, subsequent scientific investigations can proceed cleanly within dedicated modules:

### 6.1 Priority 1: Mitigating the Cheap Prior Trap via Multi-Fidelity BO (`tfm-pe-active-bo`)
- **Current Limitation**: When the cheap-cell pre-screen has a 60% failure rate (e.g. OptiPrime LibMMR), standard BO requires 2–4 rounds of exploration in target cells to recover from misleading priors.
- **Next-Step Experiment**: Implement **Multi-Fidelity Information-Directed Sampling (IDS)**. Instead of treating HEK293T measurements as static features, formulate a two-fidelity acquisition function that calculates the mutual information between cheap measurements and expensive cell optima, automatically downweighting cheap priors when mismatch repair genes ($MLH1$, $MSH2$) are differentially expressed.

### 6.2 Priority 2: High-Throughput Physical Validation of Causal Perturbation Chains (`tfm-pe-benchmarks`)
- **Current Limitation**: The RTT structural perturbation chain ($\text{RTT Structure} \to \text{syn} \to \text{TFM} \to \text{Observed}$) and extension RNA synergy currently rely on computational perturbations and correlational ODE rates.
- **Next-Step Experiment**:
  1. Synthesize an arrayed panel of 48 paired pegRNA variants testing the Node A non-linear PBS thermal stability optimum ($T_m \in [45^\circ\text{C}, 65^\circ\text{C}]$ in $2^\circ\text{C}$ steps).
  2. Measure intermediate reverse transcription products via amplicon deep sequencing at 6h, 12h, and 24h post-transfection to physically validate whether RTT secondary structure arrests reverse transcriptase extension.

### 6.3 Priority 3: Large-Scale Primary & In Vivo Optimization Expansion
- **Current Limitation**: Real-world clinical replay is currently demonstrated on a single clinical locus (CFTR $\Delta\text{F508}$ in 16HBE cells).
- **Next-Step Experiment**: Expand the multi-locus active BO protocol to public primary human T-cell datasets (e.g. *Newby et al.* primary T-cell editing) and CD34+ hematopoietic stem cells, evaluating whether cheap HEK293T pre-screens accelerate editing across $>20$ therapeutic loci under clinical-grade electroporation conditions.

### 6.4 Priority 4: Tabular Foundation Model Pre-training Tailored for Prime Editing (`tfm-pe-unipe`)
- **Current Limitation**: TabPFN3 was pre-trained on generic synthetic structural equation models (SEMs), lacking domain-specific inductive biases for RNA secondary structure or nucleic acid thermodynamics.
- **Next-Step Experiment**: Pre-train a specialized TabPFN checkpoint using synthetic prior generators parameterized by nearest-neighbor thermodynamics (SantaLucia parameters) and RNA folding energy models (ViennaRNA Turner 2004 rules). Evaluate whether domain-informed synthetic priors improve few-shot cross-cell transfer efficiency over generic TabPFN3.
