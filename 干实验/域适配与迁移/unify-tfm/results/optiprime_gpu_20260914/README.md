# OptiPrime 真实数据 GPU 实验结果

两项实验已完成，完整性核验通过。本目录提供结果表、逐条预测与选择记录、数据划分和复现材料，供协作分析。

| 实验 | 完成规模 | 北京时间完成时刻 |
|---|---:|---|
| Unify TFM 跨细胞预测 | 60 项评估 | 2026-09-14 15:27:39 |
| Uni PE 主动回放 | 2,685 次回放、13,425 条轮次记录、53,700 条候选选择 | 2026-09-14 17:27:16 |

## 先看哪些文件

| 文件 | 内容与主键 |
|---|---|
| `unify_tfm/summary.csv` | 按已知目标样本数、模型汇总的误差与排序相关系数 |
| `unify_tfm/evaluations.csv` | 60 项评估；主键为 `seed, k_shot, model` |
| `unify_tfm/predictions.parquet` | 每条候选的真实值、预测值及分组；主键为 `seed, k_shot, model, candidate_id` |
| `unify_tfm/transfer_values.csv` | 与只使用目标细胞已知样本的模型相比，平均绝对误差减少了多少 |
| `unify_tfm/splits/` | 每个种子的源域、目标已知样本与测试候选编号，以及选中的参考集 |
| `uni_pe/summary.csv` | 五种策略的最终表现 |
| `uni_pe/replays.csv` | 每次回放的最终结果；主键为 `locus_id, seed, strategy` |
| `uni_pe/round_summary.csv` | 测量 4、8、12、16、20 条候选后的平均表现 |
| `uni_pe/rounds.parquet` | 完整逐轮记录，含选择前已知数据、预测、区间宽度及本轮测量 |
| `uni_pe/selections.parquet` | 展开的 53,700 条选择记录；`measurement_number` 为累计测量序号 |
| `uni_pe/pools.json` | 179 个候选组及其候选编号 |
| `data/paired_candidates.parquet` | 真实配对测量及本次使用的 13 个特征 |
| `provenance/` | 运行参数、代码与权重指纹、完成状态和补跑沿用结果的记录 |
| `validation/` | 原始测量匹配、划分隔离、指标重算、推理一致性与完整性核验报告 |

```python
from pathlib import Path
import pandas as pd

base = Path('reports/optiprime_gpu_20260914')
metrics = pd.read_csv(base / 'unify_tfm/evaluations.csv')
replays = pd.read_csv(base / 'uni_pe/replays.csv')
rounds = pd.read_parquet(base / 'uni_pe/rounds.parquet')
selections = pd.read_parquet(base / 'uni_pe/selections.parquet')
data = pd.read_parquet(base / 'data/paired_candidates.parquet')

# 用候选编号连接设计特征和真实测量。
selected_designs = selections.merge(data, on='candidate_id', suffixes=('', '_data'))
```

## 数据与单位

数据来自 OptiPrime 补充表 4（LibMMR），源细胞为 HEK293T PE2，目标细胞为 HeLa PE2。原表 10,000 行，保留两种细胞都有测量值的 8,672 行。基准实验使用这些配对记录。主动回放保留候选数至少 30 的 179 个分组，共 8,286 条候选。

`locus_id` 对应原表 `Name, spacer-target`；同组可以包含多个预期编辑。候选主键由原始 `ID` 生成。13 个输入特征为 PBS 长度、同源臂长度、三项 GC 比例和八项设计类别指示值。其它测量结果没有进入特征。

效率列使用 **0–100 的百分比数值**。MAE（平均绝对误差）、RMSE（均方根误差）和 regret（与组内最佳效率的差距）的单位为**百分点**。`success_rate` 和 `success_top10` 使用 0–1。

原始工作簿已在仓库中：

`workspace/xudongran/experiments/cheap_to_expensive_optimization/raw/41587_2026_3261_MOESM3_ESM.xlsx`

## Unify TFM：划分与结果

使用种子 42、123、456，每次按完整候选组留出 25% 作为目标测试组。这些组同时从源域训练和目标域适应样本池排除。目标已知样本数为 1、2、4、8、16，采用同一种子下依次增加的随机样本。测试组的全部候选参与评价。

两种源域迁移 TabPFN 都使用 512 条源域参考样本。`tabpfn_naive` 随机抽取源域参考样本，直接拼接目标已知样本。`unify_tfm` 使用标签分位数平衡与查询覆盖选取参考样本，增加细胞来源标记，再进行先验收缩。参考样本选择可查看测试特征，不读取测试测量值。加权树模型使用完整的允许源域分区。

