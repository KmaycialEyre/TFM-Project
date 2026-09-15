# OptiPrime 新一代 Unify 真实 GPU 实验结果

本轮 135 项评估全部完成，覆盖 293,805 条测试预测。完整新组合方法在五档目标样本数量下的平均绝对误差均高于直接拼接。直接拼接在其中三档取得九种方法中的最低平均误差。少数条件出现改善，效果随随机种子变化。

实验于北京时间 2026-09-15 08:40:14 启动，08:42:54 完成计算，08:43:12 完成校验。运行代码提交为 [`01c8230`](https://github.com/KmaycialEyre/TFM-Project/commit/01c8230b8582448d328e7e4cf7ded369db95155f)。使用 aietheia 的 GPU 0、1、2，每张卡负责一组随机种子。

## 主要结果

以下为三个随机种子的平均绝对误差，单位为百分点，数值越小越好。

| 已知目标样本数量 | 直接拼接 | 完整新组合 | 本轮平均误差最低的方法 |
|---:|---:|---:|---|
| 1 | 11.329 | 20.896 | 直接拼接：11.329 |
| 2 | 11.333 | 14.419 | 直接拼接：11.333 |
| 4 | 11.312 | 11.850 | 预测混合：11.260 |
| 8 | 11.255 | 11.818 | 离散来源标记：11.042 |
| 16 | 11.328 | 12.474 | 直接拼接：11.328 |

`unify_residual_gate` 在 4 个目标样本时，平均误差相对直接拼接下降约 0.46%。三个种子对应的相对改善分别为 **+6.29%、−2.30%、−2.30%**。正值表示误差降低。

`tabpfn_markers` 在 8 个目标样本时，平均误差相对直接拼接下降约 1.89%。三个种子对应的相对改善分别为 **+10.22%、−4.46%、+0.38%**。

排序质量单独使用 Spearman 相关系数衡量，数值越大表示排序越一致。4 个目标样本时，预测混合方法的平均排序相关系数为 0.342，直接拼接为 0.419。平均绝对误差与排序质量需分别考察。

本轮保留每个随机种子的结果。三个种子之间包含数据划分及目标样本抽取的变化；当前结果尚未显示完整新组合在这份真实数据上的稳定优势。

## 实验设置与校验

- 数据：OptiPrime LibMMR 原始补充表中的 8,672 条配对实测记录，HEK293T PE2 → HeLa PE2，13 个设计特征。
- 测试集：约 25% 的完整 spacer-target 分组；这些分组同时从源训练数据和目标适配样本中排除。
- 目标样本数量：1、2、4、8、16；随机种子为 42、123、456；共 9 种方法。
- TabPFN：本地 v3 权重，8 个集成成员，float32，GPU 常驻推理。所有迁移方法最多使用 512 个源样本。
- 预测混合权重：只通过已知目标样本内部的分组验证确定，共 18 个校准条件。每个验证分组的目标标签均从相应预测上下文中排除。
- BFQC、最优传输筛选及连续来源特征允许使用未标注的测试输入特征；测试测量值仅用于最终评分。
- 135 项评估和全部预测的标签、数据划分、指标及验证分组检查均通过。
- 上一轮四种基线的 **130,580 条预测逐条完全一致，最大差异为 0**。

完整方法定义、边界处理和运行参数见 [protocol.md](protocol.md)。1、2 个目标样本时，新组合和预测混合方法包含目标尺度校正与均值收缩。本轮没有将这两个步骤拆开进行消融，结果无法单独确定每个步骤的贡献。

各条件的运行时间包含共享模型权重及预测缓存的影响，适合记录本轮实际计算耗时，不宜直接用于各方法独立运行速度的排名。

## 文件索引

| 文件 | 内容 |
|---|---|
| `summary.csv` | 45 行汇总：每档目标样本数量 × 9 种方法 |
| `evaluations.csv` | 135 项评估的指标、耗时、设备和预测类型 |
| `paired_comparison.csv` | 与同种子、同样本数量下直接拼接的配对比较 |
| `predictions.parquet` | 293,805 条逐候选预测及真实测量值 |
| `gate_summary.csv` | 18 个校准条件的权重、验证误差及测试误差 |
| `diagnostics.json` | 每个条件的源样本选择、验证分组、验证预测及混合权重 |
| `splits/` | 三组完整的数据划分和样本标识 |
| `data/` | 配对特征、测量值及原始数据来源信息 |
| `provenance/` | 原始运行清单、启动记录、退出状态和校验报告 |
| `artifact_manifest.json` | 本结果包各文件的大小与 SHA-256 指纹 |
| `verify_results.py` | 可在 CPU 上运行的独立结果包检查 |

`diagnostics.json` 中的 `selected_source_indices` 对应同一种子 `splits/seed_*.json` 中 `source_row_ids` 的位置；验证位置对应 `shot_candidate_ids` 的位置。

## 开始分析

在仓库根目录使用 pandas 读取：

```python
from pathlib import Path
import pandas as pd

root = Path("reports/optiprime_nextgen_20260915")
summary = pd.read_csv(root / "summary.csv")
paired = pd.read_csv(root / "paired_comparison.csv")
predictions = pd.read_parquet(root / "predictions.parquet")
print(summary.pivot(index="k_shot", columns="model", values="mae_mean"))
```

独立检查需在包含原始补充表和上一轮结果包的仓库中运行，依赖 numpy、pandas、scipy 和 pyarrow，无需 GPU 或模型权重：

```bash
python reports/optiprime_nextgen_20260915/verify_results.py
```

在 aietheia 上复现同一配置：

```bash
source tools/inference_audit/env.sh
python projects/unify_tfm/run_real_benchmark.py \
  --output results/nextgen_optiprime_repeat \
  --gpus 0 1 2 --seeds 42 123 456 --shots 1 2 4 8 16 \
  --context-budget 512 --n-estimators 8 --gate-folds 4
```

复现时应使用上述运行提交以及清单中记录的数据、权重和软件版本。本轮结论限定于这份 OptiPrime 数据和当前跨细胞方向。
