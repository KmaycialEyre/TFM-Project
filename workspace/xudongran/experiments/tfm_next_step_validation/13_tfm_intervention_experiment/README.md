# 13 — TFM intervention experiment

This experiment actively changes candidate mechanism variables while keeping the
frozen 1,000-row TFM context fixed. It separates three intervention levels:

1. **Single-feature dose:** add ±0.5 or ±1 source standard deviation to one
   feature. This is the cleanest model `do(feature)` test but can leave the
   sequence manifold.
2. **Matched module donor:** replace a coherent feature module with values from
   a real same-cell donor matched on all other encoded features. Values remain
   realistic, although the hybrid row may not correspond to one literal sequence.
3. **Same-locus real design swap:** replace the entire query with another
   observed design from the same locus, condition, dataset, and edit type. This
   is sequence-realizable but changes more than one variable.

The real-design donors are restricted to exact-context pairs that already have
OptiPrime intermediate signals. Up to 128 queries are sampled one per eligible locus;
when a cell has fewer eligible loci, every eligible locus is retained rather
than relaxing the matching criteria. Within each locus the pair with the largest
candidate-driver contrast is chosen
without consulting measured editing efficiency. The causal chain is supported only when
direction agrees across all three intervention levels and the real-design swap
changes the proposed OptiPrime mediator, TFM prediction, and measured outcome
in the expected order.

## Run

```bash
python run.py test
python run.py run
python run.py audit
python run.py correct
python run.py true-audit
python run.py true-correct
```

The main run uses only physical GPUs 4 and 5 and reuses the audited frozen
per-query contexts from the cross-cell TFM experiment. `run` creates the fast
query-set screen; `audit` detects query-set preprocessing drift; `correct`
recomputes every effective intervention as an independent context/query pair;
`true-audit` checks literal one-context/one-query calls; and `true-correct`
overrides every context whose independent-pair baseline drift exceeds 0.001.
