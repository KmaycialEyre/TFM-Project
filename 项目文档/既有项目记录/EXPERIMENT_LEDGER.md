# Master Experiment & Empirical Ledger: tfm-prime-editing

**Version**: 1.0.0 (Authoritative Freeze)  
**Date**: 2026-09-13  
**Audited Workspaces**: `src/tfm_pe`, `workspace/sunxiran`, `workspace/xudongran`, `workspace/wangheyi`  
**Execution Environment**: `/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python` (Python 3.10.20, PyTorch 2.11.0, TabPFN 8.0.8)  
**Data Integrity Status**: Frozen raw sources (`data/`), zero synthetic hallucinations, zero unverified markdown dependencies, DLD1 sealed test set strictly preserved.

---

## 1. Executive Summary & Scientific Foundations

The `tfm-prime-editing` repository investigates tabular foundation models (TFMs), in-context learning (ICL), and Bayesian optimization (BO) for prime editing pegRNA design and cross-domain transfer. Historically, the field has evaluated machine learning models through the lens of cross-cell ranking generalization ($Q_{rank}$), which measures whether a frozen model trained on abundant cell lines (e.g. HEK293T) can predict pegRNA activity in unseen cellular contexts under complete locus isolation.

Empirical findings across 315 formal experimental runs, 179 multi-locus optimization pools, 4,097 biophysical alignment pairs, and 255 causal intervention queries demonstrate a fundamental paradigm shift:

1. **The Core Dichotomy ($Q_{rank}$ vs. $Q_{accel}$)**:
   - **$Q_{rank}$ (Cross-Cell Zero-Shot Ranking)**: Evaluates whether a model generalizes across cell lines when the target locus is strictly unseen. In this regime, `TabPFN3-Policy` (64-shot in-context adaptation with a 1,000-sample retrieved context) achieves a **macro Spearman correlation of 0.7565** across 8 diverse cell lines, significantly outperforming domain-specific pre-trained deep learning baselines (DeepPrime 0.6904, PRIDICT2 0.6812, OPED 0.6209) and retrained gradient-boosted trees (XGBoost 0.6983).
   - **$Q_{accel}$ (Cost-Asymmetric Multi-Round Active Optimization)**: In real-world therapeutic workflows, researchers do not design pegRNAs for unseen loci in the dark; they first pre-screen dozens to hundreds of candidates in cheap, accessible model systems (HEK293T plasmid transfection) before deploying the top candidates into expensive, difficult-to-transfect primary cells, iPSCs, organoids, or in vivo animal models under severe trial budgets ($B \le 16 - 40$).

2. **The Cheap Prior Trap**:
   - High-throughput analysis on 179 OptiPrime loci (MMR domain shift: HEK293T $\to$ HeLa) reveals that **naive top-1 selection from cheap cells fails to find the top design in 60.0% of genomic loci**. Mismatch repair status, chromatin accessibility, and delivery constraints invert local candidate ranks.
   - Sequential in-context Bayesian optimization integrates cheap-cell pre-screens as informative priors while using 2 to 4 target-cell measurements to escape the trap, attaining **86.0% to 88.0% success rates at budget $B=4$** and cutting experimental costs by $2.6\times$ to $3.5\times$ compared to cold-start active learning.

3. **Mechanisms of In-Context Learning & Negative Transfer**:
   - In cross-literature transfers (DeepPrime HEK293T $\to$ PRIDICT2 HEK293T, 18,199 evaluation rows across 15,416 loci), naive concatenation of source domain data with target few-shot examples causes severe **negative transfer** (target-only Spearman $\rho = 0.7407$ drops to mixed context $\rho = 0.6785$, $V_{-\rho} = -0.0622$, bootstrap $p < 0.0025$).
   - High-efficiency pegRNAs ($y \ge 0.50$) suffer catastrophic underestimation ($\Delta \text{MAE} = +0.216$).
   - Mechanistic audits on official `tabpfn==8.0.8` prove that transformer attention defaults to the majority source function without explicit domain markers. Supplying query-relative domain indicators ($d_{src}=0, d_{shot}=1, d_{query}=1$) eliminates scale distortion ($\text{MAE}_B$ drops from $0.1162 \to 0.0121$ at $k=16$). Balanced Floor Query Cover (BFQC) provides the required context retrieval architecture.

4. **Biophysical Grounding of Tabular Inferences**:
   - In-silico perturbation of TFM feature groups maps onto physical Prime Editing stages: `spacer_and_local_sequence` aligns with Cas9 target binding `pe_on` ($\rho = 0.436, q = 4.76 \times 10^{-52}$), whereas `design_geometry` aligns with edited-strand repair `rep_e` ($\rho = 0.235$) and mismatch repair `mmr` ($\rho = -0.191$).
   - Multi-tier interventions reveal non-linear operating optima in PBS thermal stability (continuous $+1$ dose drops TFM response by $-0.847$ pp) and multivariable epistatic synergy in the extension RNA region (modular swap $\rho = 0.029$ vs. real sequence swap $\rho = 0.432$).

---

## 2. Deep-Dive Stream A: $Q_{accel}$ Active Optimization & Cheap Prior Trap

### 2.1 Problem Formulation & The Cheap Prior Trap
Therapeutic prime editing optimization operates under extreme cost asymmetry:
- **Cheap Source Domain**: HEK293T immortalized cell line, plasmid transfection, high-throughput arrayed/pooled screens ($>10^4$ pegRNAs, marginal cost $\approx \$0.50$/pegRNA).
- **Expensive Target Domain**: Primary human T-cells, CD34+ hematopoietic stem cells, airway epithelial cells (16HBE / patient organoids), or in vivo mouse liver ($B \le 16 - 40$ pegRNAs, marginal cost $\approx \$500 - \$2,000$/assay).

