# E2E Test Infra: TFM Unify Next-Generation Adaptation

## Test Philosophy
- Opaque-box, requirement-driven. Derives strictly from `ORIGINAL_REQUEST.md` and user-facing specifications.
- Independent of internal model implementation details.
- Methodology: Category-Partition + Boundary Value Analysis + Pairwise Interactions + Real-World Workloads.

## Feature Inventory
| # | Feature | Source (Requirement) | Tier 1 | Tier 2 | Tier 3 |
|---|---------|---------------------|:------:|:------:|:------:|
| 1 | TableShift ACSIncome Loader | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ |
| 2 | TableShift HELOC Loader | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ |
| 3 | OptiPrime LibMMR Bio Loader | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ |
| 4 | PRIDICT2 Bio Loader | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ |
| 5 | Controlled Shift Simulator | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ |
| 6 | Empirical Failure Attribution | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ |
| 7 | Optimal Transport Manifold Alignment | ORIGINAL_REQUEST §R2(1) | 5 | 5 | ✓ |
| 8 | Continuous Soft Domain Prompting | ORIGINAL_REQUEST §R2(2) | 5 | 5 | ✓ |
| 9 | Dynamic Attention Gating & Residual Blend | ORIGINAL_REQUEST §R2(3) | 5 | 5 | ✓ |
| 10 | Benchmark Integration (`run_benchmark.py`) | ORIGINAL_REQUEST §R3 | 5 | 5 | ✓ |
| 11 | Root Unittest Bridge | ORIGINAL_REQUEST §R3 | 5 | 5 | ✓ |
| 12 | One-Click Local Smoke Suite | ORIGINAL_REQUEST §R3 | 5 | 5 | ✓ |
| 13 | Multi-GPU Server Full-Run Suite | ORIGINAL_REQUEST §R3 | 5 | 5 | ✓ |
| 14 | Statistical Advantage Verification | ORIGINAL_REQUEST AC | 5 | 5 | ✓ |

## Test Architecture
- Test Runner: `/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python -m unittest discover -s tests` and `projects/unify_tfm/tests/`
- Test Case Format: Standard Python `unittest.TestCase` suites with assertions verifying mathematical properties, data contracts, schema integrity, and model predictions.
- Directory Layout:
  - `projects/unify_tfm/tests/`: Detailed unit & component tests
  - `tests/`: Root discovery bridge and top-level integration tests
  - `e2e_tests/`: End-to-end multi-dataset verification suite

## Real-World Application Scenarios (Tier 4)
| # | Scenario | Features Exercised | Complexity |
|---|----------|--------------------|------------|
| 1 | End-to-end OptiPrime HEK293T -> HeLa paired adaptation with OT alignment | F3, F7, F10, F14 | High |
| 2 | PRIDICT2 multi-cell transfer with Continuous Soft Prompting vs Naive Concatenation | F4, F8, F10, F14 | High |
| 3 | TableShift ACSIncome geographic shift with Dynamic Residual Gating | F1, F9, F10 | Medium |
| 4 | TableShift HELOC risk threshold shift with OT vs Target-Only | F2, F7, F9 | Medium |
| 5 | Synthetic Controlled Shift (Covariate vs Concept) validation of failure modes | F5, F6, F7, F8, F9 | High |

## Coverage Thresholds
- Tier 1: >=5 per feature
- Tier 2: >=5 per feature (where boundaries/corners exist)
- Tier 3: Pairwise coverage of major feature interactions
- Tier 4: >=5 realistic application scenarios
