# Cross-cell context retrieval

This experiment reproduces Wangheyi's HEK293T+A549 to HeLa split with the same
24 numeric features. HeLa target loci are split into a labeled 20% calibration
partition and a held-out 80% query partition. The experiment compares three
TabPFN v3 routes under an identical maximum 8,023-row context budget:

1. a calibrated context containing every HeLa calibration row plus a fixed
   sample of the original HEK293T+A549 rows;
2. a regression adaptation of PolicyContext's formal `Ours no LS` selector;
3. full TL-ANDI, including source distillation, query-aware anchors, a HeLa
   residual model, and the paper's target-only safety candidate.

Both query-aware methods search the same larger 20,000-row pool spanning 11
additional small DeepPrime datasets. PolicyContext fills the remaining budget
after including calibration rows. TL-ANDI counts useful source anchors plus
HeLa residual-calibration rows against the 8,023-row maximum and stops when the
anchor objective has no positive gain. The original 8,023-row HEK293T+A549
route is retained as a zero-shot reference.

The PolicyContext implementation is self-contained in
`modules/context_retrieval/balanced_floor_query_cover.py`. The original method
is classification-only because its floor is class-balanced and its top version
corrects class probabilities. Here, training outcomes are quantile-binned only
for the balanced floor; TabPFN v3 always receives the original continuous
outcomes. The probability correction is omitted. Query labels are never used
to build a context.

The TL-ANDI source pool excludes the original HEK293T/A549 sheets, HeLa, sealed
DLD1, ClinVar-scale tables, and off-target libraries. It is capped evenly across
the 11 allowed source sheets so that the pool is larger and broader than the
8,023-row base table without letting one sheet dominate.

The calibration partition is split again by `target_locus_id` for parameter
selection. TL-ANDI uses the paper's MSE selection rule and always builds anchors
for the actual held-out query features. Held-out query outcomes are read only
to report final metrics. A separate experiment-level guard also considers the
calibrated mixed-context baseline; it is stored distinctly and cannot replace
the reported TL-ANDI result. DLD1 is never read. Generated tables, predictions,
and search details are written under `workspace/xudongran/logs/` and remain
ignored by Git. The small final summary is written under
`workspace/xudongran/reports/`.

Run from `workspace/xudongran`:

```bash
python -m experiments.cross_cell_context.run prepare
python -m experiments.cross_cell_context.run direct
python -m experiments.cross_cell_context.run policy
python -m experiments.cross_cell_context.run tl-andi
python -m experiments.cross_cell_context.run summarize
```

The committed configuration restricts computation to `cuda:4` and `cuda:5`.
All server paths enter through `config.json` and the shared backend config; no
Python module contains an absolute server path.
