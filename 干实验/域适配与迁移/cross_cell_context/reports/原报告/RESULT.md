# Cross-cell context retrieval result

HeLa is split by target locus into a labeled 20% calibration partition and a held-out 80% query partition. Every method predicts the same held-out query with an 8,023-row maximum context budget. Every comparison method that uses source data draws only from the same balanced 20,000-row pool, which includes the original PE2max sheets and eleven additional allowed sheets. TL-ANDI counts source anchors plus HeLa residual-calibration rows against the budget. Held-out query labels are used only for final metrics. DLD1 was not opened.

| Scope | Method | Effective context | Spearman | Δ vs unified | MAE | MSE |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| unified pool | TabPFN3 + unified-pool stratified context | 8,023 | 0.711261 | +0.000000 | 2.726428 | 31.023071 |
| unified pool | TabPFN3 + PolicyContext regression adaptation | 8,023 | 0.726495 | +0.015234 | 3.824323 | 50.946848 |
| unified pool | TabPFN3 + full TL-ANDI (tl_andi) | 2,463 | 0.485289 | -0.225971 | 2.025944 | 12.012225 |
| target only | TabPFN3 + HeLa labeled data only | 812 | 0.520600 | -0.190660 | 1.892933 | 11.552848 |
| unified pool | ElasticNet + unified-pool stratified context | 8,023 | 0.387794 | -0.323467 | 5.139618 | 39.846145 |
| unified pool | RandomForest + unified-pool stratified context | 8,023 | 0.607736 | -0.103525 | 3.873579 | 57.735423 |
| unified pool | XGBoost + unified-pool stratified context | 8,023 | 0.583792 | -0.127468 | 3.856267 | 50.246941 |
| unified pool | SmallMLP + unified-pool stratified context | 8,023 | 0.450633 | -0.260628 | 4.636986 | 51.064516 |
| historical reference | TabPFN3 + original 8,023-row context | 8,023 | 0.734036 | +0.022776 | 1.999862 | 12.865974 |

The PolicyContext row is the regression adaptation of `Ours no LS`: the balanced floor uses quantile bins of training outcomes, while TabPFN3 keeps the original continuous outcomes. Classification-only probability correction is intentionally omitted.

Full TL-ANDI selects hyperparameters by calibration-validation MSE, uses anchors chosen for the actual held-out HeLa query features, stops when anchor gain reaches zero, and compares against the paper's target-only safety candidate. The separately recorded experiment-level guard also allows the unified-pool stratified baseline, but cannot replace the reported TL-ANDI result.

The experiment-level guard selected `tl_andi` and reached 0.485289 held-out Spearman. This is reported as a guard outcome rather than relabeled as TL-ANDI.

Spearman rank correlation is the primary metric inherited from the original experiment. MAE and MSE are retained to expose absolute-scale errors. The original 8,023-row HEK293T+A549 result is retained only as a historical reproduction reference outside the unified-pool ranking.
