# 代表行映射（四类高风险）

日期：2026-09-23。Agent B。decision：提案 / 未验证。  
机器摘录：`snapshots/representative_rows.tsv`。未复制 Feat8/FASTQ/xlsx。xlsx 仅打开抽取单元格。

第一层裁定对象身份；本表只写**模型将消费什么、不得看成什么**。模型输入等价类只解释分辨力，**不减少实际候选**。

---

## 1. 序列相同但对象不同

### 1.1 TP53 sensor 汇总 vs 内源汇总（同变异名）

| 项 | 值 |
|---|---|
| 文件 | `可行性审计/原始资料/p53_sensor_endogenous.csv` |
| 行键 | `Mutation=R175H` |
| 原值 | Sensor-D3=`0.979819`；Endogenous-D3=`0.094687`（同表另有 D7） |
| 模型将看到什么 | 若只喂变异名或只喂 60 nt `WT_sensor`，两行在序列/名称上可撞车 |
| 不得看成什么 | 同一 `construct_id`、同一次 `observation_id`、可互换的效率真值 |
| 对入口 | DeepPrime/PRIDICT2 必须消费**已核实构建窗**，不是基因名。ePRIDICT/PrimeNet 缺实际位置则 `required_missing`，不得用 `chr17:7578406` 冒充 sensor 整合位置 |

同文件 `E285Q`：内源 D7=`50.060714` vs sensor D7=`75.158212`。名称相同不能 top-k 混组。

### 1.2 同一 60 nt sensor 窗 ≠ 74 nt 模型靶窗 ≠ 内源扩增子

| 项 | 值 |
|---|---|
| 文件 | `p53_design.csv` `peg_0` |
| 列 | `WT_sensor`（60 nt）`CAGCACATGACGGAGGTTGTGAGGCGCTGCCCCCACCATGAGCGCTGCTCAGATAGCGAT`；`chr17` `start=7578406` |
| 模型将看到什么 | DeepPrimeGuideRNA 若收到 60 nt 会在 `len(target)!=74` 处失败（`genet_PrimeEditor.py` L293） |
| 不得看成什么 | 已合法的 DeepPrime 输入；也不得用 hg38 补载体侧翼凑 74 nt（审计 5.2B：全部 28219 条可由 oligo 恢复 74 nt，**不能用人体参考基因组填充 reporter**） |
| 合法缺失 | 74 nt 未由第一层确定性恢复 → `required_missing`，不编造碱基 |

### 1.3 TRIP 整合坐标 ≠ 参考位点

| 项 | 值 |
|---|---|
| 文件 | `pridict2_supplement.xlsx` sheet `12` |
| 行键 | `barcode=TTGAGGTGTACCGGAG` |
| 原值 | `chromosome=chr3` `position=5775523` `PE_editing_efficiency=50.428918`；同栏还有 ABE8e/BE4max/Cas9 效率与 ATAC 窗均值 |
| 模型将看到什么 | ePRIDICT 若被喂 `chr3:5775523` 会读该坐标轨道；PrimeNet 表观必须对**实际被编辑位置** |
| 不得看成什么 | reporter 序列来源基因组位点；完整实际整合 LUT（S03：sheet 12 ≠ 已验收 LUT）；PE 与 BE/Cas9 效率可加或可替换 |
| 状态 | 表可打开；**LUT 身份交回第一层** |

### 1.4 同设计 reporter vs 内源（sheet 7）

| 项 | 值 |
|---|---|
| 文件 | `pridict2_supplement.xlsx` sheet `7` 首行 |
| 列 | `K562_edited_percentage_reporter=2.230256` vs `K562_edited_percentage_endogenous=13.694565`；`chr21:14762784` hg38 |
| 另有预测列 | `PRIDICT2_0_editing_Score_deep_HEK=45.911586`（**预测**，见第 4 类） |
| 不得看成什么 | 一个终点；也不把基因组坐标自动当成 TRIP 整合或 sensor 整合 |

---

## 2. 同名字段不同上下文

### 2.1 PRIDICT2：物理 reporter 窗 vs 训练输入窗

同一 `barcode=CGGTGCAT`（`Name=singlebpreplacement_0`；spacer/PBS/RTT 跨文件一致；HEK 标签 52.0769，差仅导出精度）：

