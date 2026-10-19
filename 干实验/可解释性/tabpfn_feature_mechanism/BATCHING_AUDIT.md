# TabPFN independent-context batching audit

## Why this audit exists

The feature-mechanism experiment needs one frozen PolicyContext context per
query and 64 original or perturbed query rows per context.  TabPFN exposes a
single-context estimator, so the local wrapper batches statistically independent
datasets through the GPU preprocessor and transformer while retaining a separate
context for every query.

During the first full run, comparisons with older prediction artifacts exposed
two distinct numerical issues.  The run was stopped, the affected chunks were
invalidated by an algorithm-version change, and all four cells were recomputed.

## Defect fixed: fitted CPU preprocessing was shared between contexts

The old shortcut fitted TabPFN's CPU preprocessing on the first context in a
batch and reused it for other contexts that appeared shape-compatible.  Only
the first and last contexts were used as sentinels.  Intermediate predictions
could therefore depend on which unrelated contexts happened to share their
task batch.

Observed examples included:

- K562 query
  `observation_890ff368b804e1fd47ea2d0d5c100035d0214739108dc71a0b4dabad3e7ed22f`:
  corrected batch prediction `0.491291`, older stored reference `0.456450`,
  and official scalar prediction `0.491053`.
- Mouse-hepatocyte query
  `observation_58fa374949983fc6b27e8aa6e6476380a0f47573bedd34e143dce070b78fe0e3`:
  corrected batch prediction `0.188969`, older stored reference `0.162542`,
  and official scalar prediction `0.188995`.

The wrapper now initializes the dataset schema, target transform, feature
subsampling, and fitted CPU preprocessing independently for every context.  It
only fuses GPU preprocessing operations that preserve the dataset batch axis,
then performs the transformer forward jointly.

## Additional parity fix: descending transformed borders

TabPFN can return descending bin borders for some target transforms.  The
official regressor reverses those borders before translating probabilities.
The local direct-forward implementation now follows the same branch and has a
focused unit test for it.

## Cache approximation is kept separate from correctness

The ordinary `fit_with_cache` estimator compresses cached context states.  On a
rare HeLa sentinel, its prediction was `0.201432`, while both the official
no-cache path and the local direct-forward path returned `0.191338`.  This is a
cache-precision approximation, not cross-context leakage.  Correctness audits
therefore use TabPFN's public one-context `fit_preprocessors` path with the same
peak-memory mode as the batch implementation.

For each cell, the audit selects eight positions spanning query order plus the
four largest disagreements with the historical artifacts.  The final maximum
absolute batch-versus-scalar drift was `0.002354`, below the configured `0.005`
limit.  Historical predictions remain in result tables only as audit evidence;
they are not treated as a correctness oracle.

## Final implementation and throughput

- Pair-batch algorithm: `tabpfn3_independent_pair_batch_v6`.
- Context/query-set algorithm: `tabpfn3_independent_context_query_set_batch_v5`.
- Contexts per physical forward: up to 16.
- Query variants per context: 64.
- Logical states: 98,304 across four cells.
- Physical transformer forwards: 96 across four cells.
- Hardware scope: physical GPUs 4 and 5 only.

Raw chunks and scalar audits live under the ignored `runs/` tree.  The compact
tables and interpretation are versioned under `reports/exploration_v1/`.
