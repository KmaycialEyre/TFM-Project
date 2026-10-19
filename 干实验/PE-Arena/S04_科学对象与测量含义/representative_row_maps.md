# 代表行映射（四类高风险；正式）

日期：2026-09-23。Agent C 收束。代表行听 B。对象／终点听 A。  
decision：提案 / 未验证。  
机器摘录：`_drafts/B/snapshots/representative_rows.tsv`（路径引用，不复制 Feat8/FASTQ/xlsx）。xlsx 仅打开抽取单元格。

第一层裁定对象身份；本表只写**模型将消费什么、不得看成什么**。模型输入等价类只解释分辨力，**不减少实际候选**。

---

## 1. 序列相同但对象不同

### 1.1 TP53 sensor 汇总 vs 内源汇总（同变异名）

| 项 | 值 |
|---|---|
| 文件 | `可行性审计/原始资料/p53_sensor_endogenous.csv` |
| 行键 | `Mutation=R175H` |
| 原值 | Sensor-D3=`0.979819`；Endogenous-D3=`0.094687`（同表另有 D7） |
| 合同 | `EC.TP53.SENSOR_ENDOGENOUS.pairing_no_peg_id.v0` |
| 模型将看到什么 | 若只喂变异名或只喂 60 nt `WT_sensor`，两行在序列/名称上可撞车 |
| 不得看成什么 | 同一 `construct_id`、同一次 `observation_id`、可互换的效率真值 |
| 对入口 | DeepPrime/PRIDICT2 必须消费**已核实构建窗**，不是基因名。ePRIDICT/PrimeNet 缺实际位置则 `required_missing`，不得用 `chr17:7578406` 冒充 sensor 整合位置 |

同文件 `E285Q`：内源 D7=`50.060714` vs sensor D7=`75.158212`。名称相同不能 top-k 混组。

### 1.2 同一 60 nt sensor 窗 ≠ 74 nt 模型靶窗 ≠ 内源扩增子

| 项 | 值 |
|---|---|
| 文件 | `p53_design.csv` `peg_0` |
| 列 | `WT_sensor`（60 nt）；`chr17` `start=7578406` |
| A 裁定 | `WT_sensor` 恒 60 nt；启发式 74 mer ≠ DeepPrime WT74；完整 `CorrectEdit_sensor` 不是 oligo 连续子串；装配 hg19 reconstructed |
| 模型将看到什么 | DeepPrimeGuideRNA 若收到 60 nt 会在 `len(target)!=74` 处失败 |
| 不得看成什么 | 已合法的 DeepPrime 输入；也不得用 hg38 补载体侧翼凑 74 nt |
| 合法缺失 | **`required_missing`**（听 A：DeepPrime 兼容 74 nt 本步未恢复） |

### 1.3 TRIP 整合坐标 ≠ 参考位点

| 项 | 值 |
|---|---|
| 文件 | `pridict2_supplement.xlsx` sheet `12` |
| 行键 | `barcode=TTGAGGTGTACCGGAG` |
| 原值 | `chromosome=chr3` `position=5775523` `PE_editing_efficiency=50.428918` |
| 合同 / 阻断 | `EC.PRIDICT2.SHEET12.TRIP_unverified_LUT.v0`；`BLK.TRIP.LUT` |
| 不得看成什么 | reporter 序列来源基因组位点；完整实际整合 LUT；PE 与 BE/Cas9 效率可加 |

### 1.4 同设计 reporter vs 内源（sheet 7）

| 项 | 值 |
|---|---|
| 文件 | sheet `7` 首行 |
| 列 | `K562_edited_percentage_reporter=2.230256` vs `K562_edited_percentage_endogenous=13.694565`；`chr21:14762784` hg38 |
| 合同 | `EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0` |
| 另有预测列 | `PRIDICT2_0_editing_Score_deep_HEK=45.911586` |
| 不得看成什么 | 一个终点；也不把基因组坐标自动当成 TRIP 整合或 sensor 整合 |

---

## 2. 同名字段不同上下文

### 2.1 PRIDICT2：物理 reporter 窗 vs 训练输入窗

同一 `barcode=CGGTGCAT`（`Name=singlebpreplacement_0`；spacer/PBS/RTT 跨文件一致；HEK 标签 52.0769，差仅导出精度）：

| 列 / 表 | 原值（99 nt） | A 字段 |
|---|---|---|
| 正式补表 `wide_initial_target`（物理 reporter） | `CACCGTGGCCCCAGTTAGCCACTGGCAACTGGGGCCTGAGGGCAGCGAGCCAGCTGCCCTGCTCAGAAAAAAAATTCTAGTTGGTTTAACGCGTAACTA` | `F.P2.wide_initial_target` |
| 正式补表 `wide_initial_train` | `CTCTTTGGCCCCAGTTAGCCACTGGCAACTGGGGCCTGAGGGCAGCGAGCCAGCTGCCCTGCTCAGAGGCACTGCAGAGCAGAGACCTAACTCTGGTGC` | `F.P2.wide_initial_train` |
| 另存 Diverse `wide_initial_target` | 与上一行 **完全相同** | 训练视图 |

