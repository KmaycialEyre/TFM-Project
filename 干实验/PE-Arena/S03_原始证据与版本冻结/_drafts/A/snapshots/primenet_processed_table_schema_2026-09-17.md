# PrimeNet processed tables (2026-09-17)

Repo HEAD: bm2-lab/PrimeNet 820e0db8
data_Introduction.txt: dataset.csv is complete set; remaining files are 8:1:1 train/val/test splits of that table.
Column descriptions (author): Validly_Edited, Unedited, Erroneously_Edited, wide_initial_target, wide_mutated_target, uniqueindex, initial_dnase, initial_methylation, mutated_dnase, mutated_methylation, protospacerlocation_only_initial, PBSlocation, RT_initial_location, RT_mutated_location.
Binary epigenetic states are Y/N; cannot be replaced by arbitrary continuous tracks.
Retrain directories present: DeepPE/, PRIDICT/, deepprime/ — copies, not original experiments, not original model releases.
Weights filenames visible: PrimeNet.pth, PrimeNet_noEpigenetics.pth — not loaded, hashes not taken (weights are not data-side completion).
Processed tables NOT copied into S03.
