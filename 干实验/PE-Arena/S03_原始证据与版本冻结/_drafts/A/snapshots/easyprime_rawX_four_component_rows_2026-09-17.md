# Easy-Prime output granularity (2026-09-17)

Source: https://raw.githubusercontent.com/YichaoOU/easy_prime/e9b9c33779913f03a668c74f490cb52f71f9b8db/README.md
Commit: e9b9c33 (HEAD 2026-09-17)
Software license (S02): MIT. Data/redistribution of designs still unknown_redistribution.

Output folder contains:
- topX_pegRNAs.csv
- rawX_pegRNAs.csv.gz
- X_p_pegRNAs.csv.gz
- summary.csv

rawX format (author README, source_explicit):
- First 5 columns from input VCF: sample_ID, chr, pos, ref, alt; sample_ID ends with `_candidate_xxx`.
- Next 6: type, seq, chr, start, end, strand where type is sgRNA, PBS, RTT, or ngRNA.
- One unique sample_ID has **4 rows** specifying the four components. Four rows are NOT four candidates.
- Optional 12th column: predicted efficiency (Y); move to computed results, not wet-lab truth.
- topX is already selected. X / X_p are numeric featurizations.

Files themselves are NOT in the feasibility audit cache. GSM split of GSE175955 new measure vs Anzalone reanalysis is still missing.