`pridict2_predict.py` 读字面列名。全表事实：22956 对 barcode 上同名 `wide_initial_target` **全部不同**（独立观察）。**R0 尚未跑：发布权重实际拟合哪一窗 = unknown。** 不得挑相关更高者。绑定 `AMB.WINDOW.TRAIN`。

spacer=`GCCAGTTAGCCACTGGCAAC`（20 nt，额外 G）vs `protospacerlocation_only_initial=[10,29]`（19 nt）。

### 2.2 同 `Name` 不同物理窗（不得按名称 top-k）

`deletion_0`：barcode `ACGCCGCG` 窗以 `GGCGTTTACAAGTGGGTA...` 起；`CCTCCAAA` 以 `GGAGGTTACAAGTGGGTA...` 起。完整 WT/产物窗对 29767 条均唯一，`n_groups_ge2=0`。绑定 `BLK.DIVERSE.NAME`／`BLK.DIVERSE.B1.FULLWIN`。

### 2.3 TP53 PBS/RTT 展示方向 vs 5'-to-3' RNA

**peg_0** `PAM_strand=+`：`reverse(RTT)+reverse(PBS) == PBS_RTT_5to3`（本步对真实行复算为 True）；`RTT+PBS` 与 `PBS+RTT` 均 False。  
**peg_2** `PAM_strand=-`：`PBS_RTT_5to3 == RTT+PBS`。  
A 已核回 Gould 表公式，不推广。DeepPrime 原生 `rtpbs = rtt + pbs`。禁止故意反转当对照。

---

## 3. 同名「效率」不同量

### 3.1 MinsePIE 相对丰度

`minsepie_screendata.csv` `name=Gly4` `axis_name=FANCF HEK293T`：`percIns=1.8754581841027285`。按 axis 重算 z≈3.232。合同 `EC.MINSEPIE.SCREENDATA.percIns.v0`。不得看成 B2。当前非空 percIns 对 B2 **资格为零**（硬限制）。

### 3.2 TP53 单候选精准产物比例（D16）

`p53_D16_R1_unfiltered.csv` `peg_2`：aligned=`1431`，WT=`1216`，correct=`23`，byproduct=`192`，`corr_perc=1.607268`。合同 `EC.TP53.D16.unfiltered_counts.v0`。不得看成纯度或 Nutlin。

### 3.3 设计分 PEGG_score

`peg_0` `PEGG_score=3.72`。合同 `EC.TP53.DESIGN.pegg_score_not_measurement.v0`。

### 3.4 DeepPrime 处理后效率

Feat8 `No.=1` `Fold=Test` `Measured_PE_efficiency=9.89010989`，`WT74_On` 长 74。**本步只读首行，未复制 Feat8。** 合同 `EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0`。不得与 D16 共同 MAE。PRIDICT2 Model B 使用全部 288,793 行含该 Test 类记录 → 不是新监督。

---

## 4. 原生分数 vs 展示派生

### 4.1 DeepPrime 连续头 vs 变换

GenET：集成平均后 `preds = np.exp(preds) - 1`。论文 softplus 是另一入口。训练 `mean.csv` 列名 ≠ Genet `mean_231124.csv`。

### 4.2 零读深文件里的 0 与 100

`peg_0`：aligned=`0`，`corr_perc=0.0`，`WT_perc_backsub=100.0`。**不是实测零。** `BLK.TP53.ZERO`。unfiltered R1 零对齐独立观察 6386；backsub/设计子集 5934。Feat8 效率 0 另为 `AMB.DP.ZERO`。

`peg_1` aligned=`2` 仍远低于 ≥100 规则；低深度 ≠ 实测零。

### 4.3 同输入张量、不同测量值

`DP_A549_PE2max` `No_test=1506` 与 `No_train=11` 共享 WT74/几何，y 不同。输入等价类保留各自身份，**不删候选**。`Fold=Test` ≠ 序列未见。

### 4.4 预测列 vs 实测列（sheet 7）

`PRIDICT2_0_editing_Score_deep_HEK=45.911586` vs reporter `22.440268` vs 内源 `3.878674`。预测列不得填补缺失测量。

### 4.5 PRIDICT2 三输出维

`decoder_HEK.pkl` `W_mu (3,72)` 与 v1 同形状。不得因形状匹配写成 intended/unintended/unedited。`I.L1.PRIDICT2.W_MU3` 仍隔离。

---

## 5. 打开状态

| 来源 | 状态 |
|---|---|
| TP53 设计/D16/sensor 汇总、MinsePIE screendata/results、Feat8 首行、DeepPrime overlap CSV、PRIDICT2 xlsx 代表单元格 | 已打开 |
| Easy-Prime rawX/topX 文件 | **blocked** |
| PrimeNet `dataset.csv` | **blocked** |
| ePRIDICT 轨道 / OptiPrime weights / MinsePIE `.sav` / OPED 权重 | **blocked** |
| TFM 执行包 | **blocked** |
| DeepPrime6/7 权重 | **blocked** |
| 官方函数可重复输出 | **blocked** |
