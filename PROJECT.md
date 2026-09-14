# Project Architecture & Reference Guide: tfm-prime-editing

**Project Title**: Tabular Foundation Models and Active Optimization for Prime Editing Design  
**Project Root**: `/Users/sunxiran/meeeee/research/tfmgeneedit`  
**Target Environment**: `/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python`  
**Version**: 1.0.0 (Master Architecture Freeze)  
**Date**: 2026-09-13  

---

## 1. Project Architecture

The `tfm-prime-editing` repository implements a high-precision computational ecosystem for pegRNA efficiency prediction, cross-cell domain adaptation, and cost-asymmetric active learning ($Q_{accel}$) in prime editing. The architecture spans four distinct scientific and engineering layers:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 1. Core Data Contract & Candidate Generation Layer (src/tfm_pe/)                │
│    - Deterministic entity hashing (DesignID, TargetLocusID, ConditionID)        │
│    - Leakage-proof cross-cell split policy (GroupKFold by locus; DLD1 sealed)   │
│    - Unified Parquet data builder with 78 schema & lineage audit assertions     │
│    - Frozen feature extractors: F0 (17 features) and F1 sequence (73 features)  │
│    - Model-free PRIDICT2 pegRNA candidate enumerator and nicking guide ranker   │
└────────────────────────────────────────┬────────────────────────────────────────┘
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 ▼                                               ▼
┌──────────────────────────────────────────────┐ ┌──────────────────────────────────────────────┐
│ 2. In-Context Learning & Domain Adaptation   │ │ 3. Active Optimization & In-Silico Replay    │
│    (workspace/sunxiran, workspace/xudongran) │ │    (workspace/sunxiran, workspace/xudongran) │
│    - TabPFN3 (v8.0.8/v8.2.0) & TabICL (v2.1) │ │    - Cheap-to-expensive Bayesian Optimization│
│    - Balanced Floor Query Cover (BFQC)       │ │    - In-silico historical replay protocol    │
│    - Domain marker binding (scale & reversal)│ │    - UCB + greedy feature-space diversity    │
│    - Cross-literature calibration (DP->PR2)  │ │    - Multi-locus LibMMR & Sousa CFTR replay  │
└──────────────────────┬───────────────────────┘ └──────────────────────┬───────────────────────┘
                       │                                                │
                       └───────────────────────┬────────────────────────┘
                                               ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│ 4. Biophysical Mechanism & Causal Perturbation Layer (workspace/xudongran/)     │
│    - Feature sensitivity regime stratification (epithelial spacer vs geometry)  │
│    - OptiPrime ODE kinetic pseudorate alignment (pe_on, rep_e, mmr)             │
│    - Multi-tier causal interventions (continuous dose, modular swap, sequence)  │
│    - Nature-standard publication figure generators (Fig 1, Fig 2, Fig S1)       │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Feature Inventory