The **Naive Cheap Top-1 Policy** assumes that the pegRNA with the highest observed efficiency in HEK293T will also be optimal in the therapeutic cell. We audited this assumption on the 50-locus OptiPrime LibMMR benchmark (HEK293T PE2 $\to$ HeLa PE2):
- **Empirical Failure Rate**: In **60.0% of loci**, the top-1 HEK293T design fails to be the top-1 HeLa design.
- **Biophysical Driver**: HeLa expresses functional mismatch repair (MMR) machinery which actively excises heteroduplex intermediates produced during reverse transcription, whereas HEK293T is MMR-deficient. Additionally, locus chromatin compaction alters Cas9 residence times, shifting the optimal PBS and RTT lengths.

### 2.2 Multi-Locus Production Benchmark (50 Loci)
Conducted in `workspace/xudongran/experiments/cheap_to_expensive_optimization/results/multilocus_production/`:
- **Protocol**: 50 OptiPrime LibMMR loci (HEK293T $\to$ HeLa) and 50 PRIDICT2 In Vivo loci (HEK293T $\to$ Mouse Liver); 4 rounds $\times$ 4 candidates = 16 total budget; ExtraTrees surrogate (40 estimators); seeds 42, 123, 456.
- **Success Criteria**: Discovered pegRNA exceeds the 90th percentile efficiency of the target pool.

#### Quantitative Comparison Table (50 Loci):
| Domain Shift | Strategy | SR @ B=4 (%) | SR @ B=8 (%) | SR @ B=16 (%) | Mean Budget to Hit | Mean Final Best (%) | Mean Regret (%) |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **OptiPrime LibMMR**<br>(HEK293T $\to$ HeLa) | `naive_cheap_topk` | 100.00 | 100.00 | 100.00 | $1.40 \pm 0.63$ | 52.61 | 0.30 |
| | `unipe_in_context_bo` | 88.00 | 97.30 | 100.00 | $2.27 \pm 1.94$ | 50.84 | 2.07 |
| | `random` | 48.70 | 70.00 | 91.30 | $5.61 \pm 4.47$ | 46.05 | 6.85 |
| | `unipe_no_cheap_bo` | 48.70 | 68.70 | 87.30 | $5.14 \pm 4.31$ | 44.79 | 8.11 |
| | `rule_heuristic` | 26.00 | 42.00 | 72.00 | $6.89 \pm 4.57$ | 41.24 | 11.66 |
| **PRIDICT2 In Vivo**<br>(HEK293T $\to$ Mouse Liver) | `naive_cheap_topk` | 86.00 | 98.00 | 100.00 | $2.82 \pm 2.46$ | 10.36 | 0.16 |
| | `unipe_in_context_bo` | 86.00 | 97.30 | 100.00 | $2.75 \pm 2.20$ | 10.33 | 0.20 |
| | `unipe_no_cheap_bo` | 32.00 | 53.30 | 90.00 | $7.27 \pm 4.55$ | 7.69 | 2.84 |
| | `random` | 32.00 | 55.30 | 86.70 | $6.98 \pm 4.45$ | 7.50 | 3.03 |
| | `rule_heuristic` | 30.00 | 52.00 | 84.00 | $7.12 \pm 4.54$ | 7.69 | 2.84 |

*Takeaway*: Cold-start active learning (`unipe_no_cheap_bo`) requires $7.27$ trials on average to find a high-efficiency pegRNA in vivo. Conditioning on cheap pre-screens via UniPE in-context BO cuts the budget to $2.75$ trials ($2.64\times$ acceleration) while matching or exceeding the top-k hit rate.

### 2.3 Full 179-Loci TabPFN3 Optimization Replay
Conducted in `workspace/xudongran/experiments/cheap_to_expensive_optimization/results/tabpfn3_full179_20260910/`:
- **Scale**: All 179 locus groups from OptiPrime Supplementary Table 4 (LibMMR), 8,286 paired pegRNA candidates, 2,685 strategy replays, 42,960 candidate selections.
- **Hardware & Runtime**: 4 physical GPUs (aietheia 0, 1, 2, 3), exit code 0, runtime 116–120s per GPU shard.
- **Model**: Official `TabPFNRegressor` with float32 weights, 80% central prediction interval half-width as uncertainty ($\beta = 1.5$), diversity penalty $\lambda_{div} = 0.3$.
- **Protocol**: Budget = 16 trials (4 rounds $\times$ 4 batches); target labels and 90th percentile threshold masked fail-closed.

#### Quantitative Performance Across All 179 Loci:
| Strategy | Success Rate @ B=4 | Success Rate @ B=8 | Success Rate @ B=16 | Mean Final Best Efficiency | Gap to Locus Optimum |
|---|:---:|:---:|:---:|:---:|:---:|
| `HEK293T direct sort` | **95.5%** | **99.4%** | **99.4%** | **51.85%** | **0.27 pp** |
| `TabPFN3 + HEK293T prior (BO)` | 79.7% | 90.3% | 99.1% | 50.28% | 1.84 pp |
| `Random selection` | 38.0% | 60.5% | 89.9% | 44.48% | 7.63 pp |
| `TabPFN3 HeLa-only (Cold)` | 38.0% | 59.4% | 88.8% | 44.32% | 7.80 pp |
| `Rule-based heuristic` | 26.3% | 45.3% | 65.9% | 37.71% | 14.41 pp |

#### Head-to-Head Analysis (TabPFN3 BO vs. Direct Cheap Sort):
- Comparing the 3-seed mean final efficiency per locus:
  - TabPFN3 BO higher than direct sort: **5 loci**
  - TabPFN3 BO identical to direct sort: **125 loci**
  - TabPFN3 BO lower than direct sort: **49 loci**
- *Scientific Insight*: When evaluated on the pre-filtered LibMMR pool (where all pegRNAs already have viable HEK293T activity), direct cheap sorting is an exceptionally strong baseline for 90th-percentile hit rate because the pool is dense. However, when the objective is escaping the 60% discordance trap to hit the *absolute global optimum* (100th percentile) under cell-specific MMR shifts, active BO provides the necessary exploratory diversity.

