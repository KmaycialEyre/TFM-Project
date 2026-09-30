# 来源×任务资格（S06 正式）

- 日期：**2026-09-26**。Agent C 整合。  
- **decision：提案 / 未验证。** 不得写成「支持」。  
- **第一层 `match_state` 听 A。** 机器可读：`source_task_eligibility.yaml`、`source_task_eligibility.csv`。草稿真源：`_drafts/A/source_task_eligibility.yaml`（路径引用，未改写）。  
- 第二层交叉引用只作对照，**不改 `match_state`**，禁止压成一个 `usable`。  
- `compatibility_view_id` 一律 `unassigned_until_S07`。本步不建兼容图，不桥接拟合。  
- **可直接纳入 ≠ 基准已验收**，也不是已开放主分析，更不是 `task_eligible=true`。它只表示该任务所需事实与原生终点已有证据支持，仍留给 S08–S09 生成实际资格与划分。  
- `scientific_task_id` 只用 `S01.ST.*`。`S05.TS.*` 不是科学问题号。T01–T15 不是本表主键。  
- 四个审计研究族 ≠ 四个独立测试来源。可行性审计行数／组数、S04 普查计数都不是已验收 N。  
- adapter 未写、模型窗口未接通 **不得** 回写为数据缺失。  
- 未读 v1.0。未改写 S01–S05 与 `_drafts/`。未物化七表。未冻结 k／δ／划分／面板。未复制 Feat8／FASTQ／权重。未下载 SRA。未 git commit。

## 0. 匹配规则与两层词表

按第一层 S06.1 固定优先级审查，未满足时保留全部已知原因，但只取第一项闭合数量账目：

| 优先级 | `requirement_id` | 问什么 |
|---|---|---|
| 1 | `REQ.R1.OBJECT_MEASUREMENT` | 对象／测量是否明确，是否与任务同一终点 |
| 2 | `REQ.R2.NECESSARY_FACTS` | 任务必需事实能否恢复（含缺文件、未认证配对、未找回缩放成员） |
| 3 | `REQ.R3.LABEL_COMPARISON` | 标签与比较关系是否成立 |
| 4 | `REQ.R4.QUALIFIED_UNITS` | 是否有足够合格设计／候选组 |
| 5 | `REQ.R5.INDEPENDENCE` | 分布及独立性是否有相应证据 |

`可直接纳入` 行的 `primary_blocker=none_eligibility_is_not_acceptance`。

| 层 | 词 | 权威 | 本文件 |
|---|---|---|---|
| 第一层 | 可直接纳入／需确定性恢复／需桥接或补件／当前不合格 | **A** | 本表 114 行 |
| 第二层 | 直接可用／可确定性恢复／待补证据／当前不合格 | **B** | 见 `static_input_supervision.yaml`；本表仅 `layer2_xref_record_ids` |
| 第三层 | 可开发／待补证据／当前不成立 | B 主张分列；TP53 B1 正式听 A | `可开发待补不成立.md` |

正式包 **114** 行（多对多，不是每篇论文一行）：

| match_state | 条数 |
|---|---:|
| 可直接纳入 | 14 |
| 需确定性恢复 | 13 |
| 需桥接或补件 | 37 |
| 当前不合格 | 50 |

## 1. 必须保留的并置（不得偷偷升降级）

### 1.1 TP53 D16 × B2：科学可开发 ≠ DeepPrime 能编码

| 层 | 行／记录 | 状态 | 要点 |
|---|---|---|---|
| 第一层 | `EL.TP.D16U.B2` | **可直接纳入** | 来源内计数与 `corr_perc` 合同已有证据。零对齐＝定义未知，不进真值池。与 B1 分开。 |
| 第二层 | `R.HL.TP53.DP.B2`（GuideRNA）／`R.HL.TP53.DP.FT` | **当前不合格** | 74 nt `required_missing`。60 nt＝`ignored_by_model`。禁止 hg38。`adapter_gap=false`：这是入口缺必需，**不是数据缺失**。 |
| 第二层 | `R.TP53.B2.OPTIPRIME` 等非 DeepPrime 序列头 | **可确定性恢复** | 权重未取是工程缺口。可作新监督 ≠ 已见认证。 |

### 1.2 TP53 × B1：只到需确定性恢复

组键 = `(WT_sensor, CorrectEdit_sensor)` × A549 × D16 未加 Nutlin × `EC.TP53.D16.unfiltered_counts.v0`。S05 在该定义下见到多候选组（独立观察：设计键 3740；aligned>0 的组 3054）。**见到多候选组 ≠ B1 基准已成立，也不是已验收 N，也不是已开放主分析。**

