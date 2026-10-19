# 跨文献标定：完整真实数据结果

DeepPrime HEK293T PE2 → PRIDICT2 HEK293T PE2。2026-09-09 16:43 至 2026-09-10 00:23（北京时间），使用 GPU 3、4、5，批量 16，TabPFN 单模型配置。运行正常结束。

## 分析入口

- [完整指标表](calibration_metrics.csv)：111 行，每行对应一种方法、校准样本数 k 和随机种子。
- [汇总报告](reports/CALIBRATION_REPORT.md)与[机器可读汇总](reports/summary.json)：五个种子的均值及排序相关性标准差。
- `analysis/predictions_seed_42.parquet` 至 `analysis/predictions_seed_46.parquet`：**全部五个种子的逐条预测**，每文件 109,194 行，共 545,970 行。每种子包含 18,199 个固定评估样本 × 6 档 k。
- [校准样本名单](analysis/calibration_selections.csv)：每个种子的 32 条样本，`selection_order <= k` 为该档实际使用的样本。
- `analysis/evaluation.parquet`、`analysis/calibration_pool.parquet`、`analysis/source_pool.parquet`：固定评估集、校准候选池和源候选池的记录标识、靶位点及真实值。
- [完整性核查](analysis/validation.json)：逐一重算 111 组指标，检查全部 30 组 seed/k 组合覆盖同一评估集、无重复、预测有限、真实值一致；核对全部 15 个工作进程代码摘要。
- [运行配置与数据说明](manifest.json)、`seed_*/shard_*/runtime.json`、`timings.json`、日志及完成标记：用于追溯运行。
- [性能实测](performance/profile_cuda_5.json)：正式运行前的批量性能和数值一致性验证。

## 当前结果

| 方法 | k | 平均绝对误差 | 排序相关性（Spearman） |
|---|---:|---:|---:|
| 源上下文零样本预测 | 0 | 0.2606 | 0.6887 |
| 混合上下文标定 | 4 | 0.2607 | 0.7139 |
| 混合上下文标定 | 8 | 0.2614 | 0.6132 |
| 混合上下文标定 | 32 | 0.2343 | 0.5909 |
| 仅目标样本预测 | 32 | 0.2067 | 0.6044 |

除零样本结果外，表中均为五个种子的算术均值。4–8 个校准样本的平均绝对误差基本持平；32 个样本的混合上下文标定降低误差约 10.1%，排序相关性下降。仅目标样本的 32 样本配置取得更低误差。不同种子的波动见完整指标表。固定评估集上的种子波动反映校准样本选择变化；MLP 还包含源模型初始化变化。汇总值未提供统计显著性检验。

## 字段与读取

预测文件每行由 `seed`、`k`、`eval_index` 唯一定位。`observation_id` 可连接项目原始数据；`target_locus_id` 可用于按靶位点汇总及重采样。`y_true` 为真实效率，与预测列使用相同数值尺度。

预测列：`zero_shot_source`（源上下文零样本 TabPFN）、`in_context_policy`（混合上下文）、`target_only`（仅目标样本）、`ridge_adapter`（线性模型及标定）、`mlp_finetune`（神经网络及微调）。`k=0` 的 Ridge/MLP 为源模型基线。零样本 TabPFN 仅在 seed=42、k=0 计算一次，所有比较共享这个基线；其他位置的空值表示该配置不适用。对任一方法分析前，筛去对应列的空值。

```python
from pathlib import Path
import pandas as pd

run = Path("workspace/xudongran/experiments/cross_literature_calibration/results/real_batched_v2_final_20260909")
metrics = pd.read_csv(run / "calibration_metrics.csv")
pred = pd.concat([pd.read_parquet(f) for f in sorted((run / "analysis").glob("predictions_seed_*.parquet"))], ignore_index=True)
policy = pred.loc[pred.k.eq(32)].dropna(subset=["in_context_policy"])
print(metrics.groupby(["method", "k"]).mae.agg(["mean", "std"]))
```

依赖：Python、pandas、pyarrow。误差指标直接用原始预测计算；`calibration_slope` 与 `calibration_intercept` 拟合 `y_true = slope * prediction + intercept`，理想值分别为 1 和 0。ECE 为分箱后预测均值与真实值均值的加权绝对差，具体定义见同分支运行代码。

在 seed=45、46 的 k=2 线性标定结果中，斜率拟合触发数值条件不佳提示；这两组斜率、截距的稳定性有限，分析时应结合预测分布和误差指标。

## 复现与核验

实验代码和配置随本分支提交，计算代码提交为 `4fb3db8`。本次发布前重新运行 8 项实验测试，全部通过；计算代码摘要与正式运行一致。[实验说明](../../README.md)给出运行步骤。`manifest.json` 中的 `revision` 是运行开始前的基础提交；`code_hash` 记录当时含未提交修改的实际计算代码。模型权重及原始特征数据使用配置中的服务器路径。分析包保留了固定样本标识、标签和校准次序；服务器运行目录保留 `prepared.npz`、模型预测断点和代码快照。

`SHA256SUMS` 可检验本结果包所有已发布文件的内容。