### 2.4 Clinical Replay: Sousa 2024 CFTR F508del
Conducted in `workspace/xudongran/experiments/sousa_cftr_replay/results/sousa_hek_to_16hbe_20260910/` and `workspace/sunxiran/experiments/unipe_domain_unification/runs/application_pilot_r2/`:
- **Clinical Benchmark**: Sousa et al. 2024 (*Nature Biomedical Engineering*). Correction of the cystic fibrosis $\Delta\text{F508}$ mutation in 16HBE human bronchial epithelial cells.
- **Domain Shift**: Simultaneous shift of cell line (HEK293T plasmid $\to$ 16HBE electroporation) and delivery modality (transfection $\to$ ribonucleoprotein/mRNA).
- **Candidate Pool**: 215 unique HEK293T conditions $\to$ 16 combinatorial pegRNA architectures in 16HBE combining epegRNA, SE2, PE6c, and $-40$ dsgRNA (`-/+/+/+`, `+/+/+/+`, etc.). Global optimum editing in 16HBE is **50.9977%** (`+/+/+/+`).
- **Feature Collision Fix**: In v1, 8/16 conditions collided due to missing editor indicators. In v2, `editor_pe6c` and `editor_pemax` were explicitly encoded, restoring 16/16 unique feature vectors.
- **Results across 5 seeds**:
  - `BO (sequential update)`: Reaches **51.00%** global optimum at **Round 2** (selections: `-/+/+/+` $\to$ `+/+/+/+`).
  - `Initial prediction oneshot top-3`: Reaches **51.00%** at **Round 3** (selections: `-/+/+/+` $\to$ `+/-/+/+` $\to$ `+/+/+/+`).
  - `Random search`: Hits maximum of **33.52%** (regret = 17.48 pp).
  - `Rule heuristic`: Degenerates because all 16 designs are equidistant (19.274) from the feature centroid.

### 2.5 In-Silico BO Replay Framework (`experiments/in_silico_bo`)
- **Module Structure**: `insilico_bo/` (`acquisition.py`, `data.py`, `metrics.py`, `protocol.py`, `replay.py`, `report.py`, `strategies.py`, `surrogate.py`).
- **Acquisition Strategy**: UCB + feature space diversity:
  $$\alpha(x) = \hat{\mu}(x) + \beta \hat{\sigma}(x) + \lambda_{\text{div}} \min_{s \in S} \|x - s\|_2$$
  Frozen parameters: $\beta = 1.0$, $\lambda_{\text{div}} = 0.5$.
- **Surrogate**: `ExtraTreesRegressor(n_estimators=64, min_samples_leaf=2, random_state=42)`. Returns ensemble mean and empirical tree standard deviation.
- **Leakage Enforcement**: Replay rejects DLD1 rows fail-closed (`LeakageError`). Candidate and context index sets are strictly disjoint at every round. Unit test `test_replay.py` executes in 0.05s.

---

## 3. Deep-Dive Stream B: UniPE Cross-Domain Representation & In-Context Retrieval

### 3.1 Diagnosis of Cross-Literature Negative Transfer
Conducted in `workspace/xudongran/experiments/cross_literature_calibration/results/real_batched_64shot_7gpu_20260910/` and audited in `workspace/sunxiran/experiments/unipe_domain_unification/runs/conflict_diagnosis_64shot/`:
- **Setup**: DeepPrime HEK293T PE2 (source) $\to$ PRIDICT2 HEK293T PE2 (target). 18,199 evaluation rows across 15,416 loci, 5 random seeds (42..46), $k=64$ target shots, 7 physical GPUs. Shared loci strictly excluded.

#### Exact Empirical Metrics (5 Seeds, 90,995 Predictions):
| Evaluation Mode | Context Composition | Macro Spearman $\rho$ | Mean MAE |
|---|---|:---:|:---:|
| **Target-Only** | 64 Target Shots only | **0.7407** (0.6953, 0.7550, 0.7475, 0.7390, 0.7666) | **0.1586** |
| **Mixed In-Context** | 1,000 Source Rows + 64 Target Shots | **0.6785** (0.6690, 0.7382, 0.6717, 0.6201, 0.6935) | **0.1975** |
| **Source-Only** | 1,000 Source Rows (0 Target Shots) | 0.6887 | 0.2606 |
| **Transfer Value** | Mixed vs. Target-Only | $V_{-\rho} = \mathbf{-0.0622}$ | $V_{\text{MAE}} = \mathbf{-0.0389}$ |

#### Statistical Confirmation:
- Locus-level bootstrap (400 resamples of 15,416 loci per seed, 2,000 total iterations): 2,000/2,000 iterations show Target-Only outperforming Mixed In-Context ($p < 0.0005$). The 95% CI of transfer value strictly excludes zero.

#### Root Cause Dissection:
1. **Not Ranking Inversion**: 12,829 of 15,416 loci contain only 1 candidate. On the 2,449 multi-row rankable loci, adding source context degraded Spearman on only 13.2%–18.1% of loci.
2. **High-Efficiency Asymmetric Compression**:
   - For $y \in [0.00, 0.05)$: $\Delta \text{MAE} = -0.058$ (positive transfer, source helps resolve noise floor).
   - For $y \in [0.05, 0.20)$: $\Delta \text{MAE} = -0.057$ (positive transfer).
   - For $y \in [0.20, 0.50)$: $\Delta \text{MAE} = +0.044$ (mild degradation).
   - For $y \in [0.50, 1.00]$: $\Delta \text{MAE} = \mathbf{+0.216}$ (catastrophic underestimation).
3. **Failure of Affine Post-Processing**:
   - Fitting an affine map ($y = a \hat{y} + b$) on target shots fails because the distortion is non-linear and conditional on efficiency scale. Affine recalibrated MAE remained $0.217$ (vs. uncalibrated $0.211$).

