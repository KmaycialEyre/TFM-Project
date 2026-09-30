# 兼容图（S07 正式）

- 日期：**2026-09-26**。Agent C 整合。  
- **兼容关系听 A。** 机读：`compatibility_graph.yaml`。草稿：`_drafts/A/compatibility_graph.yaml`／`.md`（路径引用，未改写）。边索引快照：`_drafts/A/snapshots/s07_a_edge_index_2026-09-26.tsv`（不复制源大表）。  
- 原生特征／校准边界听 B，**不替代本图**。  
- **decision：提案 / 未验证。** 不得写成「支持」。  
- 节点 = **测量合同 × 背景**。边的关系类型只允许三个词：**可确定对应**／**需要桥接**／**分别评价**。  
- 禁止一个全局 `batch_corrected=true`。相关高 ≠ 可互换测量。A–B、B–C 不自动证明 A–C。  
- S06「可直接纳入」≠ 已验收基准。本步不升格任务合格。普查计数不是已验收 N。审计 56／56／54 对只作风险索引。  
- **需要桥接 ≠ 已经桥接成功。** 本步 **未拟合** 任何桥接或校准参数。`fit_executed=false`。`compatibility_view_id = unassigned_until_S08`。

## 0. 图规则（可执行）

1. 相同终点、不同细胞：允许堆叠为带 `context_id` 的不同 `observation_id`；禁止合并为同一次观测；禁止把细胞差异「校正掉」。  
2. 缺少可识别连接：保留分层，不用更复杂模型掩盖缺口。  
3. Diverse 保守完整窗口 B1 **当前不合格**，不得靠桥接凑组。  
4. 局部尺度桥接只能挂 INS；percIns ≠ B1／B2。  
5. ComBat、全局 z-score 不作尺度一致的证明。  
6. `compatibility_view_id = unassigned_until_S08`。本步不冻结划分／面板。

### HEK↔K562（两句都保留）

A 判测量互换为**分别评价**，同时允许带背景堆叠为不同 observation。正式两句都保留：

1. **不得校正掉细胞差异**（不是测量误差，禁止当测量桥接拟合）。  
2. **不得说成禁止出现在同一带背景表**（允许不同 `observation_id` 带 `context_id` 堆叠）。

HEK–K562 条件迁移加上 K562 reporter–内源 **不** 证明 HEK Diverse ≡ sheet7 内源。B 的 `routing_only` 只选已有 HEK／K562 头，不是 ComBat。

### sheet7 与 backsub（并置）

- **sheet7：** 比值列可确定重建（`E.DET.P2.S7.RATIO`）≠ reporter 与内源已等价。需要桥接的是测量对应（`E.BRG.P2.S7.*.REP_ENDO`），本步未拟合。56／56／54 是风险索引，不是已验收 N。  
- **backsub：** 可确定对应（`E.DET.TP53.UNF_BACKSUB`）是同一测量的标签版本，不是新实验，也不升格 B1。

## 1. 必须覆盖的关系

| 边 | 关系类型 | 科学含义 | 本步是否拟合 |
|---|---|---|---|
| TP53 D16 unfiltered ↔ backsub | **可确定对应** | 同一测量的确定性重定量，不是新实验 | 否（无需拟合） |
| D16 ↔ 质粒对照 | **可确定对应**（减数）＋ **分别评价**（B2 标签） | 质粒是 backsub 公式项，不是细胞效率 | 否 |
| Diverse HEK ↔ K562 | **分别评价** | 条件迁移，不是测量误差；可带背景堆叠 | 否；禁止当测量桥接拟合 |
| Diverse 物理窗 ↔ 训练窗 | **分别评价** | 分列，不合并 | 否 |
| sheet7 reporter ↔ 内源（三细胞分边） | **需要桥接** | 同研究候选 ≠ 跨实验室校正已完成 | **未拟合**；配对未认证 |
| Feat8 ↔ D16 ↔ Diverse 百分数 | **分别评价** | 禁止共同 MAE | 否 |
| MinsePIE percIns ↔ 绝对效率 | **分别评价** | 相对丰度 ≠ 单 guide 绝对率 | 否 |
| MinsePIE 缩放实验之间 | **需要桥接** | 拟合成员缺 | **未拟合** |
| ClinVar ↔ PRIDICT2 监督 | **分别评价** | **复用边，不是桥接边**（R015） | 否 |

## 2. 节点摘要

测量×背景节点覆盖：TP53 D16 unfiltered／backsub／质粒／D3／名称级 8 行；Diverse HEK／K562／K562-MLH1dn／AdV／训练窗视图；sheet7 三细胞 × reporter／内源；TRIP（LUT 未认证）；sheet8 非 PE；Feat8 ClinVar；Small 293T／A549；MinsePIE results／screendata／Set1／Set2／HAP1／HAP1dMLH1。另有语义目标（绝对效率、原代 T、PRIDICT2 监督成员）、阻断构建（启发式 74 nt）与 PBS=13 设计空间节点。完整字段见 YAML。

