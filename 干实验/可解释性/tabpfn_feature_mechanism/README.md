# TabPFN feature-mechanism exploration

This experiment asks which biological information channels TabPFN v3 uses for
cross-cell prime-editing predictions and which channel pairs have non-additive
effects.  It is isolated from the main benchmark and writes resumable artifacts
under `runs/`, which is ignored by Git.

The first experiment deliberately freezes the already-computed per-query
PolicyContext contexts.  Perturbing query features therefore measures the
predictor path only; it does not mix retrieval changes into feature importance.

## Method

1. Draw one query per target locus from each configured cell.
2. Divide the frozen F1 contract into six non-overlapping biological information
   channels.
3. For each channel, find three label-free donor rows from the same cell that
   are close on all other channels and come from different target loci.
4. Predict the original query, every single-channel replacement, and every
   pairwise replacement in the same context-aware model call.
5. Rank channels by prediction change and performance loss. Rank interactions
   by the non-additive finite difference
   `f(x) - f(x_-A) - f(x_-B) + f(x_-A,-B)`.

This is an exploratory predictive-mechanism study.  The replacements operate on
derived feature channels, so a positive result is a hypothesis for later
sequence-consistent perturbation and external biological validation.

## Commands

From this directory:

```bash
../../../../.venv/bin/python run.py test
../../../../.venv/bin/python run.py smoke --cell HeLa --device cuda:4
BARK_URL=... ../../../../.venv/bin/python run.py run
../../../../.venv/bin/python run.py analyze
```

The main run uses only physical GPUs 4 and 5.  It can be interrupted and
restarted; completed cell chunks are validated and reused.

## First completed run

`exploration_v1` completed 1,536 queries and 98,304 logical prediction states.
The compact result and robustness controls are in
`reports/exploration_v1/RESULTS.md`.  The main candidate is the
`design_geometry` channel, followed by `spacer_and_local_sequence` and
`extension_composition`; the strongest candidate interactions join design
geometry with one of those two sequence channels.

The batch implementation was corrected and audited during this run.  See
`BATCHING_AUDIT.md` before comparing these results with older per-query
prediction artifacts.