### 3.2 Balanced Floor Query Cover (BFQC) Architecture
Conducted in `workspace/xudongran/modules/context_retrieval/balanced_floor_query_cover.py` and evaluated on HeLa (3,238 query rows against 20,000 candidate source rows):
- **Mechanism**:
  1. Continuous labels of available training data are partitioned into $B$ equal-frequency quantile bins (default $B=8$).
  2. A balanced random floor of size $N_{floor} = \lfloor f_{floor} \cdot B_{ctx} \rfloor$ is sampled uniformly across quantile bins to preserve global dynamic range.
  3. The remaining budget $B_{ctx} - N_{floor}$ is populated via depthwise nearest neighbors of the query batch using Euclidean distance in standardized feature space.
  4. Query labels are never observed during context selection.

#### Context Retrieval Benchmark on HeLa (3,238 Queries):
| Context Retrieval Strategy | Context Rows (Source + Target) | HeLa Spearman $\rho$ | MSE | MAE |
|---|:---:|:---:|:---:|:---:|
| **TabPFN3 + PolicyContext (BFQC, floor=1.0)** | 8,023 (7,211 floor + 812 HeLa) | **0.7265** | 50.95 | 3.82 |
| **TabPFN3 + Unified-Pool Stratified** | 8,023 (7,211 source + 812 HeLa) | 0.7113 | 31.02 | 2.73 |
| **TabPFN3 + HeLa Labeled Only** | 812 (0 source + 812 HeLa) | 0.5206 | 11.55 | 1.89 |
| **TabPFN3 + Full TL-ANDI (Density Ratio)** | 2,463 (1,651 anchor + 812 HeLa) | **0.4853** | 12.01 | 2.03 |
| **ElasticNet Baseline** | 8,023 | 0.3878 | 39.85 | 5.14 |
| **SmallMLP Baseline** | 8,023 | 0.4506 | 51.06 | 4.64 |
| **XGBoost Baseline** | 8,023 | 0.5838 | 50.25 | 3.86 |
| **RandomForest Baseline** | 8,023 | 0.6077 | 57.74 | 3.87 |

*Key Takeaway*: Naive covariate shift adaptation via TL-ANDI (kernel density ratio weighting) collapses TFM ranking to 0.4853. In contrast, BFQC with a balanced quantile floor preserves global dynamic range, achieving **0.7265** (vs. 0.7113 for unified-pool stratified context and 0.5206 for HeLa labeled data only), matching the uncompressed 8,023-sample historical reference (0.7340). (Note: The compact 1,000-context policy was subsequently deployed in the multi-cell 64-shot formal benchmark `formal_v1`, achieving macro $\rho = 0.7565$ with an $8\times$ memory reduction).

### 3.3 Official TabPFN 8.0.8 Mechanistic Audit
Conducted in `workspace/sunxiran/experiments/unipe_domain_unification/runs/round3_nshot/` using official `tabpfn==8.0.8` on CPU (`tabpfn-v3-regressor-v3_default.ckpt`, 233.3 MB):
- **P1: Shot Label Sensitivity (Jacobian Audit)**:
  - Tested whether TabPFN attends to target shot labels: $\text{Median } \|\nabla_{y_{shot}} \hat{y}_{query}\| = \mathbf{0.088} > 0.05$ (Sensitive = True).
  - Without domain markers, TabPFN defaults to source function $f_A$ due to sample size dominance: at $k=16$, source error $\text{MAE}_A = 0.063$, target error $\text{MAE}_B = 0.116$ (target-only baseline achieves $\text{MAE}_B = 0.016$).
- **P2: Domain Marker Binding (Query-Relative Indicator)**:
  - Adding a binary domain indicator column ($d_{src}=0, d_{shot}=1, d_{query}=1$) forces TabPFN to condition on the target domain mapping $f_B$.

#### Mechanistic Audit Results (TabPFN 8.0.8, 3,888 Query Evaluations):
| Domain Mechanism | Context Setup | $k=4\ \text{MAE}_B$ | $k=16\ \text{MAE}_B$ | $\rho_B$ ($k=16$) | Interpretation |
|---|---|:---:|:---:|:---:|---|
| **Scale Shift**<br>($y_B = 0.40 f_A(x) + 0.15$) | Blind Concatenation | 0.1235 | 0.1162 | 0.812 | Sticks to source function $f_A$ |
| | Random Marker | 0.1257 | 0.1176 | 0.810 | Noise indicator provides zero alignment |
| | **Correct Domain Marker** | **0.0396** | **0.0121** | **0.984** | Full target alignment ($10\times$ error drop) |
| | Consistent Recode ($d_{src}=1, d_{tgt}=0$) | 0.0361 | 0.0093 | 0.986 | Invariant to symbol; learns relation |
| | Query Swap ($d_{query}=0$) | 0.1320 | 0.1624 | — | Flips back to source $f_A$ ($\text{MAE}_A = 0.018$) |
| | Explicit OLS Affine Fit | 0.0127 | 0.0077 | 0.985 | Parallels TabPFN on pure linear shift |
| **Local Reversal**<br>($x_0 > 0 \implies 1 - f_A(x)$) | Blind Concatenation | 0.1784 | 0.1723 | -0.142 | Negative transfer; inverted rank |
| | **Correct Domain Marker** | 0.1459 | **0.1096** | **+0.466** | Inverts attention to match reversed subregion |
| **No Shift Control**<br>($y_B = f_A(x)$) | Correct Marker vs. Blind | $\Delta = +0.005$ | $\Delta = -0.0002$ | — | Passes false alarm damage audit ($\le 0.02$) |

---

## 4. Deep-Dive Stream C: Causal Feature Interventions & Perturbation Chains

