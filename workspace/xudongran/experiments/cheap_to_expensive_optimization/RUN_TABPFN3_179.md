# Full 179-group OptiPrime replay with TabPFN3

Based on GitHub commit `3c1a0dc4a0f28ac28a9378c8a00076e440fef1a4`. The full run uses all 179 OptiPrime LibMMR groups with at least 30 paired HEK293T PE2 and HeLa PE2 measurements. A group is defined by the source table's `Name, spacer-target`; several intended edits can occur in a group.

The existing data features and five selection strategies are retained: in-context BO with the cheap prior, BO without the cheap prior, cheap-score ranking, the design heuristic, and random selection. Each group uses seeds 42, 123 and 456, with four rounds of four selections (16 target measurements). Success is reaching the target 90th percentile within a group. Target labels and the success threshold are masked in the view passed to selection strategies. Only measurements from completed batches enter subsequent rounds.

The dedicated backend loads the explicit TabPFN3 regression checkpoint, uses one estimator and float32 inference, and reuses the existing independent-context query-set implementation. Each group's remaining candidates share one prediction context. The uncertainty input to the original acquisition rule is the half-width of the central 80% predictive interval in percentage points. The mean coefficient, uncertainty coefficient (1.5), and diversity penalty (0.3) follow the benchmark. Backend errors stop the run. One initialized model is reused per GPU; model preprocessing seeds follow the three benchmark seeds.

Run only physical GPUs 0–3. Pool indices are deterministically distributed modulo four (45/45/45/44 groups), and each trajectory is atomically checkpointed. The manifest records source data hashes, code hashes, all features, pool eligibility, GPU allocation and model settings. Collection requires all 179 × 3 × 5 = 2,685 trajectories and 42,960 selections, verifies measurements and observation histories, and saves individual selections alongside summaries.

The first-hit mean among successful trajectories and the mean with failures assigned 17 trials are both reported. These avoid treating a method's unsuccessful runs as successful short searches. Inference uses the benchmark's 13 numerical/design-category features plus a cell indicator; some designs have identical feature vectors. Their counts are recorded per group.

## Commands on aietheia

Python: `/home/z/Projects/TFM-Project/.venv/bin/python`.

```sh
python run_tabpfn3_full.py prepare --raw RAW_XLSX --output results/tabpfn3_full179_20260910
python run_tabpfn3_full.py pilot --device cuda:0 --output results/tabpfn3_full179_20260910
python launch_tabpfn3_full.py
```

`launch_tabpfn3_full.py` runs four workers, collects final results and sends completion/failure notifications if `BARK_ENDPOINT` is configured. `results/tabpfn3_full179_20260910/` contains the authoritative run artifacts. The original ExtraTrees results are retained in their original directory.
