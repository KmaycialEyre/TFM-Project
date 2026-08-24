# formal_v1 可共享结果

这里保存九细胞正式实验中适合直接提交到 Git 的汇总数据。所有表格均为 CSV，GitHub 可以直接预览，也便于用 pandas、R 或电子表格读取。

## 目录

### `main_experiment/`

主实验共完成 315/315 个“模型 × 细胞 × 随机种子”组合，包含我们在 HEK293T 上训练并做少样本适配的 XGBoost、MLP、OPED adapted、DeepPrime-F1、PRIDICT2-74bp-F1，以及两条 TabPFN 比较路线。

- `ranking.csv`：排除 HepG2 后，对其余八个目标细胞等权平均得到的主榜。
- `per_cell_metrics.csv`：每个模型在每个细胞上的五个随机种子均值、标准差和 95% 置信区间。
- `per_run_metrics.csv`：315 个单独运行的指标，可用于重新汇总和统计检验。
- `summary.json`：完成状态、主榜和 HepG2 的单独结果。

HepG2 只有 12 个适配样本，测试集也明显更小，因此单列展示，没有混入八细胞主榜。

### `official_weights/`

这里保存 DeepPrime、PRIDICT2 和 OPED 作者发布权重的复现实验结果。官方模型支持的细胞集合和训练条件并不完全相同，相关数值作为附录参考。

- `macro_summary.csv`：每种官方参考路线在其支持细胞上的宏平均。
- `cell_summary.csv`：逐细胞、五个随机种子的平均结果。
- `per_run_metrics.csv`：165 个“官方路线 × 支持细胞 × 随机种子”组合。
- `same_cell_comparison.csv`：官方路线与主实验各模型在共同细胞上的对照。
- `summary.json`：官方参考组的简要汇总和风险提示。
- `provenance/`：官方仓库提交号、权重数量、校验值、覆盖率和 PRIDICT2 复现误差。

`official_weights/contamination_audit/` 是更严格的逐权重审计。它只保留依据作者折号和公开训练集能够判定为干净的测试行，并在完全相同的行上与 PolicyContext 配对比较：

- `pairwise_per_weight.csv`：每个独立官方权重或输出头的汇总。
- `pairwise_per_cell.csv`：逐权重、逐细胞汇总。
- `pairwise_per_run.csv`：逐权重、逐细胞、逐随机种子的 1,270 条结果。
- `audit_summary.json`：覆盖范围、排除规则和污染计数。

官方集合预测会平均多个权重。严格审计逐个权重检查，两组数字回答的问题不同。科学解释请同时阅读 [`official_reference/RESULTS.md`](../../official_reference/RESULTS.md) 和 [`official_reference/CONTAMINATION_AUDIT.md`](../../official_reference/CONTAMINATION_AUDIT.md)。

## 指标

- `spearman`：预测排序与真实排序的一致程度，是本实验的主指标，越高越好。
- `pearson`：预测值与真实值的线性相关程度，越高越好。
- `mae`：平均绝对误差，越低越好。
- `rmse`：均方根误差，对较大的单点误差更敏感，越低越好。
- `seed`：随机种子。正式实验固定使用 42、43、44、45、46。

## 完整性与体积控制

[`manifest.json`](manifest.json) 记录每个发布文件的行数、列名、字节数、SHA-256 校验值、原始运行文件校验值和生成时对应的代码提交。发布目录不包含模型权重、逐行预测、标签、数据拆分、检索上下文、缓存、日志或临时恢复文件。这些大体积产物继续保存在计算服务器的 `runs/formal_v1/` 中，并由 `.gitignore` 排除。

重新导出：

```bash
python workspace/xudongran/experiments/hek293t_cross_cell_adaptation/scripts/export_publishable_results.py \
  --run-root workspace/xudongran/experiments/hek293t_cross_cell_adaptation/runs/formal_v1 \
  --output workspace/xudongran/experiments/hek293t_cross_cell_adaptation/reports/formal_v1 \
  --source-git-commit "$(git rev-parse HEAD)"
```

当前目录对应已完成的 64-shot/12-shot 正式实验。尚未完成的 shot 梯度扩展没有混入这些表格。