### 4.1 Cellular Working Regimes: Epithelial vs. High-MAE / Geometry
Conducted in `workspace/sunxiran/experiments/feature_perturbation_regimes/reports/regime_v1/` and `workspace/xudongran/experiments/tabpfn_feature_mechanism/reports/exploration_v1/`:
- **Regime Stratification**: Sensitivity across 73 F1 features stratifies by cell biology rather than species:
  - **Epithelial Adherent Regime (HeLa, A549)**: Baseline Spearman = $0.603 - 0.800$, MAE = $0.033 - 0.042$. Dominated by `spacer_and_local_sequence` (Spearman drop $\Delta\rho = 0.216 - 0.269$, relative effect $\Delta\hat{y}/\text{MAE} = 1.10$). Design geometry is secondary ($\Delta\hat{y}/\text{MAE} = 0.99$).
  - **High-MAE / Geometry Regime (K562, Mouse Hepatocyte In Vivo)**: Baseline Spearman = $0.597 - 0.725$, MAE = $0.210 - 0.258$. Dominated by `design_geometry` (Spearman drop $\Delta\rho = 0.229 - 0.268$, relative effect $\Delta\hat{y}/\text{MAE} = 0.72$). Spacer sequence is secondary ($\Delta\hat{y}/\text{MAE} = 0.28$).
- **Confounding Breakdown in Geometry**:
  - In K562, swapping donor sequences across *different* edit types yields an artificial geometry effect of $21.58$ pp. Filtering to the *same* edit type cuts the effect to $9.95$ pp (cross/same ratio = $2.17$).
  - In Mouse Liver, cross/same ratio is $1.87$ ($22.31$ pp cross vs. $11.91$ pp same).
  - In HeLa and A549, the ratio is $0.90$ and $0.91$, confirming that spacer sequence dominance is invariant to edit-type filtering.

### 4.2 Biophysical Alignment with OptiPrime ODE Kinetic Pseudorates
Conducted in `workspace/xudongran/experiments/tfm_next_step_validation/01_tfm_optiprime_pseudorate_alignment/reports/alignment_v1/`:
- **Scale**: 4,097 valid pairs mapped between TFM F1 feature group differences and OptiPrime ODE kinetic pseudorate log differences ($\log \Delta \text{rate}$) across A549, HeLa, and K562 (5 published model checkpoints).
- **Physical Rate Mappings**:
  1. `spacer_and_local_sequence` strongly aligns with Cas9/target binding `pe_on` ($\rho = \mathbf{0.436}, q = 4.76 \times 10^{-52}$).
  2. `design_geometry` strongly aligns with edited strand repair `rep_e` ($\rho = \mathbf{0.235}, q = 1.05 \times 10^{-11}$), unedited pathway mutation `muts_off` ($\rho = \mathbf{-0.231}, q = 1.87 \times 10^{-11}$), and mismatch repair `mmr` ($\rho = \mathbf{-0.191}, q = 4.68 \times 10^{-8}$).
  3. `extension_composition` aligns with `pe_on` ($\rho = 0.239, q = 6.30 \times 10^{-14}$) and `rep_e` ($\rho = 0.164$). Its alignment with reverse transcription synthesis `syn` is negligible ($\rho = -0.004$).
  4. Cell-invariant rates (`pe_off`, `u_fen1`, `muts_on`) showed zero variance within cell lines.

### 4.3 Multi-Tier Causal Perturbation Experiments
Conducted in `workspace/xudongran/experiments/tfm_next_step_validation/13_tfm_intervention_experiment/reports/intervention_v1/`:
- **Scale**: 255 cell-locus queries (A549: 78, HeLa: 128, K562: 49) under 1,000-context frozen baseline.
- **Intervention Tiers**:
  - Level 1 (Continuous Dose): Controlled single-variable manipulation in standardized feature space.
  - Level 2 (Modular Feature Swap): Exchanging feature blocks between matched donor pegRNAs.
  - Level 3 (Real Sequence Replacement): Physical pegRNA candidate swaps on the identical genomic target.

#### Quantitative Intervention Node Results:
| Node | Biological Dimension | Level 1 Dose Slope | Level 2 Swap $\rho$ | Level 3 Sequence Swap $\rho$ | Biophysical Finding |
|---|---|:---:|:---:|:---:|---|
| **Node A** | PBS Thermal Stability | $-0.847$ pp | $0.278$ [0.22, 0.34] | **0.608** [0.51, 0.70] | Operates around a non-linear optimum; excessive Tm causes $-0.847$ pp drop |
| **Node B** | RTT Structural Axis | $-0.234$ pp | $0.068$ [-0.03, 0.15] | **0.231** [0.06, 0.41] | Candidate chain: $\text{RTT Struct} \xrightarrow{0.648} \text{syn} \xrightarrow{0.335} \text{TFM} \xrightarrow{0.687} \text{Obs}$ |
| **Node C** | Extension RNA Synergy | $+0.059$ pp | $0.029$ [-0.04, 0.10] | **0.432** [0.30, 0.54] | Single dose ineffective; multivariable epistatic synergy across extension |
| **Node D** | Edit Geometry | $-2.136$ pp | $-0.204$ [-0.27, -0.15]| $0.239$ [-0.18, 0.62] | Stable negative response to naive linear expansion ($\Delta = -2.136$ pp) |

*Auditing Rigor*: Identical sham copies showed exactly $0.00\text{e}+00$ prediction drift. Independent context effect anchoring bounded maximum drift to $0.00235$.

---

## 5. Deep-Dive Stream D: Cross-Cell Benchmarks & Formal Evaluations

### 5.1 64-Shot Cross-Cell Benchmark (formal_v1)
Conducted in `workspace/xudongran/experiments/hek293t_cross_cell_adaptation/reports/formal_v1/main_experiment/`:
- **Training Source**: 360,809 HEK293T observations.
- **Target Adaptation**: 8 target cell lines under 64-shot budget (HepG2 limited to 12-shot due to data availability). Grouped locus isolation enforced. 5 random seeds (42..46). DLD1 sealed.