| 行 | 任务 | match_state | 为什么 |
|---|---|---|---|
| `EL.TP.D16U.B1` | B1 | **需确定性恢复** | 可开发候选版本。正式开放前还缺逐组构建／终点核验、重叠位点、暴露账、读深分母冻结。12445 是敏感性观察，不是已验收筛选分母。单基因不支持全基因组代表性。零对齐行不得进真值池。 |
| `EL.TP.D16B.B1` / `B2` | B1／B2 | **需确定性恢复** | backsub 是 `requant_copy`，可分别成组，不可与 unfiltered 混组。 |
| `EL.TP.DES.B2` | B2 | **当前不合格** | `PEGG_score` 不是测量。 |
| `EL.TP.PLA.B2` | B2 | **当前不合格** | 质粒组成不是细胞效率。 |

第二层：DeepPrime 对 TP53 B1 **当前不合格**（同 74 nt）。SimpleFixed 随机／散列 **待补证据**；几何 **可确定性恢复**。第三层「组键可审查＝可开发」**不得**回写成第一层可直接纳入。

### 1.3 ClinVar／Feat8：来源内可纳入 ≠ PRIDICT2 新监督

| 行 | 主张 | match_state | 第二层对照 |
|---|---|---|---|
| `EL.DP.CV.B2.SOURCE` | 来源内、本 EC 的处理后效率 | **可直接纳入**（仍不是已验收 N） | ClinVar×DeepPrime **直接可用** + `adapter_gap=true` |
| `EL.DP.CV.B2.P2UNSEEN` | 当作 PRIDICT2 新监督或共同未见 | **当前不合格**。S03 R015 复用边永久不是共同未见 | 同：当前不合格，`adapter_gap=false` |
| `EL.DP.CV.R0` | Feat8 作 R0／合法学习来源候选 | **可直接纳入** 工程身份；不是独立科学测试 | R0 **待补证据**（官方函数 blocked） |
| Small 293T／A549 × B2／B3 | 同研究分层与细胞轴 | **可直接纳入**；不增加独立来源 | 沿用 ClinVar／Small 入口合同 |
| FineTune | 跨条件已覆盖 | **需桥接或补件**（缺 run 映射） | **待补证据** |

Feat8 的 0 ≠ D16 零对齐。物理窗 vs 训练窗分列。74 nt ≠ DeepPrime WT74。

### 1.4 Diverse：B1 当前不合格；B2／B3 可开发（B3＝轴可登记）

保守完整 99 nt 窗独立观察 `n_groups_ge2=0`。该窗 B1 **当前不合格**。不得放宽侧翼凑组。这不是缺下载，也不是工程缺口。

| 行 | 任务 | match_state | 是否依赖 B1 组池 | 第二层要点 |
|---|---|---|---|---|
| `EL.P2.DIV.B1` | B1 | **当前不合格** | 就是该窗本身；指标与随机闭式均无定义 | 当前不合格；`adapter_gap=false` |
| `EL.P2.DIV.B2` | B2 | **可直接纳入** | **不依赖**。单 barcode 来源内预测；HEK 空＝未测 | PRIDICT2 **直接可用** + 工程未接通；DeepPrime 99≠74 **当前不合格** |
| `EL.P2.DIV.B3` | B3 | **可直接纳入** | **不依赖**。同一 barcode 的 HEK／K562 是轴，不是两个终点 | **轴可登记，不是净效应已证明**，不是两个独立来源 |
| `EL.P2.DIV.R0` | R0 | **需确定性恢复** | 物理窗与训练窗已分列；拟合哪一窗 unknown | 待补证据；官方函数 blocked 是工程问题 |

### 1.5 MinsePIE：只挂 INS；禁止相加与仿射

| 行 | 任务 | match_state | 裁定 |
|---|---|---|---|
| `EL.MP.RES.B1` / `EL.MP.RES.B2` | B1／B2 | **当前不合格** | percIns 相对丰度 ≠ 固定产物选优或绝对效率。INS 可单独审查。仿射禁止。 |
| `EL.MP.RES.INS.NATIVE` | INS | **可直接纳入** | 仅原生相对标签。组键 `name×insertion×experiment` 可定义。同名 Gly4 可对应不同产物。 |
| `EL.MP.RES.INS.STD` | INS | **需桥接或补件** | 缩放成员未找回，标准化标签 **不得** 标成可直接纳入。 |
| screendata 对应两行 | INS | 同上 | 与 results 同族不同视图，**禁止行数相加** |

第二层：原生 INS 对 MinsePIE 头 **直接可用** + `.sav` 工程缺口；标准化 **待补证据**。

## 2. 可直接纳入 14 行（仍不是已验收 N）

`EL.P2.DIV.B2`、`EL.P2.DIV.B3`、`EL.P2.S7.B2`、`EL.P2.S7.B3`、`EL.DP.CV.B2.SOURCE`、`EL.DP.CV.R0`、`EL.DP.S293.B2`、`EL.DP.S293.B3`、`EL.DP.SA549.B2`、`EL.DP.SA549.B3`、`EL.TP.D16U.B2`、`EL.TP.PLA.R0`、`EL.MP.RES.INS.NATIVE`、`EL.MP.SCR.INS.NATIVE`。

