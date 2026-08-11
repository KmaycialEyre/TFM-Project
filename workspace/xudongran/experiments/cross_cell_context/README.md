# Cross-cell context retrieval

This experiment reproduces Wangheyi's HEK293T+A549 to HeLa split with the same
24 numeric features, then compares three TabPFN v3 routes using an identical
8,023-row context budget and the complete 4,050-row HeLa query:

1. the original 8,023-row HEK293T+A549 context;
2. a regression adaptation of PolicyContext's formal `Ours no LS` selector;
3. TL-ANDI retrieval from a 20,000-row pool spanning 11 additional small
   DeepPrime datasets.

Both query-aware methods retrieve exactly 8,023 rows from the same larger
20,000-row candidate pool. The direct route uses all 8,023 original training
rows and therefore reproduces Wangheyi's data route at the same budget.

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

Parameters for both retrieval routes are selected on one fixed internal split
grouped by `target_locus_id`. HeLa outcomes are read only to report final
metrics. DLD1 is never read. Generated tables, predictions, and search details
are written under `workspace/xudongran/logs/` and remain ignored by Git. The
small final summary is written under `workspace/xudongran/reports/`.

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