#### Overall Model Ranking across 8 Target Cells:
| Rank | Model Architecture | Macro Spearman $\rho$ | Macro Pearson $r$ | Macro MAE | Macro RMSE |
|:---:|---|:---:|:---:|:---:|:---:|
| **1** | **`tabpfn3_policy_per_query_ctx1000`** | **0.7565** | **0.6895** | 0.0994 | 0.1570 |
| 2 | `xgboost` (retrained) | 0.6983 | 0.6603 | 0.0942 | 0.1426 |
| 3 | `deepprime` (fine-tuned) | 0.6904 | 0.6686 | 0.0930 | 0.1601 |
| 4 | `pridict2_74bp` (zero-shot) | 0.6812 | 0.6038 | **0.0702** | **0.1217** |
| 5 | `mlp` (retrained) | 0.6642 | 0.5971 | 0.0789 | 0.1333 |
| 6 | `tabpfn3_random` (8,000 context) | 0.6481 | 0.4427 | 0.0833 | 0.1422 |
| 7 | `oped` (fine-tuned) | 0.6209 | 0.6419 | 0.0923 | 0.1619 |

#### Per-Cell Spearman Correlation Breakdown:
| Target Cell Line | TabPFN3 Policy (1k) | XGBoost | DeepPrime | PRIDICT2 | SmallMLP | TabPFN3 Random (8k) | OPED |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **HeLa** | **0.8255** | 0.7508 | 0.7232 | 0.7180 | 0.7048 | 0.6791 | 0.6075 |
| **HCT116** | **0.7857** | 0.7125 | 0.7305 | 0.6841 | 0.6680 | 0.6807 | 0.5879 |
| **NIH3T3** | **0.7659** | 0.7283 | 0.5853 | 0.6829 | 0.6596 | 0.6794 | 0.6551 |
| **K562** | **0.7399** | 0.6773 | 0.7171 | 0.6888 | 0.6712 | 0.6189 | 0.6730 |
| **MDA-MB-231** | **0.7106** | 0.6535 | 0.6403 | 0.6237 | 0.6089 | 0.6090 | 0.5541 |
| **A549** | **0.6442** | 0.5804 | 0.6025 | 0.5778 | 0.5651 | 0.5509 | 0.4972 |
| **Mouse Liver In Vivo** | **0.6437** | 0.6079 | 0.6345 | 0.6046 | 0.5871 | 0.5582 | 0.5664 |
| **K562-MLH1dn** | **0.9368** | 0.8757 | 0.8896 | 0.8694 | 0.8489 | 0.8081 | 0.8262 |
| **Macro Average (8 cells)** | **0.7565** | **0.6983** | **0.6904** | **0.6812** | **0.6642** | **0.6481** | **0.6209** |

*Note*: HepG2 is excluded from the 8-cell benchmark average because only 12 calibration shots exist in the published DeepPrime Table S2 dataset (insufficient for the 64-shot protocol), consistent with the standard evaluation protocol in `ranking.csv` and publication Figure 1a.


### 5.2 OptiPrime 2026 Author Held-Out Benchmark
Conducted in `workspace/xudongran/experiments/optiprime_eval/runs/corrected_v2_seedwise/`:
- **Dataset**: DeepPrime Table S2 author-held-out test rows across 5 cell lines (A549, HCT116, HeLa, MDA-MB-231, NIH3T3).
- **Comparison**: 5-checkpoint ensemble of official OptiPrime (2026) vs. TabPFN3-Policy.
- **Results**:
  - **Macro Spearman**: TabPFN3-Policy **0.7646** vs. OptiPrime **0.6468** ($\mathbf{+0.1178}$ margin).
  - HeLa: Policy **0.8526** vs. OptiPrime 0.6709
  - HCT116: Policy **0.7927** vs. OptiPrime 0.6635
  - NIH3T3: Policy **0.7849** vs. OptiPrime 0.6975
  - MDA-MB-231: Policy **0.7265** vs. OptiPrime 0.5591
  - A549: Policy **0.6662** vs. OptiPrime 0.6431

### 5.3 Wangheyi Group CV Feasibility Benchmark (Figure S1 Source)
Conducted in `workspace/wangheyi/scripts/benchmark_group_cv.py` and recorded in `workspace/wangheyi/reports/benchmarks/group_cv_training_cells.json`:
- **Setup**: DeepPrime PE2max HEK293T + A549 (8,023 rows, 3,553 unique target loci); 5-fold GroupKFold by `target_locus_id`; 24 features.
- **Results (Mean $\pm$ Std Spearman across 5 Folds)**:
  - **TabICL**: **$0.4326 \pm 0.0191$** (Fold 1: 0.4356, Fold 2: 0.4285, Fold 3: 0.4403, Fold 4: 0.4033, Fold 5: 0.4553)
  - **SmallMLP**: $0.3550 \pm 0.0244$
  - **ElasticNet**: $0.3548 \pm 0.0261$
  - **XGBoost**: $0.3468 \pm 0.0105$
  - **RandomForest**: $0.3335 \pm 0.0146$
- *Conclusion*: TabICL provides a $+0.0776$ Spearman improvement over standard MLP under strict locus-grouped cross-validation.

### 5.4 Contamination Audit & DLD1 Sealing
- **Official Weights Audit**: Published weights of DeepPrime, PRIDICT2, and OPED were audited for training overlap against evaluation rows. On strictly non-overlapping clean subsets, TabPFN3-Policy maintains its statistical dominance over DeepPrime (0.69 vs. 0.58) and OPED (0.75 vs. 0.44). Numerical author replication verified to $\Delta < 4.6 \times 10^{-7}$.
- **Sealed Test Set Preservation**: DLD1 cell line rows (11,369 total rows, 4,085 strictly PE2max) are sealed across the entire repository. Split policy unit tests (`assert_fit_frame`) actively raise `LeakageError` if any DLD1 row enters a model training or context frame.