## 3. 可确定对应（确定性，不依赖未知比例）

| edge_id | 转换 | 失败域 |
|---|---|---|
| `E.DET.TP53.UNF_BACKSUB` | `corr_perc_backsub = max(0, corr_perc − plasmid.corr_perc)` | 混组；把 backsub 当新湿实验；零对齐当实测零；升格 B1 |
| `E.DET.TP53.PLASMID_TERM` | 质粒 `corr_perc` 作减数；`scoring_only` | 把质粒写入细胞 B2 真值或预测输入 |
| `E.DET.TP53.COUNTS_CORRPERC` | `100 * correct / aligned`；三类计数恒等式 | 只改单位去「另一种分母」；aligned=0 填实测零 |
| `E.DET.P2.S7.RATIO` | 两列百分比 → `*_ratio` | 把比值当成 reporter≡内源 |
| `E.DET.P2.SPLITS_EQ_TRAINWIN` | splits 的 `wide_initial_target` ≡ sheet2 `wide_initial_train` | 按列名与物理窗合并 |

排序提醒：组内同一严格递增变换可保留排序；纯度与绝对比例因设计相关分母可能反向。相对标签不能直接当作 B1 的假设。

## 4. 需要桥接（有配对候选；拟合成员未冻；本步不拟合）

| edge_id | 变化因素（必须明确） | 原生参照 | 失败域 |
|---|---|---|---|
| `E.BRG.MP.SET1_SET2` | 文库批次／缩放处理，不是细胞净效应 | 原生 percIns | 改名为 B2；用当前交集冒充历史拟合集 |
| `E.BRG.MP.PERCINS_Z` | 按 `axis_name` 的标签标准化 | percIns | 查询集重算 z；与行数相加 |
| `E.BRG.P2.S7.*.REP_ENDO` | 测量体系 reporter vs 内源；**同细胞内** | 分列百分比 | 三细胞相加；声称跨实验室已校正；未认证配对当已验收 N |

指南／审计中的 56／56／54 **不是**已验收配对数。S08 冻结拟合／留出成员后，S09 才做独立 E2。同终点输出校准（第二层）**不能**替代这些边。

## 5. 分别评价（本步明确保持分层）

下列关系 **不得** 写入共同 MAE、共同绝对尺度或「已校正」：

- Feat8、D16、Diverse 三类百分数两两之间；  
- percIns vs 绝对效率；  
- ClinVar 当作 PRIDICT2 新监督／共同未见（复用，不是桥接）；  
- 物理窗 vs 训练窗；  
- 质粒组成 vs 细胞效率；  
- 两种「零」；  
- Diverse HEK vs K562／MLH1dn／AdV（条件迁移；可堆叠，不可校正掉）；  
- Small 293T vs A549（细胞×编辑器绑定）；  
- MinsePIE HAP1 vs HAP1dMLH1（真实 MMR，不是批次）；  
- results vs screendata 行数；  
- sheet7 vs Diverse（同论文不同测量）；同细胞名 K562／A549 跨体系；  
- D16 vs D3；名称级 8 行；TRIP LUT；sheet8 非 PE；PEGG_score；  
- Herger HAP1 vs 原代 T；启发式 74 nt vs WT74；PBS=13 vs 任意 PBS；  
- 指定四族跨实验室测量桥接（确认边 0）。

## 6. 硬限制（桥接救不了）

| 限制 | 图上处置 |
|---|---|
| Diverse 保守窗 B1 组=0 | 不开放该窗 B1；禁止放宽侧翼或用训练窗凑组 |
| percIns ≠ B1／B2 | 只挂 INS |
| ClinVar ≠ PRIDICT2 新监督 | 复用边保持分别评价 |
| TP53 单基因 | 不支持全基因组代表性 |
| 两种零分列 | 不得合并为实测零 |
| PBS=13 | 不得覆盖任意 PBS 优化 |
| HAP1 ≠ 原代 T | 分别评价 |
| 74 nt ≠ WT74 | 入口 `required_missing`，禁止 hg38 |

## 7. 目录计数（不是已验收 N）

目录计数（`_drafts/A/snapshots/emit_s07_a_graph.py` 复算，**不是**已验收 N）：节点 **35**；边 **38**（可确定对应 **5**、需要桥接 **5**、分别评价 **28**）。拟合执行数 = 0。

## 8. 本步不做

拟合桥接；跑 ComBat；全局 z-score；物化七表；冻结 k／δ／划分／面板；把 S06 可直接纳入写成任务合格；对全库计算特征；拟合校准 `b`；宣称原生已复现或模型可比较。
