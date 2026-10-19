# Uni PE: Biophysics-Grounded Active Optimization and Biologist Toolkit for Prime Editing

## Run the measured GPU replay

From the repository root:

```bash
python 干实验/主动学习/uni-pe/run_active_replay.py --output results/ --gpus 1 2
```

The default real input is OptiPrime Supplementary Table 4, HEK293T PE2 -> HeLa
PE2. `--data` selects another copy of that workbook or a corresponding paired
Parquet table. All 179 groups with at least 30 measured candidates are included
(8,286 candidates). A spacer-target group can include different intended edits.
`--n-loci` limits the number of groups for a smoke run; its default 0 uses all.

The default matrix is three seeds (42/123/456), five strategies, and five rounds
of four measurements, including a common initial batch selected by the measured
HEK293T ranking. Strategies are cheap ranking, random, source-conditioned TabPFN
UCB, source-conditioned TabPFN with diversity/conflict acquisition, and target-only
TabPFN UCB. The uncertainty term is the central 80% predictive interval half-width.
TabPFN uses eight ensemble members, float32 and the same GPU-resident backend as
the Unify TFM benchmark. GPUs receive independent locus shards.

The policy receives known HEK293T values and only already revealed HeLa values.
Unobserved HeLa outcomes enter the simulator only after a batch is selected.
The optimum, success threshold and escape metric are evaluation-only. No simulated
repair parameters or true trap flag enter decisions. For the `uni_pe_mechanism`
strategy, the conflict weight is a heuristic based on the observed source/target
rank correlation; it is not a calibrated trap probability. RIC and calibrated PCS
require additional mechanistic measurements and are not claimed by this replay.

Artifacts go to `results/uni_pe/`: per-replay atomic checkpoints include complete
selected IDs, previously observed values, predictions and revealed measurements.
Summary tables and `uni_pe_trajectories.parquet` are assembled on completion.
`manifest.json` records input, code and weights fingerprints. Identical commands
resume matching runs. `progress_gpu*.json` reports progress and estimated remaining
seconds; `complete.json` confirms final artifact assembly. This historical replay
does not emit a fabricated wet-lab order sheet.

Uni PE bridges foundation model representations (`unify_tfm`) with rigorous molecular biophysics and mismatch repair (MMR) kinetics, escaping the cross-cell "Cheap Prior Trap" and delivering an end-to-end toolkit for experimental biologists.

## Key Modules

- `biophysics`:
  - **Rank Inversion Condition (RIC)**: Closed-form analytical discriminator $\lambda_i - \lambda_j > \frac{1}{r_j} - \frac{1}{r_i}$ governing when high-yield RT designs in HEK293T collapse under MMR-proficient cells (HeLa, 16HBE).
  - **Prior Conflict Score (PCS) & $P(\text{Trap})$**: Calibrated logistic predictor diagnosing misleading cheap priors prior to wet-lab execution.
- `active_bo`:
  - **Mechanism-Conditioned Acquisition**: Dynamic acquisition balancing uncertainty, diversity, and trap-evasion penalties to break out of misleading local optima in $\le 4$ rounds.
  - **Surrogates & Replay**: High-throughput in-silico BO replay engine with strict leakage guards.
- `toolkit`:
  - **Model-Free Candidate Generator**: Enumerates valid pegRNA designs (PBS/RTT window tiling, nicking guide pairing).
  - **Plate Exporter**: Interactive 96 / 384 well plate layout designer exporting ready-to-use wet-lab execution sheets.
When every observed feature is identical and observed outcomes differ, TabPFN
cannot retain an input column. This explicitly recorded boundary case predicts
the observed outcome mean and uses the observed 10th--90th percentile half-width.
The round is labeled `constant_features_observed_empirical`; no unobserved outcome
is used and the result is not labeled as a TabPFN forward.
