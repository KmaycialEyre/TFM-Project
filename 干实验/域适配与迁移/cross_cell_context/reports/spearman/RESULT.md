# TL-ANDI tuned by validation Spearman

The predictor remains a regression model. This variant changes only the
hyperparameter ranking rule: validation Spearman is primary and MSE breaks
ties. It uses the same random seed, grouped HeLa calibration/query split,
20,000-row source candidate pool, 8,023-row maximum context, TabPFN v3 backend,
and GPU assignment as the MSE-tuned experiment. SHA-256 checksums confirm that
the prepared source and HeLa tables are byte-identical between both runs.

## Pure TL-ANDI comparison

| Tuning metric | Bandwidth | Penalty | Validation Spearman | Source anchors | Final context | Final Spearman | Final MSE | Final MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MSE | 4.508856 | 0.5 | 0.500363 | 1,651 | 2,463 | 0.485289 | 12.012225 | 2.025944 |
| Spearman | 2.980539 | 2.0 | 0.517591 | 1,200 | 2,012 | 0.523690 | 11.853747 | 1.963577 |

Spearman tuning improves held-out Spearman by `+0.038401`, lowers MSE by
`0.158478`, lowers MAE by `0.062367`, and uses 451 fewer source anchors. It
therefore fixes part of the mismatch between the tuning objective and the main
reported metric, but it does not close the gap to the unified-pool TabPFN v3
baseline (`0.711261`) or PolicyContext (`0.726495`).

## Safety candidates

The paper-style target-only candidate has validation Spearman `0.543567`, above
the best TL-ANDI candidate's `0.517591`, so a Spearman-based paper safety gate
selects target-only HeLa regression. Its held-out Spearman is `0.520600`, MSE is
`11.552848`, and MAE is `1.892933`. The pure Spearman-tuned TL-ANDI candidate is
reported separately because its held-out Spearman happens to be slightly higher
(`0.523690`), but held-out labels cannot be used to override the validation
decision.

The broader experiment-level guard also considers the unified-pool stratified
context. It wins validation Spearman (`0.697842`) and reaches held-out Spearman
`0.711261`. This is a baseline fallback, not a TL-ANDI result.

Held-out query labels were used only for final metrics. DLD1 and other excluded
sources were not read.
