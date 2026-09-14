# Uni PE: Biophysics-Grounded Active Optimization and Biologist Toolkit for Prime Editing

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