| # | Feature / Workstream | Description | Milestone | Primary Source / Status |
|:---:|---|---|:---:|---|
| 1 | **Comprehensive Experiment Ledger** | Exhaustive audit of all 4 scientific streams ($Q_{accel}$, UniPE, causal interventions, benchmarks), exact quantitative metrics, data sources, and limitations | M1 | `EXPERIMENT_LEDGER.md` (Completed & Remediated) |
| 2 | **Modular Architecture Decoupling** | Actionable decoupling plan restructuring monolith into 4 clean standalone packages (`tfm-pe-core`, `tfm-pe-active-bo`, `tfm-pe-unipe`, `tfm-pe-benchmarks`) | M3 | `MODULAR_DECOUPLING_PLAN.md` (Completed & Remediated) |
| 3 | **Obsolete Markdown Removal** | Audit and removal of 15 empty, contradictory, or redundant markdown files to eliminate developer confusion | M2 | `CLEANUP_AUDIT.md` (Completed, SHA-256 verified) |
| 4 | **Cache & Temporary Cleanup** | Safe cleanup of `__pycache__`, `.DS_Store`, and transient build logs without touching raw `data/` | M2 | Workspaces (Completed) |
| 5 | **Standardized Experiment Catalog** | Machine-readable index (`EXPERIMENT_CATALOG.json`) capturing entrypoints, dependencies, inputs, and outputs | M2 | `EXPERIMENT_CATALOG.json` (Completed, 100% path verified) |
| 6 | **Research Roadmap** | Forward-looking agenda addressing cheap prior trap, multi-fidelity BO, and physical perturbation assays | M3 | `MODULAR_DECOUPLING_PLAN.md` (Completed) |
| 7 | **Python 3.10 Compatibility** | Backwards-compatible shim for `from datetime import UTC` in `pipeline.py` enabling `ai_env_1` execution | M4 | `pipeline.py` (Completed & Verified) |
| 8 | **Environment & Smoke Testing** | Import verification and dry-run execution of test suites (`run_tests.py`, `test_replay.py`, `test_analyze.py`) | M4 | `SMOKE_TEST_REPORT.md` (Completed, 8/8 passed) |
| 9 | **Multi-Agent Verification & Gate** | Independent audit, empirical challenges, and peer reviews by Reviewers 1 & 2, Challenger 1, and Forensic Auditor | M5 | Iteration 2 Remediated (Ready for Audit) |

---

## 3. Milestones

| Milestone | Name | Core Objectives | Deliverables | Status |
|:---:|---|---|---|:---:|
| **M1** | **Authoritative Master Ledger** | Exhaustive synthesis of all 4 scientific problem streams, metrics, and cataloging of E01–E14 | `EXPERIMENT_LEDGER.md` | **COMPLETED** |
| **M2** | **Repository Cleanup & Catalog** | Remove 15 obsolete MDs, clean build caches, generate catalog JSON and audit log | `CLEANUP_AUDIT.md`, `EXPERIMENT_CATALOG.json` | **COMPLETED** |
| **M3** | **Modular Decoupling Blueprint** | Formulate 4-package target architecture, interface protocols, and research roadmap | `MODULAR_DECOUPLING_PLAN.md`, `PROJECT.md` | **COMPLETED** |
| **M4** | **Smoke Testing & Compatibility** | Patch Python 3.10 syntax, run all test suites in `ai_env_1`, assert zero regressions | `SMOKE_TEST_REPORT.md` | **COMPLETED** |
| **M5** | **Review, Audit & Gate Approval** | Multi-agent challenger and forensic audit verification for final merge | Gate Handoffs & Approval | **REMEDIATED** |

---

## 4. Interface Contracts & Protocol Standards

### 4.1 Data Contract <-> Surrogate Model
- **Input Feature Vector**: 73 numerical and binary sequence features defined in `feature_registry_v1.yaml` (`f1_sequence_v1`).
- **Entity Identification**:
  - `design_id`: SHA-256 hash of oriented pegRNA design components (spacer, PBS, RTT, original RTT, PAM before/after, edit type, edit position, edit length).
  - `target_locus_id`: SHA-256 hash of the 74nt target window. Mandatory grouping key for GroupKFold cross-validation to prevent target-level data leakage.
- **Zero-Shot Invariant**: Feature matrices passed to surrogate models must strictly exclude `cell_line`, `condition_id`, and target efficiency labels.

### 4.2 Surrogate Model <-> Active Optimization Loop ($Q_{accel}$)
- **Inference Interface**: `predict_with_uncertainty(X) -> (mean, uncertainty)`.
- **Acquisition Objective**: UCB + feature space diversity:
  $$\alpha(x) = \hat{\mu}(x) + \beta \hat{\sigma}(x) + \lambda_{\text{div}} \min_{s \in S} \|x - s\|_2$$
  Frozen parameters: $\beta = 1.0$, $\lambda_{\text{div}} = 0.5$.
