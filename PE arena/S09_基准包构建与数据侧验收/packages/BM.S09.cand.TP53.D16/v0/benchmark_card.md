# BM.S09.cand.TP53.D16 / v0

- 日期：2026-09-29。Agent A 数据侧候选包。`protocol_id=PROT.S08.draft`。
- **decision：提案 / 未验证。** `task_eligible=false`。`accepted_benchmark=false`。`scope=data`。
- 不是 S10 面板，不是 S11 原生运行，不是 S13 封存。不宣称基准已验收、主分析已开放、模型可比较、原生已复现、学习已获益。

## 它回答什么

来源内 TP53 D16 A549 sensor 文库：B2 匹配终点精准编辑预测（分层 unfiltered / backsub），以及 B1 固定构建选优的**候选版本**（资格仍为需确定性恢复）。

## 覆盖来源与背景

- 研究族 `SF.TP53.GOULD2024`，文库 `LIB.TP53.SENSOR_D16`。
- 背景：A549 × D16 × 未加 Nutlin。单基因，不支持全基因组代表性。
- 三个重复 R1/R2/R3 **分开**，不池化成一个准确率。
- unfiltered 与 backsub 用同一 `measurement_id` 的关系边连接，不是独立训练/查询对，不升格 B1。

## 标签如何成立

- `aligned = WT + correct + byproduct`（本包复算失败行数见 audits）。
- `corr_perc = 100 * correct / aligned`；aligned=0 标 `undefined_no_coverage` / `BLK.TP53.ZERO`，与 Feat8 处理后 0（`AMB.DP.ZERO`）分列。
- backsub = `max(0, corr−plasmid)`，不是 `(p−b)/(1−b)`。质粒只作减数。
- `peg_0` 不是实测零。

## 组键

`(WT_sensor, CorrectEdit_sensor)` × A549 × D16 × 同一终点合同。`construct_id` 不含 PBS/RTT。R175H 有 7 个 CE sensor，不按变异名池化。

普查（独立观察，**不是**已验收 N）：construct 3850；≥2 peg 3740（3740 线索）；R1 aligned>0 且 ≥2 3054（3054 线索）；≥2 重复 aligned≥100 的设计键 12445（12445 线索）。

## 必要输入

60 nt `WT_sensor` / `CorrectEdit_sensor`、spacer、PBS、RTT、Gould 表方向规则恢复的 `PBS_RTT_5to3`。DeepPrime 74 nt 入口 `required_missing`（不是数据缺失）。禁止 hg38 补侧翼。禁止把公共 Tm 写入替换原生 Tm。`batch_corrected: false`。

## 划分与暴露

角色一律 `development_candidate_not_sealed`。未封查询。禁止 unfiltered/backsub 一个进训练一个进最终查询。禁止随机行划分冒充新位点未见。无合法支持（显式 `no_support` 行）。

## 不可比较

不得与 Feat8 / Diverse 百分数共同 MAE。不得把 backsub 当新湿实验。不得把 74 nt 启发式当 WT74。

## 例行核回

`obs.TP53.D16.R1.unfiltered.peg_2`：aligned=1431，correct=23，corr_perc≈1.607。该观测可被 B1 与 B2 共享，不复制成两次独立实验。命中=True。
