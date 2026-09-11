# 特征扰动工况分层

只读已发表的扰动汇总表，把四细胞拆成两种工况，并标明小鼠 OptiPrime 对齐不可进主声明。不重跑模型。

```bash
python workspace/sunxiran/experiments/feature_perturbation_regimes/analyze.py
python workspace/sunxiran/experiments/feature_perturbation_regimes/tests/test_analyze.py
```

结果在 `reports/regime_v1/RESULTS.md`。和同类论文比证据层、通道是否合理、以及要不要把系数做大，见 `reports/regime_v1/EVIDENCE_MEMO.md`。
