# S08 草稿 A（数据侧：划分、暴露、预算、指标规则与审计分母）

**步骤：** S08｜冻结划分、暴露、预算、指标和审计分母  
**角色：** Agent A（数据侧）  
**日期：** 2026-09-26  
**状态：** 提案／未验证。本步是**开发期协议登记**，不是 S13 封存，不是已封正式查询。全量构建若发现真实身份冲突，必须修订开发版本后再冻结。  
**协议占位：** `protocol_id=PROT.S08.draft`（提案）。`benchmark_id` 仍占位 `BM.S05.draft`，不是已封数据包。`panel_id=unassigned`（面板成员是 S10）。`task_eligible` 一律 false。

本目录只含**新建**文件。未改写 S01–S07、四份指南、架构图、可行性审计、baselines、其他成员 `workspace/`。未读、未引用目录名含「v1.0」的旧版存档。未 git commit。未复制 Feat8／FASTQ／`.pt`／`.pkl`／`.sav`。未下载 SRA。未物化 parquet 七表。未数值拟合。全部 `fit_executed=false`。未写出拟合出的 `b` 或乘数。MinsePIE 拟合成员未找回，不冻乘数。

书面合同优于架构图勾选。对应总体技术路线 S08（S09 只作边界）与第一层指南 S08.1–S08.5。本步冻结的是**规则**：依赖边、禁止跨集合关系、训练／开发／支持／查询角色、支持预算、`H_m`／`N_m`／`Q_m` 的数据含义、候选池与审计分母。不是 S09 物化，不是 S10 面板成员，不是 S13 封存。

C1 decision 只能是 **提案** 或 **未验证**。科学任务仍用 `S01.ST.*`。`S05.TS.*` 只是 `task_spec_id`。T01–T15 不是 `task_id`。

## 读了什么（只读路径，见 `snapshots/README.md`）

- `技术路线与执行步骤.md` 的 S08；S09 只读边界（七表／物化／数据侧验收），本步不执行。  
- `第一层数据与特征工程执行指南.md` 的 S08.1–S08.5 全文。  
- `S05_任务CO与任务合同/README.md` 与 `task_contracts.yaml` 的任务 ID。  
- `S06_来源任务资格与基准成立审计/README.md`（资格词不得升格）。  
- `S07_协调规则特征与桥接设计/README.md`、`compatibility_graph.yaml` 头部与关系计数、`bridge_design.md` 要点、`e2_conditions.yaml` 要点。  
- `可行性审计/可比性与独立评测可行性审计.md` 第 6 节：只作暴露约束，不是已验收 N。

第二层／第三层 S08 只用于核对不互相否定的边界用语（赛道、支持用途、指标数学已有草案），**不**据此另立一套数据合同，也不把第三层公式写成已验收分数。

## 没做什么

- 不物化 `task_manifest`／`split_manifest`／`support_manifest` 等七表。  
- 不跑全库划分，不跑 DataSAIL／GroupKFold。  
- 不拟合桥接、校准 `b`、乘数、`percIns_z`、ComBat、全局 z-score。  
- 不指定面板成员，不报告实际可评覆盖百分比。  
- 不把 S06「可直接纳入」写成已验收基准或 `task_eligible=true`。  
- 不把普查数字写成已验收 N。  
- 不宣称原生已复现、模型可比较、共同未见总榜已成立。  
- 不写 S08 根级正式文件，不写 `_drafts/B/`。

## 交付

| 文件 | 内容 |
|---|---|
| `dependency_edges.yaml` | 边类型、证据等级、隔离要求、事实边与协议选取的禁止跨集合边 |
| `依赖边与隔离规则.md` | 依赖语义、禁止传递闭包、工具辅助规则 |
| `split_protocol.yaml` | 角色、暴露轴、跨任务隔离、R0、拟合协议（未执行） |
| `划分角色.md` | 训练／开发／支持／最终查询的文字合同 |
| `set_definitions.yaml` | `H_m`／`N_m`／`Q_m`、B-method／B-feature、`U_m`／`R_m`／`S_m` 规则 |
| `support_budget.yaml` | 四类支持关系、`support_manifest` 字段合同、开发网格 |
| `支持预算.md` | 支持计量与用途账 |
| `audit_denominators.md` | 分层计数；普查数字不是已验收 N |
| `数据侧创新审计草案.md` | C1；decision 仅提案／未验证 |
| `snapshots/README.md` | 只读路径引用，不复制大文件 |

