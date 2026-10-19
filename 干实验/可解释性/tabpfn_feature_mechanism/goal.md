# Goal: exploratory TabPFN feature mechanisms

## Question

Under a frozen per-query PolicyContext and fixed TabPFN v3 checkpoint, which
prime-editing feature channels most change predictions, and which pairs act
non-additively across cell types?

## Scope of the first run

- Split seed: 42.
- Cells: A549, HeLa, K562, and mouse hepatocyte in vivo.
- Queries: 384 locus-balanced test rows per cell.
- Context: the existing 1,000-row per-query PolicyContext, including adaptation
  shots, reused without retrieval.
- Perturbations: six groups, all 15 pairs, three matched-donor repeats.
- Model: the local TabPFN v3 regressor checkpoint, one estimator, model seed 42.
- Hardware: GPUs 4 and 5 only.

## Evidence levels

1. Group sensitivity: change in prediction, Spearman correlation, and MAE.
2. Pair interaction: non-additive prediction change with bootstrap intervals.
3. Stability: agreement across four biologically different target cells.
4. Follow-up candidates: only stable, sizable effects proceed to internal
   activation intervention and sequence-consistent perturbation.

## Guardrails

- Test labels are never used to select donors, contexts, or perturbations.
- Donors come from a different target locus and are matched using the complement
  of the perturbed channel.
- All feature columns are covered exactly once by the group contract.
- Context IDs are frozen and audited against the completed upstream experiment.
- Intermediate chunks and donor plans are persisted for recovery.
- The compact report distinguishes model evidence from biological causality.

## Completion status

The first run completed on 2026-08-12.  All four cells produced 384 unique-locus
queries, every query produced 64 original/single/pair states, and all cell
artifacts passed scalar sentinel checks.  The report includes additional
same-edit-type donor controls because edit type is part of the design-geometry
channel.  Follow-up work should now split that channel into finer interventions
and recompute features from valid edited sequences.
