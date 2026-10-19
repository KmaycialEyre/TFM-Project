# RUNX1 replacement validated v2 run

This run scores the three PE2 tasks in
`inputs/pe2_generator_tasks_runx1_replacement_validated_v2.xlsx`. The task
mapping from the workbook is:

| Source task row | Target | Edit |
|---:|:---|:---|
| 1 | HEK3 | +1 T>A |
| 2 | EMX1 | +5 G>T |
| 3 | HEK4 | +2 G>T |

## Method

Candidate generation and scoring were rerun for all three tasks on
2026-08-22. Scoring uses the formal HeLa local-shot TabPFN3 baseline selected
on 2026-08-21. The reusable neighbour cache and leave-one-target-locus-out
validation were reused without modification; their checksums are recorded in
the task manifests and copied validation files.

Every candidate receives an independent 1,000-row context with 16 labeled
HeLa shots, 246 label-balanced HEK293T floor rows, 554 query-feature HEK293T
neighbours, and 184 labeled-shot joint feature+label HEK293T neighbours. Rows
at any target locus represented by the current task are masked before
retrieval. The historical HeLa and HEK293T tables contained no exact target
locus match for these three tasks, so the applied mask excluded zero rows.

## Results

| Task | Candidates | Unique spacers | Top score | Top strand | Top spacer | PAM disrupted |
|---:|---:|---:|---:|:---:|:---|:---:|
| 1 (HEK3) | 765 | 5 | 0.475815 | Fw | `GGCCCAGACTGAGCACGTGA` | no |
| 2 (EMX1) | 765 | 5 | 0.744122 | Fw | `TGAGTCCGAGCAGAAGAAGA` | yes |
| 3 (HEK4) | 1,377 | 9 | 0.404576 | Fw | `CGCCCCGGTGGCACTGCGGC` | no |

The run contains 2,907 candidates and 2,907 candidate-level retrieval audit
rows. All candidates use exactly 16 unique HeLa shots, giving 46,512 selected
shot rows. No query label is used. Shot labels are used for the joint labeled
retrieval quota. All 2,907 HEK293T source-context hashes are distinct, and no
selected HeLa shot shares a masked target locus with its task.

Tasks 1–3 ran concurrently on GPUs 0–2. TabPFN3 kept the requested pair batch
size of 56 for every full batch, with no out-of-memory backoff. Peak reserved
memory was 30.30 GiB per active GPU.

## Files

- `results/ranked_candidates_all.csv` and `.parquet`: complete task-local
  rankings and construct sequences.
- `results/top10_candidates.csv`: the top 10 designs per task.
- `results/shortlist_top3_unique_spacers.csv`: three high-ranking distinct
  spacers per task.
- `results/candidate_retrieval_audit_all.parquet`: per-candidate quota and
  leakage audit.
- `results/selected_hela_shots_all.parquet`: all selected labeled HeLa shots.
- `results/requests.parquet`, `primers.parquet`, and `errors.csv`: generator
  request, primer, and error outputs.
- `results/final_qc.json` and `run_verification.json`: machine-readable checks.
- `reports/pe2_hela_localshot_runx1_replacement_validated_v2_results.xlsx`:
  Summary, Validation, Shortlist, Oligos, Top10, Primers, RetrievalQC, and
  InputTasks sheets.