## 硬默认（违反即失败）

- C1 decision 只能「提案」或「未验证」。禁止支持／部分支持／不支持。  
- `scientific_task_id` 只用 `S01.ST.*`。`S05.TS.*` 只是 `task_spec_id`。T01–T15 不是 `task_id`。  
- `task_eligible` 不得为 true。可直接纳入 ≠ 已验收基准 ≠ 主分析已开放。见到 TP53 多候选组 ≠ B1 已成立。  
- `benchmark_id` 仍不是已封数据包；`protocol_id=PROT.S08.draft` 状态为提案。`panel_id=unassigned`。  
- 暴露轴只用 `seen`／`verified_unseen`／`unknown`。作者 Test、Fold、第三方数据名不自动产生 `verified_unseen`。不得靠随机重划洗掉历史暴露。  
- PRIDICT2.0 已用 DeepPrime ClinVar（含原 Test）：对要求未见训练来源的共同 B2，直接排除。  
- Diverse 是 PRIDICT2 原生训练／调参来源。逐 fold 留出分数只用于 R0；五折平均不是整体折外预测。  
- 两个 Small 子表各有 11 条 Test 与非 Test 共享核心序列输入。主表 28883 条 Test 精确关系无重合仍不证明近缘位点与全部训练阶段未见。  
- TP53–ClinVar 2 个、Diverse–HEK293T–ClinVar 1 个、两 Small 共享 3914 个 spacer／PBS／RTT 键：线索，不是「其余未见」。`n_strictly_unseen` 多为 `unknown`。  
- MinsePIE 27362 或 40436 行不等于冻结训练规模或未见规模。percIns 只挂 INS。results 与 screendata 行数禁止相加。拟合成员未找回则不冻乘数。  
- 同一测量及其重新定量、同一候选的重复，不能作为彼此独立的训练与查询证据。D16 backsub 不是新实验，不升格 B1。  
- 共享短 PBS、通用 scaffold 或空 `target_locus_id` 不形成位点边；未知值不能聚成一组。  
- HEK 与 K562：测量互换分别评价；允许带背景堆叠为不同 observation；不得校正掉细胞，也不得说成禁止出现在同一带背景表。  
- sheet7 比值可确定重建 ≠ reporter 与内源已等价。Feat8、D16、Diverse 百分数分别评价，禁止共同 MAE。  
- `AMB.DP.ZERO` ≠ `BLK.TP53.ZERO`。启发式 74 nt ≠ DeepPrime WT74；禁止 hg38 补侧翼；该入口 `required_missing`，不是数据缺失。  
- PBS=13；Herger HAP1 ≠ 原代 T。Easy-Prime 四行组件 ≠ 四个候选。TP53 单基因。PE3 是背景；ngRNA 是 B7。  
- 四个可行性审计研究族不是四个独立测试来源，也不是全部领域。Track A/B ≠ B1–B7 ≠ B-data/B-method/B-feature。  
- 公共 Tm 不得替换 DeepPrime 原生 Tm。同终点校准 ≠ 测量桥接。严格单调变换不提高组内排序。  
- 禁止 `batch_corrected: true`。禁止用 ComBat 或全局 z-score 当尺度证明。  
- DataSAIL／GroupKFold 只是辅助；本步不跑全库划分。  
- 从完整目标数据学习的变换禁止藏在「确定性清洗」名下。  
- 工程试跑 ≠ 正式模型母集。个人克隆 `workspace/wangheyi/external` 是 `personal_clone_inspected_not_frozen`。  
- TFM：ordinary unpublished；公开包 public_unavailable；研究内 unknown；U01–U12 仍 unknown。未知是否读取不得写成 `ignored_by_model`。不因缺席退出分母。  
- 不报告实际可评覆盖百分比。零分母记不适用；未知分母记未核定，不填 0 或 100%。  
- 接口匹配 ≠ 科学兼容。键名对上 ≠ 原生复现。  
- 开发网格 0／4／8／16／32 个支持位点只是开发考察，不是领域充分样本量。本步不填一个假的「充分」数字。

## 下一步不是本目录的事

S09 才按本协议物化成员与七表。S10 才指定面板成员。S13 才封存正式查询。发现身份冲突时修订 **PROT.S08.draft** 开发版本，而不是把本草稿写成已经封存。