其中 `EL.TP.PLA.R0` 只是质粒背景／工程核验，不是细胞效率重放真值。`EL.DP.CV.R0` 只是工程身份。

## 3. 需确定性恢复 13 行（含 TP53 B1 候选版本）

`EL.P2.DIV.R0`、`EL.P2.S7.R0`、`EL.DP.S293.R0`、`EL.DP.SA549.R0`、`EL.TP.DES.B1`、`EL.TP.D16U.B1`、`EL.TP.D16U.B6P`、`EL.TP.D16U.R0`、`EL.TP.D16B.B1`、`EL.TP.D16B.B2`、`EL.MP.RES.B3`、`EL.MP.RES.R0`、`EL.MP.SCR.B3`。

**不得**把其中任何一行写成可直接纳入或已开放主分析。

## 4. 已取四族：其余子实验（摘要）

完整字段见 YAML／CSV。此处只写裁定，不把库存行数写成已验收 N。

| 子实验 | 相关任务首要裁定 |
|---|---|
| PRIDICT2 sheet7 | B2／B3 **可直接纳入**（内源与 reporter 分列）；B5 **需桥接或补件**（配对未认证）；B1 **当前不合格** |
| PRIDICT2 sheet12 | B2 **当前不合格**（禁止 EC）；B5 **需桥接或补件**（完整 LUT 未认证） |
| PRIDICT2 sheet8 | 全部 PE 任务 **当前不合格**（非 PE） |
| PRIDICT2 体内专表 | B5 **需桥接或补件**（缺文件） |
| TP53 D3 | B2／B5 **需桥接或补件**（未重定量） |
| TP53 8 行名称配对 | B5 **当前不合格**（无 `peg_id`） |
| TP53 Nutlin | FUNC／SCREEN **需桥接或补件**；B1／B2 **当前不合格** |
| TP53 B6 纯度 | **需确定性恢复**（三类计数可重建；不建主任务） |
| 四族 B6 脱靶／B7 ngRNA／FUNC／SCREEN／CELL（已取 HT 表） | **当前不合格**（无对应真值） |

## 5. P0 缺文件与设计库

缺文件写 **需桥接或补件** 或 **当前不合格**，并写 `repair_action`。不发明观测。

| 来源 | 覆盖任务 | match_state |
|---|---|---|
| Herger | FUNC／SCREEN 等 | **需桥接或补件**；当作原代 T 则 **当前不合格**（HAP1 ≠ 原代 T） |
| PE7 | FUNC／CELL／B3 | **需桥接或补件**。GSE253424 ≠ pegRNA HT |
| CFTR | FUNC／B2／B5 | **需桥接或补件**。DNA ≠ 功能 |
| UtPE | CELL | **需桥接或补件**。愈伤 ≠ T0 ≠ 读段 |
| Ferreira | B3 | **需桥接或补件**。不得与 Chen 并库 |
| LargeDel | B6 两卡 | **需桥接或补件**。PE 条件未抽出 |
| PrimeVar／OPED／NYGenome／ClinVar 目录 | 离线真值 | **当前不合格**。设计库不进离线真值 |
| 同上 R0 入口 | R0 | **需桥接或补件**（无冻结导出） |
| Easy-Prime rawX | B7／R0 | **需桥接或补件**。四行 ≠ 四候选 |
| OptiPrime | B2 缺文件 | **需桥接或补件**；任意 PBS 的 B7 **当前不合格**（PBS=13） |
| 其余已登记未取族 | 见 `EL.UF.*` | 一行「缺文件→需补件或当前不合格」 |
| BE-dataHIVE／CHANGE-seq／PE-Db | PE 真值 | **当前不合格** |

S02 接入优先级只作来源清单，不把优先级当资格。

## 6. 刻意不写成可直接纳入的项

- TP53 B1（含 unfiltered 与 backsub）：只给候选版本的 `需确定性恢复`  
- Diverse 保守完整窗口 B1  
- MinsePIE percIns 的 B1 与 B2；MinsePIE 标准化／缩放标签  
- ClinVar 作为 PRIDICT2 新监督或共同未见  
- 设计库、sheet8 非 PE、质粒组成、PEGG_score、Nutlin→B1／B2  
- 零对齐行当作实测零；Feat8 0 当作 D16 零对齐  
- FUNC／SCREEN／CELL 在缺文件时  
- 任何「四族＝四个独立测试来源」或全基因组代表性主张  
- 原生已复现、模型可比较、已验收 N、已开放主分析  

## 7. 本步不做

S07 兼容图或桥接拟合；S08–S10 冻结 k／δ／划分／面板；七表物化；报告实际可评覆盖；宣称原生已复现或模型可比较。
