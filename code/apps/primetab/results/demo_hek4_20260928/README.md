# HEK4 G>T demonstration

The default example uses the archived HEK4 G>T task, with 200 bases on each side of the edit (401 reference bases), PBS lengths 7-15 and RTT overhang lengths 3-19. It generates 1,377 candidates across nine spacer sequences. All candidates were scored using the existing HeLa PRISM policy on 2026-09-28.

Maximum prediction: 40.461692%; median: 5.387646%; minimum: 0.126885%. Scores are raw model outputs and were not rescaled or clipped. This example illustrates one design task; it is not a held-out benchmark.

`input.csv` stores the original generation input. `candidates.csv` contains all sequence and feature records. `results.csv` adds unmodified model predictions and ranks. `manifest.json` records inference settings and per-query reference selection. `summary.json` provides derived statistics and file hashes.

On 2026-10-02, competition fields `candidate_id`, `track`, `run_version`, and `notes` were added to `results.csv`. Every original column, prediction, rank and row order was preserved. The run date remains 2026-09-28; inference was not rerun. `summary.json` preserves the original CSV hash and records the new file hash.
