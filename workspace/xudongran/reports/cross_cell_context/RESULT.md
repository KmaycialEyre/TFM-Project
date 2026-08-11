# Cross-cell context retrieval result

All three TabPFN3 rows use the same 8,023-row context budget and the same full 4,050-row HeLa query. Direct TabPFN3 uses the original HEK293T+A549 context; the two query-aware methods retrieve 8,023 rows from a larger 20,000-row candidate pool. Parameters were selected on a fixed internal split grouped by target locus. HeLa labels were used only for the final reported metrics. DLD1 was not opened.

| Method | Context | Spearman | Δ vs direct | MAE |
| --- | ---: | ---: | ---: | ---: |
| TabPFN3 + original HEK293T/A549 context | 8,023 | 0.729280 | +0.000000 | 2.019580 |
| TabPFN3 + PolicyContext regression adaptation | 8,023 | 0.762487 | +0.033207 | 4.260435 |
| TabPFN3 + TL-ANDI retrieval | 8,023 | 0.450069 | -0.279212 | 4.897733 |
| ElasticNet (full 8,023 reference) | 8,023 | 0.432914 | -0.296367 | 3.804322 |
| RandomForest (full 8,023 reference) | 8,023 | 0.761477 | +0.032197 | 2.694760 |
| XGBoost (full 8,023 reference) | 8,023 | 0.680708 | -0.048572 | 2.799321 |
| SmallMLP (full 8,023 reference) | 8,023 | 0.561170 | -0.168111 | 3.157974 |

The PolicyContext row is the regression adaptation of `Ours no LS`: the balanced floor uses quantile bins of training outcomes, while TabPFN3 keeps the original continuous outcomes. Classification-only probability correction is intentionally omitted.

The conventional models reproduce Wangheyi's fixed full-training references using the same 8,023 original rows.

Spearman rank correlation is the primary metric inherited from the original experiment. MAE is retained because the mixed editor/cell candidate pool can improve ranking while shifting the absolute outcome scale.
