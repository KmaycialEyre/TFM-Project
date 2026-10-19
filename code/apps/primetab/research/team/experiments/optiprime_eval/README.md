# OptiPrime公开权重对照

提交包同时归档两个种子的阶段结果和五个种子的完成结果。完整版本见`runs/corrected_v2_seedwise/results/through_seed_46/`，评审表原引用版本见`through_seed_43/`。输入、逐条预测与统计结果已随包提供，公开权重按固定上游版本准备。以下为实验原始方法说明及阶段记录。

# OptiPrime 官方权重评测

本目录在 `formal_v1` 的冻结跨细胞测试拆分上运行 OptiPrime 发布的五个模型，并与相同行上的 prism 结果比较。五个 OptiPrime 模型分别推理后取逐行平均，保持作者代码的部署方式。

仓库只保存实现、测试、实验清单和小型指标表。生成的输入、逐行预测、特征缓存和日志约 1.1 GB，均由本目录的 `.gitignore` 排除。

## 修复内容

最初的适配器能够完成推理，但下列映射会改变模型输入并降低排序效果：

| 项目 | 旧适配 | 当前适配 |
|---|---|---|
| DeepPrime 优化型 pegRNA 骨架 | `SpCas9_OG` | `GC_F+E` |
| PRIDICT2 Cas9 编辑器 | `PEmax-Cas9` | `PE2-Cas9` |
| PRIDICT2 稳定结构 | `none` | `tevoPreQ1` |
| DeepPrime HeLa 时间 | 5 | 7 |
| K562/MLH1dn 分组 | 未发布的临时组名 | `Schwank_K562` |
| HepG2 和小鼠分组 | 未发布的临时组名 | 作者设计脚本使用的 `Liu_HeLa` 默认组 |
| 留出集定义 | 按细胞名称推断 | 按原始数据的拆分字段分类 |

`build_inputs.py` 会拒绝发布模型中不存在的分组，避免未知组被静默加载成全零参数。小鼠实验使用的 PE2ΔRnH 没有对应的 OptiPrime 输入类别，因此结果明确标记为使用 HeLa 默认条件的范围外测试。

## 评测分层

主要结论只采用 `strict_held_out`：DeepPrime 原始数据中标记为 `Test` 的行。其余数据仍输出，解释时分别标记为：

- `training_source_overlap`：来自 DeepPrime 的训练行；
- `nested_cv_unresolved`：PRIDICT2 Library-Diverse。论文采用嵌套交叉验证，但发布权重没有提供精确的行到模型折映射；
- `arrayed_source_overlap_unknown`：PRIDICT2 Arrayed-PE，与发布权重的重叠关系无法严格确定；
- `all_rows_descriptive`：全部冻结测试行，仅作描述性汇总。

这套分层避免把缺少证据的数据称为“无泄漏测试”。

## 已发布结果：种子 42

种子 42 共生成 24,063 条预测。输入和输出 ID 完全一致，所有预测均为有限数值。Spearman 排序相关性越接近 1，说明预测排序越接近真实排序。

| 细胞 | 修复前 OptiPrime | 修复后 OptiPrime | prism |
|---|---:|---:|---:|
| A549 | 0.6152 | 0.6278 | 0.6823 |
| HCT116 | 0.6519 | 0.6552 | 0.7913 |
| HeLa | 0.5783 | 0.6716 | 0.8515 |
| MDA-MB-231 | 0.5611 | 0.5557 | 0.7257 |
| NIH3T3 | 0.6944 | 0.7141 | 0.7888 |
| **严格留出宏平均** | **0.6202** | **0.6449** | **0.7679** |

修复使种子 42 的严格留出宏平均提高 0.0247，其中 HeLa 提高 0.0933。OptiPrime 在严格留出集上的平均绝对误差为 0.0325，prism 为 0.0424；OptiPrime 的效率数值更接近真实值，prism 的样本排序更强。上表保留种子 42 的修复前后直接对照。

### 最新累计结果：种子 42–43

两个种子共完成 18 个“细胞—种子”任务。下表为每个细胞的两种子均值：

| 细胞 | OptiPrime | prism |
|---|---:|---:|
| A549 | 0.6431 | 0.6662 |
| HCT116 | 0.6635 | 0.7927 |
| HeLa | 0.6709 | 0.8526 |
| MDA-MB-231 | 0.5591 | 0.7265 |
| NIH3T3 | 0.6975 | 0.7849 |
| **严格留出宏平均** | **0.6468** | **0.7646** |

两种子累计的严格留出平均绝对误差为 OptiPrime 0.0325、prism 0.0415。当前结果仍属阶段性结果，五个种子完成后再报告最终均值和波动范围。

机器可读结果：

- [`summary.json`](runs/corrected_v2_seedwise/results/through_seed_42/summary.json)
- [`metrics_by_cell_seed.csv`](runs/corrected_v2_seedwise/results/through_seed_42/metrics_by_cell_seed.csv)
- [`metrics_by_protocol_cell.csv`](runs/corrected_v2_seedwise/results/through_seed_42/metrics_by_protocol_cell.csv)
- [种子 42–43 累计 `summary.json`](runs/corrected_v2_seedwise/results/through_seed_43/summary.json)
- [种子 42–43 累计逐任务指标](runs/corrected_v2_seedwise/results/through_seed_43/metrics_by_cell_seed.csv)
- [种子 42–43 累计分层指标](runs/corrected_v2_seedwise/results/through_seed_43/metrics_by_protocol_cell.csv)
- [`experiment_manifest.json`](experiment_manifest.json)

## 文件说明

- `build_inputs.py`：重建编辑后序列，映射实验条件，并保留来源拆分字段；
- `run.py`：调用官方反应图和五个发布权重完成推理；
- `run_all.py`：严格按种子顺序运行，一个种子内部按行数均衡分配到空闲 GPU；
- `summarize.py`：按数据来源证据分层并生成增量结果；
- `test_optiprime_eval.py`：覆盖骨架、编辑器、时间、分组、序列重建和评测协议。

完整依赖、数据版本和官方仓库提交记录在 `experiment_manifest.json`。本次使用的 OptiPrime 官方源码提交为 `475db8a43d2fb69b030a8a781e2d365306119cc5`。

## 验证与运行

在项目根目录运行回归测试：

```bash
.venv/bin/python -m pytest -q \
  research/team/experiments/optiprime_eval/test_optiprime_eval.py
```

在配置好项目虚拟环境、OptiPrime 环境和统一数据的计算节点上启动完整运行：

```bash
nohup .venv/bin/python -u \
  research/team/experiments/optiprime_eval/run_all.py \
  --run-dir research/team/experiments/optiprime_eval/runs/corrected_v2_seedwise \
  --gpus auto --max-gpus 4 --batch-size 256 \
  > research/team/experiments/optiprime_eval/runs/corrected_v2_seedwise/launcher.log 2>&1 &
```

运行顺序固定为 42、43、44、45、46。每个种子完成后立即生成独立的 `through_seed_<seed>` 指标目录，后续种子不会覆盖已经发布的结果。
