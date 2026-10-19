# Repository Cleanup & Asset Audit Log

**Audit Date**: 2026-09-13  
**Auditing Agent**: Worker 2 (`worker_cleanup_catalog_smoke`)  
**Target Environment**: `/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python`  
**Project Root**: `/Users/sunxiran/meeeee/research/tfmgeneedit`  

---

## 1. Executive Summary & Protection Redlines

In accordance with project governance requirements (R2) and the upstream Explorer 3 audit findings, this document provides an exhaustive, forensically verifiable record of all deleted markdown files, transient presentation build logs, operating system metadata, and Python bytecode caches.

### Strict Protection Verification
- **Zero Raw Data Modification**: Absolute protection of `data/` was enforced. Zero files or directories within `data/` were modified or deleted.
- **Zero Experimental Artifact Damage**: All experimental Parquet datasets, evaluation CSVs, model checkpoint weights, and legitimate scientific reports remain strictly intact.
- **Ownership Boundaries**: `EXPERIMENT_LEDGER.md` and `MODULAR_DECOUPLING_PLAN.md` are strictly reserved for Worker 1 and were not modified.

---

## 2. Audit of Deleted Obsolete & Misleading Markdown Files (15 Files)

All 15 target markdown files identified by Explorer 3 were audited for file size and SHA256 checksum immediately prior to deletion.

| ID | Pre-Deletion SHA-256 Checksum | Size | Category | File Path | Technical Justification |
|:---|:---|:---:|:---|:---|:---|
| **DEL-01** | `075c432c132a52eac4edf6c154306144a7ee492af0da9a3c3c357de221c78538` | 206 B | Empty Roadmap Skeleton | `workspace/xudongran/experiments/tfm_next_step_validation/00_main_result_freeze/README.md` | Skeleton placeholder for unexecuted roadmap step 00; directory contained no code, data, or experimental results. |
| **DEL-02** | `ed4ddaf7d22ca8bab35564220362535198dff657cbb7fedcd37f38a04e9717d9` | 193 B | Empty Roadmap Skeleton | `workspace/xudongran/experiments/tfm_next_step_validation/02_real_sequence_pair_design/README.md` | Skeleton placeholder for unexecuted roadmap step 02; directory contained no code, data, or experimental results. |
| **DEL-03** | `c184956497f837bd3d0979e1d09acf5a93af5c30dc05e4aabd08828a7d5ac3c1` | 196 B | Empty Roadmap Skeleton | `workspace/xudongran/experiments/tfm_next_step_validation/03_wetlab_candidate_panel/README.md` | Skeleton placeholder for unexecuted roadmap step 03; directory contained no code, data, or experimental results. |
| **DEL-04** | `ac15eb1ecdc4c55a325d515ef0e575305f16839074bf88ca59a83d3bbb90a8fa` | 203 B | Empty Roadmap Skeleton | `workspace/xudongran/experiments/tfm_next_step_validation/04_context_source_ablation/README.md` | Skeleton placeholder for unexecuted roadmap step 04; directory contained no code, data, or experimental results. |
| **DEL-05** | `408f3fbcc81a4269fe5932812c8a23f4a92c73457a61b14dcb6cbaa7875db8ec` | 155 B | Empty Roadmap Skeleton | `workspace/xudongran/experiments/tfm_next_step_validation/05_unseen_locus_generalization/README.md` | Skeleton placeholder for unexecuted roadmap step 05; directory contained no code, data, or experimental results. |
| **DEL-06** | `488a06b47f1c78aa5d4a81ea7a1109a4a07755227bc81eff7723c5c4845dc8ad` | 150 B | Empty Roadmap Skeleton | `workspace/xudongran/experiments/tfm_next_step_validation/06_conditional_feature_perturbation/README.md` | Skeleton placeholder for unexecuted roadmap step 06; directory contained no code, data, or experimental results. |
| **DEL-07** | `7576b8782f29ef2a965a82250bf553929f7583b67cc69d7ce2668bca5292202a` | 165 B | Empty Roadmap Skeleton | `workspace/xudongran/experiments/tfm_next_step_validation/07_groupwise_orthogonalization/README.md` | Skeleton placeholder for unexecuted roadmap step 07; directory contained no code, data, or experimental results. |
| **DEL-08** | `19a461eada5c2c4602b4d48a5275af6de94e17bdc0f0ea1d258bc498fba1cb48` | 144 B | Empty Roadmap Skeleton | `workspace/xudongran/experiments/tfm_next_step_validation/08_pathway_interaction_timecourse/README.md` | Skeleton placeholder for unexecuted roadmap step 08; directory contained no code, data, or experimental results. |
| **DEL-09** | `a30c9533c723a08d6b30b6896f8320fb6824be71334d522f955b48f420a8940b` | 146 B | Empty Roadmap Skeleton | `workspace/xudongran/experiments/tfm_next_step_validation/09_mechanism_collaboration/README.md` | Skeleton placeholder for unexecuted roadmap step 09; directory contained no code, data, or experimental results. |
| **DEL-10** | `b6d6a9ec3cb150ca3dab3ac957967219443bbca49e33c5873aae84c58d83508c` | 149 B | Empty Folder Placeholder | `workspace/xudongran/experiments/tfm_next_step_validation/reports/README.md` | Unused reports directory placeholder containing zero reports or outputs. |
| **DEL-11** | `636f5ddaf9125bbe887aa45e2df681675c9af6d1aefc1d23f91c8234d517d39c` | 149 B | Empty Folder Placeholder | `workspace/xudongran/experiments/tfm_next_step_validation/shared/README.md` | Unused shared directory placeholder containing zero code or utilities. |
| **DEL-12** | `22e42135ff52fbc9e9fd89f805cebaafa8a8af9efed74b9825af5b54aa790463` | 137 B | Redundant Scrap Stub | `workspace/xudongran/experiments/cheap_to_expensive_optimization/results/tabpfn3_full179_20260910/STATUS.md` | Redundant 5-line status stub superseded by comprehensive RESULTS.md and BENCHMARK_REPORT.md in the exact same directory. |
| **DEL-13** | `6d3670f218f3f66ec91154eb628468514edc415e96095ddd00229d9b44503fa4` | 768 B | Redundant Scrap Stub | `workspace/xudongran/experiments/cross_literature_calibration/RUN_64SHOT.md` | Temporary launch command memo superseded by results/real_batched_64shot_7gpu_20260910/RESULTS.md and canonical README.md. |
| **DEL-14** | `7189af2fb0911a4600158e625aeeb7917599f2477ae72358433138cadf20723d` | 2004 B | Contradictory & Misleading | `workspace/xudongran/experiments/cross_literature_calibration/reports/CALIBRATION_REPORT.md` | Reported early synthetic mock numbers (Spearman 0.8566 for k=4) claiming in-context calibration easily succeeds; directly contradicted and disproven by the real 7-GPU batched experiment (0.7407 target-only vs 0.6785 mixed). |
| **DEL-15** | `fac247ae2d2b07aaca7bcae56ba9075a3fc8088b245c39df0fa5e7a2d1f8b0af` | 71954 B | Obsolete & Broken Draft | `workspace/wangheyi/PE arena/技术路线与执行步骤.md` | Obsolete initial brainstorm draft containing invalid machine-specific local paths (/Users/kmaycial/...), outdated baseline assumptions, and contradictory research claims. |