| 列 / 表 | 原值（99 nt） |
|---|---|
| 正式补表 `wide_initial_target`（物理 reporter） | `CACCGTGGCCCCAGTTAGCCACTGGCAACTGGGGCCTGAGGGCAGCGAGCCAGCTGCCCTGCTCAGAAAAAAAATTCTAGTTGGTTTAACGCGTAACTA` |
| 正式补表 `wide_initial_train` | `CTCTTTGGCCCCAGTTAGCCACTGGCAACTGGGGCCTGAGGGCAGCGAGCCAGCTGCCCTGCTCAGAGGCACTGCAGAGCAGAGACCTAACTCTGGTGC` |
| 另存 Diverse `wide_initial_target` | 与上一行 **完全相同** |

`pridict2_predict.py` L83–86：`process_init_mut_seqs(..., 'wide_initial_target', 'wide_mutated_target')`。  
**模型将看到：** 被传入那张表里名叫 `wide_initial_target` 的字符串。  
**不得看成：** 另一张表的同名列；也不得用相关更高的那一列回写合同。  
全表事实：22,956 对 barcode 上同名 `wide_initial_target` **全部不同**（`pridict2_version_comparison.csv`）。  
底层 tensor：`wsize` 默认 20、上限 150 bp（`pridict2_dataset.py` L220–246），99 nt 不是全体硬限制。  
**R0 尚未跑官方函数：发布权重实际拟合物理窗还是 train 窗 → 交回隔离。** 接口能跑 ≠ 科学兼容。

spacer=`GCCAGTTAGCCACTGGCAAC`（20 nt，额外 G）vs `protospacerlocation_only_initial=[10,29]`（19 nt）。字面长度拒绝会误伤完整记录。

### 2.2 同 `Name` 不同物理窗（不得按名称 top-k）

`deletion_0`：

- barcode `ACGCCGCG` 窗以 `GGCGTTTACAAGTGGGTA...` 起  
- barcode `CCTCCAAA` 窗以 `GGAGGTTACAAGTGGGTA...` 起  

正式表完整 WT/产物窗对 29,767 条均唯一，`n_groups_ge2=0`（`panel_counts.csv`）。同名编辑不同 reporter **不能**按名称组 B1。

### 2.3 TP53 PBS/RTT 展示方向 vs 5'-to-3' RNA

**peg_0** `PAM_strand=+`：

- `PBS=AGACTCGTCGCGAGT`  
- `RTT=ACCACCCCCGTCACGGAGTGTTGGAGGCAG`  
- `PBS_RTT_5to3=GACGGAGGTTGTGAGGCACTGCCCCCACCATGAGCGCTGCTCAGA`  
- 核回：`reverse(RTT)+reverse(PBS) == PBS_RTT_5to3`（本步对真实行复算为 True）  
- `RTT+PBS` 与 `PBS+RTT` 均 **False**

**peg_2** `PAM_strand=-`：`PBS_RTT_5to3 == RTT+PBS`（不反转）。

DeepPrime 原生：`rtpbs = rtt + pbs`，且 `reverse_complement(pbs)==target[21-len(pbs):21]`（`genet_PrimeEditor.py` L294, L299）。  
**模型将看到：** 恢复后的 5'-to-3' PBS/RTT。  
**不得看成：** 展示列直接拼接。审计：仅拼接原字符串错过 14,810 行（52.48%）。  
**禁止**把故意反转登记为科学参照（S01 弱错误输入）。adapter 不重新猜测方向。

---

## 3. 同名「效率」不同量

### 3.1 MinsePIE 相对丰度

| 项 | 值 |
|---|---|
| 文件 | `minsepie_screendata.csv` `name=Gly4` `axis_name=FANCF HEK293T` |
| `percIns` | `1.8754581841027285`（与 `minsepie_results.tsv` 同行一致） |
| 本步按 `axis_name` 重算 z | mean=`0.49876` std=`0.42591` → z≈`3.232`（对应 `dataprep.py` L578–583 的标签标准化，**不是**查询集 z） |
| 输入列 | `insertion=GGG`；`spacer=ggaatcccttctgcagcacc`；`PBS=TCCCTTCTGCAGC`；`HA` 存在 |
| 模型将看到 | `percIns_z` 监督 / 相对预测（`minsepie_modelling.py` `y_train = ... percIns_z`） |
| 不得看成 | B2 单候选精准产物比例；纯度；功能筛选。仿射变换不改变分母。当前非空 percIns 对 B2 **资格为零** |

缩放历史：Set2 乘数 CLYBL `1.593419`、EMX1 `1.804225` 等（`minsepie_batch_scaling.csv`）；用当前共同设计均值 **不能**重现作者拟合。不得把重复算术均值覆盖发布 `percIns`。

默认 `mmr=0` **不得**用来填未知修复背景。

