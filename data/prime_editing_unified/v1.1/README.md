# Prime editing unified data package v1.1

This directory is generated from the verified DeepPrime Table S2 and PRIDICT2
supplementary workbook. The source workbooks are immutable and are not copied
into this package.

- `raw_mirror/`: source values by workbook and sheet; values are represented as
  strings while canonical task tables retain typed numerical columns.
- `tables/`: canonical designs and source lineage.
- `tasks/`: semantically separate on-target, mismatch/off-target, chromatin, and
  supporting-metadata views.
- `features/`: F0 core, sequence-only F1, and context-enriched F1.
- `quarantine/`: row-level failures retained with stable source identifiers.
- `reports/`: raw, normalization, feature, and overlap audits.
- `data_contract_v1.yaml`, `data_dictionary_v1.yaml`, and
  `feature_registry_v1.yaml`: frozen schemas, field meanings, feature lists,
  algorithms, parameters, and exclusions.

Source identifiers, labels, upstream folds/models, and prediction scores are
lineage-only and are never registered as trainable features.

Use `tasks/pegRNA_on_target_training.parquet` as the default clean on-target
training view. It materializes the mandatory filter
`normalization_status == 'ok'`, non-null `editing_efficiency_fraction`,
non-null `design_id`, and non-null `target_locus_id`; the complete source-
preserving task remains in `tasks/pegRNA_on_target.parquet`.

DeepPrime mismatch sheets contain no sequence fields. Consequently,
`design_id` and `target_locus_id` are explicitly null in
`tasks/mismatch_off_target.parquet`; they are not guessed. Use the deterministic
`source_target_group_id` only for leakage grouping within that task. It is not a
canonical sequence identifier and cannot join F0/F1.

Patch releases may use exact redundant source fields to recover missing target
windows. Every such recovery is recorded in
`reports/deterministic_recoveries.parquet`. Approximate target matches are
report-only Hamming-distance-1 candidates and are never merged automatically.
Immutable source anomalies are count-locked in the contract and verified in
`reports/source_anomalies.json`; original workbooks and raw rows are never
silently repaired or deduplicated.

The package is verified with:

```text
python -m tfm_pe.data.unified verify --package data/prime_editing_unified/v1.1
```