### Directory Structure Cleaned
The 11 empty skeleton directories under `workspace/xudongran/experiments/tfm_next_step_validation/` (corresponding to steps `00`, `02`, `03`, `04`, `05`, `06`, `07`, `08`, `09`, `reports`, and `shared`), which became completely empty upon removal of the 3-line README stubs, were cleanly removed to eliminate filesystem clutter. The active validation experiment packages (`01_tfm_optiprime_pseudorate_alignment` and `13_tfm_intervention_experiment`) and the master `workspace/xudongran/experiments/tfm_next_step_validation/README.md` remain fully operational.

---

## 3. Audit of Deleted Transient Build & QA Reports

| File Path | Pre-Deletion SHA-256 | Size | Justification |
|:---|:---|:---:|:---|
| `workspace/sunxiran/presentations/tfm_pe_teacher_report_20260818/output/qa_report.md` | `7fb68393e8eec2e6f49fc1030e2f3d53ba0fa324fc2ee876ec485ce70e945c11` | 463 B | Transient build QA report generated during python-pptx / LibreOffice slide compilation on 2026-08-18. |

---

## 4. Audit of Cleaned Operating System Artifacts (.DS_Store)

A total of 10 macOS Finder metadata `.DS_Store` files outside of `data/` were audited and removed.

