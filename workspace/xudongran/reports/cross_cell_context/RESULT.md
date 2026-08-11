# Cross-cell context retrieval result

HeLa is split by target locus into a labeled 20% calibration partition and a held-out 80% query partition. Every method predicts the same held-out query with an 8,023-row maximum context budget. PolicyContext and TL-ANDI search a larger 20,000-row source pool; TL-ANDI counts source anchors plus HeLa residual-calibration rows against the budget. Held-out query labels are used only for final metrics. DLD1 was not opened.

| Method | Effective context | Spearman | Δ vs calibrated | MAE | MSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| TabPFN3 + calibrated mixed context | 8,023 | 0.772211 | +0.000000 | 1.885134 | 11.881328 |
| TabPFN3 + PolicyContext regression adaptation | 8,023 | 0.730886 | -0.041325 | 4.045091 | 56.789928 |
| TabPFN3 + full TL-ANDI (tl_andi) | 3,067 | 0.478599 | -0.293612 | 2.063303 | 11.752394 |
| TabPFN3 + original context (zero-shot reference) | 8,023 | 0.734036 | -0.038175 | 1.999862 | 12.865974 |
| ElasticNet (zero-shot reference) | 8,023 | 0.438817 | -0.333395 | 3.755853 | 22.475996 |
| RandomForest (zero-shot reference) | 8,023 | 0.765218 | -0.006994 | 2.741883 | 27.844421 |
| XGBoost (zero-shot reference) | 8,023 | 0.683448 | -0.088764 | 2.816235 | 23.604519 |
| SmallMLP (zero-shot reference) | 8,023 | 0.560805 | -0.211406 | 3.116917 | 20.968827 |

The PolicyContext row is the regression adaptation of `Ours no LS`: the balanced floor uses quantile bins of training outcomes, while TabPFN3 keeps the original continuous outcomes. Classification-only probability correction is intentionally omitted.

Full TL-ANDI selects hyperparameters by calibration-validation MSE, uses anchors chosen for the actual held-out HeLa query features, stops when anchor gain reaches zero, and compares against the paper's target-only safety candidate. The separately recorded experiment-level guard also allows the calibrated mixed-context baseline, but cannot replace the reported TL-ANDI result.

The experiment-level guard selected `calibrated_mixed_context` and reached 0.772211 held-out Spearman. This is reported as a guard outcome rather than relabeled as TL-ANDI.

Spearman rank correlation is the primary metric inherited from the original experiment. MAE and MSE are retained to expose absolute-scale errors. Zero-shot rows use the original HEK293T+A549 context and do not consume labeled HeLa calibration rows.
