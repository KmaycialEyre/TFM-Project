# 01 · TFM–OptiPrime 伪速率对应

## 问题

检查 TFM 扰动实验中最稳定的三个特征组，是否对应 OptiPrime 动力学图中的特定过程：

1. 设计几何：PBS/RTT 长度、编辑位置和编辑长度等；
2. spacer 与局部序列；
3. 延伸序列的碱基组成。

## 输入约束

TFM 端沿用 `tabpfn_feature_mechanism/runs/exploration_v1` 中已经完成的扰动预测。每个 query 从三个 donor 重复中选择一个：编辑类型相同、靶位点不同、其余特征距离最小，并要求目标特征组确实发生变化。

OptiPrime 端为 query 和 donor 分别读取以下原始信息：

- spacer 序列；
- PBS 序列；
- RTT 序列；
- 方向统一后的 74 nt 靶序列；
- 编辑类型、编辑长度、编辑器和 scaffold 条件。

程序用这些信息重建完整编辑前、编辑后序列。TFM 的 73 维表格特征不会进入 OptiPrime。

## 比较量

- TFM 差值：query 原预测减去“只把目标特征组替换为 donor 特征”的预测；
- OptiPrime 效率差值：完整 query 序列预测减去完整 donor 序列预测；
- OptiPrime 过程差值：每个发布权重下，query 与 donor 伪速率的对数差。

提取的九个过程为 `pe_on`、`pe_off`、`syn`、`u_fen1`、`rep_u`、`rep_e`、`muts_on`、`muts_off` 和 `mmr`。程序使用官方五组发布权重，保留逐权重结果，并对五组权重取平均作为主分析。

## 运行

在项目根目录执行：

```bash
.venv/bin/python workspace/xudongran/experiments/tfm_next_step_validation/01_tfm_optiprime_pseudorate_alignment/run.py smoke --gpus 4
.venv/bin/python workspace/xudongran/experiments/tfm_next_step_validation/01_tfm_optiprime_pseudorate_alignment/run.py full --gpus 4,5
```

`smoke` 每个特征组取 16 对 A549 序列，用于检查完整链路。`full` 使用四个既有扰动细胞和全部合格 query。本实验只允许使用 GPU 4、5；四个细胞按输入行数均衡分成两路，每张卡依次处理自己的两个细胞。

补跑单个细胞时可添加 `--cells A549`。概率由单精度矩阵运算得到；程序保留原始预测，记录越界数量和最大偏差，只校正配置容差内的极小边界舍入误差，超过容差会立即停止。

## 产物

- `runs/alignment_v1*/`：逐配对输入、逐权重预测、伪速率和日志；体积较大，由 Git 忽略；
- `reports/alignment_v1*/RESULTS.md`：可直接阅读的结论；
- `reports/alignment_v1*/*.csv`：特征组、细胞、发布权重、动力学过程和数值特征层面的紧凑结果表，可提交到 Git。

## 解释范围

TFM 的扰动只改变一个特征组。OptiPrime 比较两条完整真实序列，匹配后的非目标特征很接近，仍可能存在差异。本实验提供跨模型对应证据，后续的同位点真实序列配对用于检验因果关系。
