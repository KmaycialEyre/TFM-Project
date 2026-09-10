# Sousa CFTR F508del historical selection replay

This experiment uses the published HEK293T measurements as initial context for selecting three of the 16 editing conditions measured in 16HBEge-F508del in Figure 3d of Sousa et al., DOI [10.1038/s41551-024-01233-3](https://www.nature.com/articles/s41551-024-01233-3). Each round selects one condition and reveals its published mean correction rate. The four binary condition factors are epegRNA, SE2 silent edits, PE6c, and the −40 dsgRNA. This is a computational replay of published measurements.

## Data and provenance

Download the official Supplementary Tables (`41551_2024_1233_MOESM3_ESM.xlsx`) and Source Data (`41551_2024_1233_MOESM4_ESM.xlsx`). `prepare.py` joins named conditions to sequences and stores spreadsheet row locations, replicate values, input hashes, and the feature schema.

Source data contain 216 measurements across Figure 1b, Extended Data Figure 3e, Figure 2d, Figure 2e, and Extended Data Figure 7a. The repeated PEmax/SE2 condition is aggregated across all six replicates, yielding 215 unique source conditions. Target data contain 16 conditions with three biological replicates each. Percentages are converted to fractions. Figure 2d's SE3 and SE4 rows are joined by name. The transposed PBS/RTT headings in Extended Data sheets are resolved using Supplementary Table 2's named conditions; all extracted sequence lengths are checked exactly.

Sequences are normalized from RNA to DNA alphabet; an author-marked lowercase promoter `g` prefix is removed. Features include positional sequence indicators, explicit editor and silent-edit categories, auxiliary RNA conditions, cell type, delivery method, and sequence lengths. Invariant columns are removed using source and unlabeled target features. The 16 target feature rows are checked for uniqueness. Target efficiencies do not enter feature construction.

## Selection protocol

The existing independent-context TabPFN batch implementation is used with one estimator, float32 inference, and central 80% predictive interval half-width as the uncertainty measure. Each prediction uses all 215 source conditions and any target conditions previously selected by the iterative strategy. Predictions for the remaining candidates share the same context. The existing acquisition rule combines standardized predicted mean, uncertainty, and feature diversity using the repository's protocol parameters.

- `bo`: update the prediction context after each selected target measurement.
- `oneshot`: select a fixed three-condition batch from the initial source-only predictions.
- `random`: sample three conditions without replacement.
- `rule`: select three conditions nearest the target feature centre, using the same label-free heuristic as the A549 replay.

Five selection seeds (42–46) are run. The model seed is fixed at 42. Nonrandom strategies can produce identical trajectories across seeds. These repetitions concern one repair task and do not represent independent loci or biological experiments. The target 75th percentile defines a hit and is computed only after selection for evaluation. Regret is the difference between the best available target mean and the best selected mean. Correction rate is the selection objective; measured indel rates remain available in the data tables.

The source context includes the paper's later HEK293T rescreen with the fully enhanced system (Extended Data Figure 7a). This retrospective transfer experiment does not reproduce the historical order of the paper's discoveries. Cell type and delivery method change together between the two domains. Primary patient airway data have one treated repair condition and are recorded as external descriptive observations.

## Execution

```sh
python prepare.py --raw RAW_DIRECTORY --output OUTPUT_DIRECTORY
python run.py seal --output OUTPUT_DIRECTORY
python run.py pilot --output OUTPUT_DIRECTORY --device cuda:0
python run.py run --output OUTPUT_DIRECTORY --device cuda:0 --shard 0
python run.py run --output OUTPUT_DIRECTORY --device cuda:1 --shard 1
python run.py collect --output OUTPUT_DIRECTORY
```

`launch.py` runs the two shards concurrently, collects outputs, records the exit code, and optionally sends completion/failure notifications via `BARK_ENDPOINT`. The pilot verifies batched versus single-query predictions and uncertainty, query-order invariance, and exclusion of unrevealed target labels. Code and prepared data hashes are checked at worker startup. Output trajectories are saved atomically; collection verifies unique selections, revealed labels, context histories, and regret.
