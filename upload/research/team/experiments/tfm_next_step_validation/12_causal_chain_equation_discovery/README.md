# 12 — Candidate causal-chain equation discovery

This experiment distils TFM into a small, antisymmetric equation over mechanistic
nodes. It produces a falsifiable causal hypothesis; observational fitting alone
does not establish causality.

## Chain

```text
PBS thermal axis (A) ──> entry/PBS-binding node (E) ─┐
RTT structure (B) ─────> reverse-transcription node (S) ─┤
extension structure (C) ────────────────────────────────┼─> TFM editing potential (Q) ─> measured edit difference
edit geometry (D) ─────> repair/MMR node (R) ───────────┘
```

All variables are signed differences between two designs at the same cell,
target locus, condition, source dataset, and edit type. Reversing a pair must
reverse the prediction, so the frozen equation family has no intercept and no
even-order interactions.

TFM is used as a denoised teacher for the intermediate editing potential `Q`.
The terminal link from `Q` to measured efficiency is fitted separately. A path
is considered causal only after a future intervention changes its upstream node
while holding the competing nodes fixed.

## Run

```bash
python run.py --config configs/equation.yaml
```

Outputs include the fitted equation, locus-bootstrap coefficient intervals,
validation metrics, cell heterogeneity, a candidate directed graph, and explicit
wet-lab falsification tests.

