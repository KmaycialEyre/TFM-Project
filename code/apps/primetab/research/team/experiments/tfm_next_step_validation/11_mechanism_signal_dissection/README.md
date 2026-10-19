# 11 — Mechanism signal dissection

This experiment asks which sequence changes map to distinct mechanistic stages of
prime editing. Predictive accuracy is not the selection objective.

## Scientific contract

1. Compare pegRNA designs only within the same cell, target locus, condition,
   source dataset, and edit type.
2. Split by target locus. The validation loci are not inspected until the
   hypotheses, nuisance variables, and decision rules in
   `configs/hypotheses.yaml` are frozen.
3. For each feature, retain the pair with the largest absolute feature change in
   each experimental unit. This prevents combinatorial pairs from inflating the
   effective sample size.
4. Distinguish three levels of evidence:
   - an OptiPrime-internal mapping from a design feature to a reaction-rate signal;
   - a process-specific mapping that remains after removing shared variation with
     the other rate signals;
   - a biological clue that also reproduces against measured editing efficiency.
5. Conditional residual analyses test whether a feature is more than a proxy for
   length or composition. They are association tests, not causal proof.
6. Confidence intervals resample whole target loci, not individual pairs.

## Frozen hypotheses

- **PBS hybridization:** PBS thermal stability maps to the `pe_on` transition
  from unedited DNA to the PBS-bound state. PBS length and GC fraction are the
  principal competing explanations.
- **RTT synthesis:** RTT folding/length/composition maps to the repeated `syn`
  transition that synthesizes the 3′ flap. RTT length and composition may explain
  an apparent folding signal.
- **Extension structure:** full-extension folding maps to the joint early pathway
  (`pe_on + syn`) rather than to downstream repair choice.
- **Edit geometry:** edit position maps to repair/MMR routing. This is explicitly
  treated as low-coverage unless enough same-locus contrasts exist.

The exact feature lists, expected directions, and pass/fail thresholds are stored
in `configs/hypotheses.yaml`.

## Run

```bash
python run.py --config configs/hypotheses.yaml
```

The run writes auditable contrast tables, marginal and conditional associations,
stage-specific residual signals, cell-level heterogeneity, a Chinese results
report, and figures under the configured run and report directories.