| Relative File Path | Pre-Deletion SHA-256 | Size | Justification |
|:---|:---|:---:|:---|
| `.DS_Store` | `e377626fc968393566141a0b5b158097d6fb58f700d83296c023d8c279cbeaa4` | 6148 B | macOS Finder directory attribute cache |
| `projects/.DS_Store` | `3b7bca06cfdbcb0a22ebaf11357da444e27f46399c5453dc66e074e64f7cbe32` | 6148 B | macOS Finder directory attribute cache |
| `projects/prime-editing-tfm/.DS_Store` | `a3d6ebddcfeb3f22588c83a15dccecb00a64dc386927d86f7b198c691361c77c` | 6148 B | macOS Finder directory attribute cache |
| `projects/prime-editing-tfm/reference-papers/.DS_Store` | `ad755a507eebfa4905cf71490219ca71a62961d769c3a9d1858a7f9202f5a5c6` | 6148 B | macOS Finder directory attribute cache |
| `workspace/.DS_Store` | `fc17c06cbef8f9ae321481b2383fc2e04e4604ecda1d683713063f350c399b66` | 6148 B | macOS Finder directory attribute cache |
| `workspace/sunxiran/presentations/tfm_pe_teacher_report_20260818/.DS_Store` | `b0b65a5e38104866f856f6755ec5845c4707662cf062d512a81cf26cae7a6839` | 6148 B | macOS Finder directory attribute cache |
| `workspace/sunxiran/presentations/tfm_pe_teacher_report_20260818/output/.DS_Store` | `a718fe3cf17d23d83d1cff15cf2339d107fb727339d123d4ca9d5d8bc93a9d94` | 6148 B | macOS Finder directory attribute cache |
| `workspace/xudongran/.DS_Store` | `182747fcfeaa1195610ec871c56f7535b6a7c36a4d70ec6e66e74b76e1a5f49c` | 6148 B | macOS Finder directory attribute cache |
| `workspace/xudongran/reports/.DS_Store` | `fcfc6f49466be9a1e05030e4609ba09d3ee387d853b0e1279cf1863583ec62b0` | 6148 B | macOS Finder directory attribute cache |
| `workspace/xudongran/reports/figures/.DS_Store` | `728d11c0f04c6ca9c2e01dfec086dc3c1e22be58d4a96fb992837bc383617be3` | 6148 B | macOS Finder directory attribute cache |

---

## 5. Audit of Cleaned Python Bytecode Caches (__pycache__)

A total of 16 `__pycache__` directories containing 87 compiled `.pyc` files across the codebase were purged.

| Cache Directory Path | Files Cleared | Purpose |
|:---|:---:|:---|
| `src/tfm_pe/__pycache__` | 4 files | Python compiled bytecode cache |
| `src/tfm_pe/data/__pycache__` | 6 files | Python compiled bytecode cache |
| `src/tfm_pe/data/unified/__pycache__` | 4 files | Python compiled bytecode cache |
| `src/tfm_pe/generation/__pycache__` | 1 files | Python compiled bytecode cache |
| `src/tfm_pe/generation/pridict2/__pycache__` | 2 files | Python compiled bytecode cache |
| `src/tfm_pe/modeling/__pycache__` | 2 files | Python compiled bytecode cache |
| `tests/__pycache__` | 2 files | Python compiled bytecode cache |
| `workspace/sunxiran/experiments/feature_perturbation_regimes/__pycache__` | 1 files | Python compiled bytecode cache |
| `workspace/sunxiran/experiments/in_silico_bo/insilico_bo/__pycache__` | 9 files | Python compiled bytecode cache |
| `workspace/sunxiran/experiments/in_silico_bo/tests/__pycache__` | 1 files | Python compiled bytecode cache |
| `workspace/sunxiran/experiments/unipe_domain_unification/tests/__pycache__` | 11 files | Python compiled bytecode cache |
| `workspace/sunxiran/experiments/unipe_domain_unification/unipe/__pycache__` | 23 files | Python compiled bytecode cache |
| `workspace/sunxiran/experiments/unipe_domain_unification/unipe/nshot/__pycache__` | 8 files | Python compiled bytecode cache |
| `workspace/xudongran/experiments/cheap_to_expensive_optimization/__pycache__` | 8 files | Python compiled bytecode cache |
| `workspace/xudongran/experiments/cross_literature_calibration/__pycache__` | 4 files | Python compiled bytecode cache |
| `workspace/xudongran/scripts/__pycache__` | 1 files | Python compiled bytecode cache |

---

## 6. Post-Cleanup Verification Checklist

- [x] 15/15 target markdown files confirmed deleted.
- [x] 11 empty skeleton directories in `tfm_next_step_validation` removed.
- [x] Transient `qa_report.md` confirmed deleted.
- [x] 10 `.DS_Store` files removed from workspace and project trees.
- [x] 16 `__pycache__` directories purged.
- [x] `data/` directory completely untouched (0 raw files modified).
- [x] All 5 core test and figure generation smoke suites pass with exit code 0 post-cleanup.

---
**Auditor Signature**: Worker 2 (Cleanup, Catalog & Smoke Testing)