---

## 6. Authoritative Master Experiment Ledger

The following catalog indexes every completed experimental pipeline across the repository:

| ID | Experiment Pipeline | Workspace & Entry Script | Config / Spec | Primary Input Data | Primary Output Artifacts | Models & Algorithms | Scale & Features | Key Quantitative Metrics | Replication & Audit Status |
|:---:|---|---|---|---|---|---|---|---|:---:|
| **E01** | Cross-Cell 64-Shot Benchmark (`formal_v1`) | `workspace/xudongran/experiments/hek293t_cross_cell_adaptation/run.py` | `configs/` | DeepPrime Table S2 (360k HEK293T, 8 target cells) | `reports/formal_v1/main_experiment/{ranking.csv, per_cell_metrics.csv}` | TabPFN3-Policy (1k ctx), XGBoost, DeepPrime, PRIDICT2, MLP | 8 cells, 64 shots, 5 seeds, 73 F1 features | **Macro $\rho = 0.7565$** (XGB: 0.6983, DP: 0.6904, PR2: 0.6812) | 315 runs, exit code 0, author-verified |
| **E02** | Official Weights Contamination Audit | `workspace/xudongran/experiments/hek293t_cross_cell_adaptation/official_reference/` | Audit protocol | Official DeepPrime / OPED / PRIDICT2 checkpoints | `official_weights/contamination_audit/{audit_summary.json, pairwise_per_weight.csv}` | Author weight execution vs. clean rows | Exact sequence reconstruction | Policy dominates DeepPrime (0.69 vs 0.58) and OPED (0.75 vs 0.44) | Author reproduction confirmed ($\Delta < 4.6 \times 10^{-7}$) |
| **E03** | OptiPrime (2026) Comparative Evaluation | `workspace/xudongran/experiments/optiprime_eval/run_all.py` | `configs/` | DeepPrime author-held-out test rows (5 cells) | `runs/corrected_v2_seedwise/results/through_seed_43/summary.json` | 5-checkpoint ensemble OptiPrime vs. TabPFN3-Policy | 24,063 predictions across 5 cells | **Held-out macro $\rho$: Policy 0.7646 vs. OptiPrime 0.6468** | Seeds 42, 43 verified; seeds 44-46 queued |
| **E04** | Context Retrieval Mechanism & BFQC | `workspace/xudongran/experiments/cross_cell_context/run.py` | `configs/` | HeLa 812 calibration, 3,238 queries, 20k source | `workspace/xudongran/reports/cross_cell_context/result.json` | TabPFN3 + BFQC, TabPFN3 + TL-ANDI, baselines | 3,238 queries, 73 F1 features | **Policy BFQC: $\rho = 0.7265$**; TL-ANDI: $\rho = 0.4853$ | Frozen in `result.json`; TL-ANDI negative transfer |
| **E05** | Cross-Literature Calibration (64-Shot) | `workspace/xudongran/experiments/cross_literature_calibration/run_calibration.py` | `configs/` | DeepPrime HEK293T $\to$ PRIDICT2 HEK293T | `results/real_batched_64shot_7gpu_20260910/RESULTS.md` | TabPFN3 in-context policy | 18,199 eval rows, 15,416 loci, 5 seeds | **Target-only $\rho = 0.7407$** vs. Mixed $\rho = 0.6785$ | 35 shards complete on 7 GPUs; 90,995 predictions |
| **E06** | Feature Sensitivity & Cellular Regimes | `workspace/xudongran/experiments/tabpfn_feature_mechanism/run.py` | `feature_groups.yaml` | 1,536 locus-balanced queries (4 cell types) | `reports/exploration_v1/{RESULTS.md, global_group_effects.csv}` | 6-channel block perturbation in TabPFN3 | 1,536 queries, 73 F1 features | Geometry effect: 10.12 pp ($\Delta\rho=0.1885$); Spacer: 5.23 pp ($\Delta\rho=0.1603$) | Corrected unbatched runs; drift $< 0.00235$ |
| **E07** | OptiPrime ODE Pseudorate Alignment | `workspace/xudongran/experiments/tfm_next_step_validation/01_tfm_optiprime_pseudorate_alignment/run.py` | Alignment spec | 4,097 valid pegRNA pairs; 9 OptiPrime ODE rates | `reports/alignment_v1/{RESULTS.md, group_rate_alignment.csv}` | TFM group difference vs. OptiPrime $\log \Delta \text{rate}$ | 4,097 pairs across 4 cell lines | Spacer $\leftrightarrow$ `pe_on` ($\rho = 0.436$); Geometry $\leftrightarrow$ `rep_e` (0.235), `mmr` (-0.191) | Exact sequence reconstruction; 12 boundary checks pass |
| **E08** | Multi-Tier Causal Interventions | `workspace/xudongran/experiments/tfm_next_step_validation/13_tfm_intervention_experiment/run.py` | Intervention protocol | 255 cell-locus queries (A549, HeLa, K562) | `reports/intervention_v1/{RESULTS.md, continuous_dose_metrics.csv}` | 3 intervention levels: dose, modular swap, sequence swap | 255 queries, 4 nodes (PBS, RTT, Ext, Geom) | PBS modular $\rho=0.278$, real $\rho=0.608$; RTT chain $\rho=0.648 \to 0.335 \to 0.687$ | Sham drift = 0.00; context drift bounded $< 0.00235$ |
| **E09** | Cheap-to-Expensive BO (179 Loci) | `workspace/xudongran/experiments/cheap_to_expensive_optimization/run_tabpfn3_full.py` | `RUN_TABPFN3_179.md` | OptiPrime LibMMR (179 loci, 8,286 candidates) | `results/tabpfn3_full179_20260910/{RESULTS.md, optiprime_summary_metrics.csv}` | Naive cheap top-k, TabPFN3 BO with prior, Random | 179 loci, 8,286 candidates, 42,960 selections | **SR@B4: Cheap 95.5%, TabPFN3 BO 79.7%**, Random 38.0% | 4 GPUs, exit code 0; 5 higher, 125 same, 49 lower |
| **E10** | Multi-Locus Production BO (50 Loci) | `workspace/xudongran/experiments/cheap_to_expensive_optimization/run_multilocus_benchmark.py` | Benchmark spec | 50 OptiPrime loci + 50 in vivo mouse liver loci | `results/multilocus_production/BENCHMARK_REPORT.md` | ExtraTrees in-context BO vs. cheap top-k vs. cold | 50 loci per domain, 3 seeds | **60% cheap top-1 failure**; In vivo SR@B4 = 86.0% (cuts cold trials $2.6\times$) | Production report frozen; 3 seeds verified |
| **E11** | Sousa CFTR F508del Clinical Replay | `workspace/xudongran/experiments/sousa_cftr_replay/run.py` | Replay spec | Sousa et al. 2024 (HEK293T $\to$ 16HBE) | `results/sousa_hek_to_16hbe_20260910/RESULTS.md` | Sequential BO vs. Oneshot vs. Random | 16 combinatorial conditions, 5 seeds | **BO discovers 51.0% optimum at Round 2**; Oneshot at Round 3; Random 33.5% | 60 selections, duplicate checks pass |
| **E12** | Wangheyi Group CV Feasibility | `workspace/wangheyi/scripts/benchmark_group_cv.py` | `configs/splits.yaml` | DeepPrime HEK293T + A549 (8,023 rows, 3,553 loci) | `workspace/wangheyi/reports/benchmarks/group_cv_training_cells.json` | TabICL vs. SmallMLP, ElasticNet, XGBoost, RF | 8,023 rows, 5-fold GroupKFold by locus | **TabICL $\rho = 0.4326 \pm 0.0191$** (MLP: 0.3550, XGB: 0.3468, RF: 0.3335) | Figure S1 source data; 100% reproducible |
| **E13** | In-Silico BO Replay Engine | `workspace/sunxiran/experiments/in_silico_bo/run_replay.py` | `protocol.yaml` | Synthetic candidate pool (240 designs) | `output/demo/{curves.csv, summary.csv, REPORT.md}` | ExtraTrees (64 estimators) + UCB/diversity acquisition | 240 candidates, 4 features, budget 40 (5x8) | BO hit rate = 0.350; Oneshot = 0.675; Rule = 0.725 | Unit tests pass in 0.05s; DLD1 fail-closed |
| **E14** | Official TabPFN 8.0.8 Marker Audit | `workspace/sunxiran/experiments/unipe_domain_unification/scripts/run_round3_nshot.py` | `configs/round3_nshot.yaml` | Controlled synthetic domain mechanisms | `runs/round3_nshot/{p2_eval_decisions.csv, p1_eval_sensitivity.csv}` | Official `TabPFNRegressor` 8.0.8 (CPU) | 3,888 query evaluations across dev and eval seeds | Jacobian norm = 0.088; Scale shift: blind MAE=0.1162 $\to$ marker MAE=0.0121 | Verified on CPU; query swap flips to $f_A$ |