下表为三个种子的平均 MAE，越小越好：

| 目标已知样本数 | 加权树模型 | 只用目标样本的 TabPFN | 直接拼接的 TabPFN | Unify TFM |
|---:|---:|---:|---:|---:|
| 1 | 11.509 | 21.377 | 11.329 | 12.452 |
| 2 | 11.655 | 16.089 | 11.333 | 12.036 |
| 4 | 11.697 | 14.276 | 11.312 | 11.764 |
| 8 | 11.635 | 14.038 | 11.255 | 11.328 |
| 16 | 11.708 | 14.911 | 11.328 | 11.819 |

直接拼接的 TabPFN 在本次五档预算中均取得最低平均 MAE。排序相关系数按 Spearman 定义计算；恒定预测的相关系数留空。

## Uni PE：回放规则与结果

179 个候选组 × 3 个种子 × 5 种策略，共 2,685 次回放。每次包含五轮、每轮四条测量。**全部策略的第一轮都是按 HEK293T 实测效率选出的前四条候选**，其中也包括随机策略。因此，这里的随机策略表示共同首批测量之后的随机扩展。

后续每轮仅在前一轮整批测量完成后更新。决策函数能访问源细胞测量与已揭示的 HeLa 测量，未观测的 HeLa 结果、组内最优值和成功阈值仅用于模拟测量及事后评价。

`standard_ucb` 使用源域及已知目标测量，以预测均值加不确定程度选点。`target_only_ucb` 只使用已知目标测量。`uni_pe_mechanism` 在源域模型上增加候选多样性和已观测源、目标排序冲突项。本次冲突权重是启发式权重；没有把未测定的生物物理参数或真实陷阱标签填入模型。

20 次测量后的结果：

| 策略 | 平均已测最高效率 | 平均距组内最优的差距 | 命中组内前 10% 的比例 |
|---|---:|---:|---:|
| 源域直接排序 `cheap_greedy` | 51.923% | 0.191 个百分点 | 100.00% |
| 随机扩展 `random` | 51.445% | 0.668 个百分点 | 99.81% |
| 源域模型选点 `standard_ucb` | 51.590% | 0.523 个百分点 | 99.07% |
| 多样性与冲突选点 `uni_pe_mechanism` | 51.542% | 0.571 个百分点 | 99.07% |
| 只用目标测量 `target_only_ucb` | 51.291% | 0.823 个百分点 | 99.07% |

源域直接排序在平均最高效率和平均剩余差距上领先。20 次测量后的成功率接近上限，早期预算曲线可从 `round_summary.csv` 查看。分析时以候选组作为主要单位，同组的三个种子属于重复运行。

## 边界情况、验证与复现

原运行在 `x207` 组遇到四条已测候选的全部特征相同、测量值不同的情况，TabPFN 无法保留输入列。补跑对这类上下文使用已测值的均值与经验 10%–90% 区间，逐轮标记为 `constant_features_observed_empirical`。最终仅 `x207` 三个种子的第 1 轮（轮号从 0 开始）使用此处理，其输入全部来自已测结果。

2,134 份成功检查点逐项通过核验并原样保留，剩余 551 次回放使用修复版完成。初次代码提交为 `292958c`，修复提交为 `ef1e06f`。两项实验均正常退出。核验覆盖原始测量、位点组隔离、指标重算、选择历史、无重复选择、汇总与逐轮表一致、保留检查点的文件指纹。

GPU 模型为 TabPFN v3、8 个集成成员、float32，使用 TabPFN 8.2.0。常驻后端复用权重，各参考集独立拟合预处理，同一参考集的全部查询一起预测。真实数据上的两组官方接口对照检查中，预测均值、预测区间和查询顺序检查的差异均为 0。

从仓库根目录验证本结果包，无需 GPU：

```bash
python reports/optiprime_gpu_20260914/verify_results.py
```

重新运行实验需要本地 TabPFN v3 权重与 CUDA 环境：

```bash
export TFM_TABPFN_WEIGHTS=/path/to/tabpfn-v3-regressor-v3_default.ckpt
export CUDA_VISIBLE_DEVICES=0,1,2
python projects/unify_tfm/run_benchmark.py --output results/reproduce --gpus 0
python projects/uni_pe/run_active_replay.py --output results/reproduce --gpus 1 2
```

数据、模型、代码及运行参数的指纹见 `provenance/`，包内文件校验值见 `artifact_manifest.json`。