- **Disjointness Assertion**: The candidate pool and context pool must remain strictly disjoint at every acquisition round. Replay halts fail-closed on any candidate ID intersection.

### 4.3 Context Retriever <-> In-Context TFM Backbone
- **Algorithm**: Balanced Floor Query Cover (BFQC).
- **Context Contract**: Returns `ContextSelection(indices, floor_indices, query_neighbor_indices, budget)`.
- **Domain Marker Contract**: Inject a binary query-relative domain marker ($d_{\text{src}}=0, d_{\text{shot}}=1, d_{\text{query}}=1$) to prevent majority-source attention dominance and high-efficiency compression.

---

## 5. Code Layout & Repository Structure

```
tfm-prime-editing/
├── src/tfm_pe/                        # Monolithic shared foundation library (to be migrated)
│   ├── data/                          # Data loaders, split policy, unified Parquet builder
│   ├── generation/                    # Model-free candidate pegRNA generator (PRIDICT2)
│   └── modeling/                      # Standard baseline wrappers
├── packages/                          # Decoupled target packages (MODULAR_DECOUPLING_PLAN.md)
│   ├── tfm-pe-core/                   # Core contracts, features, split policy, metrics
│   ├── tfm-pe-active-bo/              # In-silico BO loops, acquisition, surrogate wrappers
│   ├── tfm-pe-unipe/                  # TabPFN3/TabICL backends, BFQC, domain markers
│   └── tfm-pe-benchmarks/             # 64-shot benchmark, baseline adapters, figure CLI
├── workspace/                         # Personal research workspaces
│   ├── sunxiran/                      # Active BO replay, UniPE domain binding, regime analysis
│   ├── xudongran/                     # Cross-cell formal benchmarks, causal interventions, figures
│   └── wangheyi/                      # Feature mappings, Group CV benchmarks
├── data/                              # Raw and interim experimental data (STRICTLY PROTECTED)
├── EXPERIMENT_LEDGER.md               # Master experiment and asset ledger (M1, Completed & Remediated)
├── MODULAR_DECOUPLING_PLAN.md         # 4-package modular decoupling blueprint (M3, Completed & Remediated)
├── PROJECT.md                         # Root project architecture and reference guide (This file)
├── CLEANUP_AUDIT.md                   # Repository cleanup audit log (M2, Completed)
├── EXPERIMENT_CATALOG.json            # Machine-readable experiment catalog (M2, Completed & 100% Verified)
└── SMOKE_TEST_REPORT.md               # Environment and smoke test report (M4, Completed & Verified)
```

---

## 6. Verification Commands & Operational Guide

To verify the codebase and reproduce key milestones in `/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python`:

1. **Publication Figure Generation**:
   ```bash
   /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/xudongran/scripts/make_nature_figures.py
   ```
   *Expected Output*: Fig 1, Fig 2, and Fig S1 saved to `workspace/xudongran/reports/figures/`.

2. **In-Silico BO Replay Unit Tests & Demo**:
   ```bash
   /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/sunxiran/experiments/in_silico_bo/tests/test_replay.py
   /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/sunxiran/experiments/in_silico_bo/run_replay.py --demo
   ```
   *Expected Output*: All replay unit tests pass; demo artifacts written to `output/demo/`.

3. **UniPE Unit Test Suite (55 Passed Tests & DLD1 Sealing Guard)**:
   ```bash
   PYTHONPATH=workspace/sunxiran/experiments/unipe_domain_unification \
     /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python \
     workspace/sunxiran/experiments/unipe_domain_unification/scripts/run_tests.py
   ```
   *Expected Output*: `Ran 55 tests in ~0.8s ... OK`.

4. **Feature Perturbation Regime Analysis**:
   ```bash
   /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/sunxiran/experiments/feature_perturbation_regimes/tests/test_analyze.py
   ```
   *Expected Output*: `all checks passed`.