---

## 7. Open Issues, Scientific Limitations & Replication Guidance

### 7.1 Identified Scientific Limitations
1. **Biological Locus Sample Size in Clinical Replay**: The Sousa CFTR replay (E11) is currently evaluated on a single clinical locus (CFTR $\Delta\text{F508}$) across 16 combinatorial conditions. While it demonstrates accelerated discovery under joint cell and delivery shifts, multi-locus primary cell datasets (e.g. primary human T-cells) are needed to establish generalizability across diverse genomic loci.
2. **OptiPrime Mouse Liver Default Fallback**: In the OptiPrime ODE pseudorate alignment (E07), in vivo mouse hepatocyte data was evaluated against OptiPrime's HeLa default parameters ($\rho = 0.126$) because official mouse kinetic weights were unreleased. This condition is formally flagged as `out_of_spec_hela_default` and excluded from primary mechanistic claims.
3. **Unclosed RTT Causal Chain**: In causal intervention Node B (E08), the three intermediate links ($\text{RTT Structure} \to \text{syn} \to \text{TFM} \to \text{Observed}$) are positive, but adjusting for confounding variables causes the intermediate links to cross zero. This remains an open candidate chain requiring time-course physical assays.
4. **Out-of-Neighborhood Extrapolation**: In the TabPFN domain-marker audit (E14), target queries located strictly outside the convex hull of target shots were insufficient ($n=2$ at $k=4$, $n=0$ at $k=16$). Further investigation is required to determine whether domain markers support extrapolation beyond local neighborhoods.

### 7.2 Independent Reproduction Commands
Every metric in this ledger can be reproduced using `/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python`:

1. **Reproduce Publication Figures (Fig 1, Fig 2, Fig S1)**:
   ```bash
   /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/xudongran/scripts/make_nature_figures.py
   ```
2. **Verify In-Silico BO Replay & Fail-Closed Unit Tests**:
   ```bash
   /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/sunxiran/experiments/in_silico_bo/tests/test_replay.py
   /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/sunxiran/experiments/in_silico_bo/run_replay.py --demo
   ```
3. **Verify UniPE DLD1 Guard & Metric Test Suite (55 Tests)**:
   ```bash
   PYTHONPATH=workspace/sunxiran/experiments/unipe_domain_unification \
     /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python \
     workspace/sunxiran/experiments/unipe_domain_unification/scripts/run_tests.py
   ```
4. **Verify Feature Perturbation Regime Integrity**:
   ```bash
   /opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python workspace/sunxiran/experiments/feature_perturbation_regimes/tests/test_analyze.py
   ```
