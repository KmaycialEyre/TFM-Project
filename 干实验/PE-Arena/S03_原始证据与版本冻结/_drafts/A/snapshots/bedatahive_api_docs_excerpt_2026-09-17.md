# BE-dataHIVE API excerpt (2026-09-17)

Source: https://be-datahive.com/documentation.html
License on API docs page: Apache 2.0
Object: adjacent base-editing infrastructure, NOT PE truth.

Endpoints documented:
- GET /studies — study id, year, base-editor, original study metadata
- GET /efficiency — paging via limit/offset; fields include original_id, study_id, reported vs calculated efficiency and counts (total_count_reported_efficiency / edited_count_reported_efficiency vs total_count / edited_count; efficiency_full_grna_reported vs efficiency_full_grna_calculated)
- GET /bystander — per-position bystander proportions; paging required

Hard limits:
- Experimental object is BE (ABE/CBE), no PBS/RTT/target-product PE contract.
- Per-position bystander fractions cannot reconstruct full co-occurring allele distributions.
- Pagination must be checked for duplicates/omissions; no consistent snapshot obtained this step.
- Cache/API JSON not downloaded into S03.