### 3.2 TP53 单候选精准产物比例（D16）

`p53_D16_R1_unfiltered.csv` `peg_2`：aligned=`1431`，WT=`1216`，correct=`23`，byproduct=`192`，`corr_perc=1.607268`。  
合同候选：分子=precise expected，分母=aligned amplicon（审计核回 `aligned=WT+correct+byproduct`）。  
**不得看成：** 纯度 `23/(23+192)`；也不得看成 Nutlin 功能筛选（功能目录未在 58 文件缓存内）。

### 3.3 设计分 PEGG_score

`p53_design.csv` `peg_0` `PEGG_score=3.72`。S03：设计分 ≠ 编辑。任何模型都不得把它当测量标签。

### 3.4 DeepPrime 处理后效率

Feat8 `No.=1` `Fold=Test` `Measured_PE_efficiency=9.89010989`，`WT74_On` 长 74，`type_del=1` `Edit_len=1`。  
**本步只读首行，未复制 Feat8。**  
这是作者筛选/校正后效率，**不得**与 D16 `corr_perc` 仅因都是百分数而共同 MAE。PRIDICT2 Model B 使用全部 288,793 行含该 Test 类记录 → **不是** PRIDICT2 新监督、不是共同未见。

---

## 4. 原生分数 vs 展示派生

### 4.1 DeepPrime 连续头 vs 变换

`genet_PrimeEditor.py` L439–442：集成平均后 `preds = np.exp(preds) - 1`。  
论文 softplus 是**另一入口**。S03：`dp_mean≈2.722` / `dp_std≈4.410` 为标签侧缩放，与特征 mean/std 分列。  
列名：训练 `mean.csv` 用 `PBSlen`/`Tm2new`；GenET `mean_231124.csv` 用 `PBS_len`/`Tm3_RTT_cTarget_replaced`。用错文件会错位，相关仍可能看起来高。

### 4.2 零读深文件里的 0 与 100

`p53_D16_R1_unfiltered.csv` / `backsub.csv` `peg_0`：aligned=`0`，`corr_perc=0.0`，`WT_perc_backsub=100.0`。  
**模型/评分器不得看成实测零编辑或全野生型。** 状态=未测/失败覆盖。R1 零深度 5,934 条（`tp53_replicate_qc.csv`）。

`peg_1` aligned=`2` 仍远低于 ≥100 规则；`corr_perc=0` 伴 `byproduct=2`。低深度 ≠ 实测零。

### 4.3 同输入张量、不同测量值（Test 列不是序列未见）

`deepprime_test_overlap_examples.csv`：`DP_A549_PE2max` `No_test=1506` `No_train=11`，`y_test=0.143102799` `y_train=0.24666902`，匹配键=WT74/edited74/PBS/RTT 几何。  
**模型将看到同一 24 维+74 nt 张量。** 不得把不同 `No.` 当成新候选，也不得因 `Fold=Test` 宣称序列未见。输入等价类保留各自身份，**不删候选**。

### 4.4 预测列 vs 实测列（sheet 7）

同行：`PRIDICT2_0_editing_Score_deep_HEK=45.911586` vs reporter `22.440268` vs 内源 `3.878674`。  
预测列不得填补缺失测量（S03 硬默认）。百分位必须绑作者参考文件，不得在 PE Arena 测试集重定义。

### 4.5 PRIDICT2 三输出维

S03 keys-only：`decoder_HEK.pkl` `W_mu (3,72)`，与 PRIDICT v1 `decoder.pkl` 形状相同。  
**不得**因形状匹配写成 v1 的 intended/unintended/unedited。未跑官方函数前，三维科学身份 **隔离**。

---

## 5. 打开状态

| 来源 | 状态 |
|---|---|
| TP53 设计/D16/sensor 汇总、MinsePIE screendata/results、Feat8 首行、DeepPrime overlap CSV、PRIDICT2 xlsx 代表单元格 | 已打开 |
| Easy-Prime rawX/topX 文件 | **blocked**（仅 README 快照：四组件行 ≠ 四候选） |
| PrimeNet `dataset.csv` | **blocked**（S03：processed 表未复制；pth 损坏） |
| ePRIDICT 轨道 / OptiPrime weights / MinsePIE `.sav` / OPED 权重 | **blocked**（未取回） |
| TFM 执行包 | **blocked**（公开 unavailable；研究内 unknown） |
| DeepPrime6/7 权重 | **blocked**（未下载） |
| 官方函数可重复输出 | **blocked**（S03：无一变体升到该层） |
