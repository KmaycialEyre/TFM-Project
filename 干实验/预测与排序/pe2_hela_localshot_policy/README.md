# HeLa local-shot PolicyContext baseline

This experiment ranks PE2 candidates for HeLa wet-lab validation with an
independent TabPFN3 context for every candidate.

## Retrieval definition

For one query, the method first removes every historical row with the same
`target_locus_id` from both domains. It then selects `k` nearest labeled HeLa
rows in the source-standardized F1 feature space. These are the HeLa shots.

The remaining rows in the fixed 1,000-row context come from labeled HEK293T
data and are split into three disjoint quotas:

1. a deterministic label-quantile-balanced floor;
2. feature-space nearest neighbours of the current query;
3. joint feature+label neighbours of the selected HeLa shots.

The third quota is filled depthwise across the `k` shots. At each neighbour
depth, every shot receives an opportunity before the next depth is visited.
Previously selected and same-locus HEK293T rows are skipped, so this is a
roughly balanced labeled retrieval allocation with exact duplicate removal.

For the default policy, the quota arithmetic is:

| HeLa shots (`k`) | HEK floor | HEK query neighbours | HEK shot feature+label | Total |
|---:|---:|---:|---:|---:|
| 4 | 249 | 560 | 187 | 1,000 |
| 8 | 248 | 558 | 186 | 1,000 |
| 16 | 246 | 554 | 184 | 1,000 |
| 32 | 242 | 544 | 182 | 1,000 |
| 64 | 234 | 526 | 176 | 1,000 |

The query outcome is absent from retrieval and model input. Shot outcomes are
used only for the labeled HeLa rows and their joint feature+label retrieval.

## Choosing `k`

`k` is selected with leave-one-target-locus-out validation over all 4,050 HeLa
rows (3,503 loci). For every validation query, all HeLa and HEK293T rows at its
locus are masked. Row-level Spearman correlation is the primary metric;
locus-mean Spearman, lower MAE, and smaller `k` are deterministic tie-breakers.

## Throughput

The reusable exact-neighbour cache and validation shards run concurrently on
GPUs 0–3. TabPFN3 uses the audited independent-context dataset batch axis with
a requested batch size of 56. OOM backoff halves only the failed batch and is
recorded in every run manifest.

## Entry points

- `prepare_assets.py`: align source labels, metadata, HeLa features, and the
  label-balanced HEK order.
- `build_neighbor_cache.py`: compute one GPU cache shard.
- `consolidate_neighbor_cache.py`: validate and combine cache shards.
- `run_validation_shard.py`: score one HeLa query shard for all candidate `k`.
- `summarize_validation.py`: enforce leakage invariants and select `k`.
- `prepare_generation_tasks.py`: validate and split an arbitrary task CSV.
- `launch_generation.sh`: generate up to four RNA task tables concurrently.
- `score_task.py`: score one generated RNA candidate table.
- `launch_scoring.sh`: score task directories in four-GPU batches.
- `consolidate_tasks.py`: combine an arbitrary contiguous task set and run final QC.
- `verify_run.py`: recheck input round-trip, rank completeness, retrieval quotas,
  target exclusion, batch use, and primer/generator status.

Every material output includes a JSON manifest or QC report. Candidate-level
retrieval audits include the selected HeLa observation IDs, quota counts,
maximum neighbour depth, exclusion counts, and a hash of the HEK293T source
selection.

## Formal result (2026-08-21)

Leave-one-locus-out validation covered all 4,050 HeLa rows and 3,503 target
loci. The complete retrieval audit found zero same-locus HeLa shots, zero
same-locus HEK293T context rows, and zero uses of a query outcome. The selected
level was `k=16` with row-level Spearman 0.668620, locus-mean Spearman 0.658480,
MAE 0.018649, and RMSE 0.047066. Its fixed context contains 16 HeLa shots, 246
HEK293T floor rows, 554 HEK293T query neighbours, and 184 HEK293T shot-joint
neighbours.

The four formal candidate sets contain 2,844 designs in total. The highest
scoring design for each task is:

| Task | Candidates | Predicted efficiency | Strand | Spacer | Design ID |
|---:|---:|---:|:---:|:---|:---|
| 1 | 612 | 0.710432 | Rv | `GGAATCCCTTCTGCAGCACC` | `design_753e394c4931faa7e7b346e432ee2994b45e6fee35599cd9093384a13cc66d26` |
| 2 | 459 | 0.570328 | Rv | `GCATTTTCAGGAGGAAGCGA` | `design_10799e1b49dbf8d2abb336a588a79fcc695bc70279bac6da00babb58b72e6609` |
| 3 | 918 | 0.703668 | Fw | `CAGTGCATGTTGGGGATTCC` | `design_1ea822b9683181d9e7c4a1db58b91c3e77e4c8ae314b6f31c3b4916dc2008df3` |
| 4 | 855 | 0.652629 | Rv | `CCCTCTGACAATGTGCCATC` | `design_8c0cef9925eafe8d332355f019d9ece8465a6421efc12aa8062d0eab6cec11ac` |

All 2,844 candidates received a distinct HEK293T source-context hash and
exactly 16 unique HeLa shots. TabPFN3 retained the requested pair batch size of
56 on GPUs 0–3; peak reserved memory was 30.27–30.37 GiB per GPU.

The committed `results/` directory contains the full ranked candidate table,
candidate retrieval audits, selected HeLa shots, validation predictions and
audits, shortlists, primers, and machine-readable QC. The workbook in
`reports/` provides Summary, Validation, Shortlist, Oligos, Top10, Primers,
RetrievalQC, and InputTasks sheets. Large reusable neighbour caches, source
feature matrices, model weights, and transient logs remain outside Git.

## Additional formal run (2026-08-22)

The validated HEK3, EMX1, and HEK4 replacement set is stored in
`runs/runx1_replacement_validated_v2/`. Its three tasks contain 2,907 designs
and reuse the unchanged formal `k=16` validation and neighbour cache. Complete
rankings, retrieval audits, selected HeLa shots, primers, QC, task manifests,
the original input workbook, and an eight-sheet report are included with the
run.
