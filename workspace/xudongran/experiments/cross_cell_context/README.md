# Cross-cell context retrieval

This experiment reproduces Wangheyi's HEK293T+A549 to HeLa split with the same
24 numeric features. HeLa target loci are split into a labeled 20% calibration
partition and a held-out 80% query partition. The experiment compares three
TabPFN v3 routes under an identical maximum 8,023-row context budget:

1. a calibrated context containing every HeLa calibration row plus a fixed
   stratified sample of the unified candidate pool;
2. a regression adaptation of PolicyContext's formal `Ours no LS` selector;
3. full TL-ANDI, including source distillation, query-aware anchors, a HeLa
   residual model, and the paper's target-only safety candidate.

Every comparison method that uses source data draws from the same balanced
20,000-row candidate pool. The pool combines the two original PE2max sheets and
11 additional small DeepPrime sheets before applying its cap. PolicyContext and
the stratified baseline fill the remaining budget after including calibration
rows. TL-ANDI counts useful source anchors plus HeLa residual-calibration rows
against the 8,023-row maximum and stops when the anchor objective has no
positive gain. The original 8,023-row HEK293T+A549 route is retained only as a
historical reproduction reference outside the unified-pool comparison.

The PolicyContext implementation is self-contained in
`modules/context_retrieval/balanced_floor_query_cover.py`. The original method
is classification-only because its floor is class-balanced and its top version
corrects class probabilities. Here, training outcomes are quantile-binned only
for the balanced floor; TabPFN v3 always receives the original continuous
outcomes. The probability correction is omitted. Query labels are never used
to build a context.

The unified source pool excludes HeLa, sealed DLD1, ClinVar-scale tables, and
off-target libraries. It is capped evenly across the 13 allowed source sheets
so that all source-using methods have the same larger search range without
letting one sheet dominate.

The calibration partition is split 50:50 again by `target_locus_id` for
parameter selection. The main configuration uses the paper's MSE selection
rule. `config_spearman.json` keeps the model as a regression model but ranks
hyperparameters by validation Spearman, using MSE only to break ties. TL-ANDI
always builds anchors for the actual held-out query features. Held-out query
outcomes are read only to report final metrics. A separate experiment-level
guard also considers the
unified-pool stratified baseline; it is stored distinctly and cannot replace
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

# Spearman-tuned variant (prepare once in its isolated artifact directory)
python -m experiments.cross_cell_context.run prepare --config experiments/cross_cell_context/config_spearman.json
python -m experiments.cross_cell_context.run tl-andi --config experiments/cross_cell_context/config_spearman.json
```

The committed configuration restricts computation to `cuda:4` and `cuda:5`.
All server paths enter through `config.json` and the shared backend config; no
Python module contains an absolute server path.
