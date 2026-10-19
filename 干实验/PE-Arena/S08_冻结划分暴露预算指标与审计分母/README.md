# S08 冻结划分、暴露、预算、指标与审计分母（正式交付）

**步骤：** S08｜冻结划分、暴露、预算、指标和审计分母  
**状态：** 提案／未验证。本步是**开发期协议登记**（提案），**不是** S13 封存，不是已封正式查询。全量构建若发现真实身份冲突，必须修订开发版本后再冻结。  
**整合：** Agent C 收束 `_drafts/A/`（划分、身份隔离、支持预算、审计分母）与 `_drafts/B/`（双赛道、暴露账、指标、覆盖政策、统计计划、TFM）。

- **数据侧划分与身份隔离听 A：** `dependency_edges.yaml`、`split_protocol.yaml`、`set_definitions.yaml`、`support_budget.yaml`、`审计分母.md`。A 的 **35** 条依赖边是「禁止跨集合的身份关系」，**不是** S07 兼容图的 **38** 条边。不要合并成一张「可用图」。  
- **模型赛道、逐阶段暴露、指标数学、覆盖政策、统计计划、TFM 听 B。** B 的暴露记录是族×阶段账（正式 YAML 复算 **153**），不要用 A 的边取代。  
- k 两边一致：报告 **[1, 3, 5]**；`N_g<k` 为不适用，禁止 `min(k,N_g)`。  
- `δ`／`practical_effect_margin`：**null**。多数／绝大多数数值阈值：**unset**。主张保持未验证。不要发明 80%。  
- `fit_executed` 全部 **false**。不写出拟合 `b` 或乘数。  
- `decision` 只能「提案」或「未验证」。  

`protocol_id=PROT.S08.draft`。`benchmark_id` 仍占位 `BM.S05.draft`。`panel_id=unassigned`。`task_eligible` 全部 false。`scientific_task_id` 仍为 `S01.ST.*`。`S05.TS.*` 只是 `task_spec_id`。T01–T15 不是 `task_id`。本步 `verified_unseen` 使用数为 **0**（听 B）。

本目录只含**新建**正式文件。`_drafts/` 一字不改。未读旧版存档。未 git commit。审计分母的正式文件名是 **`审计分母.md`**（对应草稿 `_drafts/A/audit_denominators.md`）。

## 1. 本步目的

对应总体／第一层／第二层／第三层执行指南的 S08 并集：写出禁止跨集合的身份边、训练／开发／支持／查询角色、支持预算字段合同、`H_m`／`N_m`／`Q_m` 与覆盖母集认定规则、双赛道变体、逐族逐阶段暴露、指标数学、统计计划与审计分母。本步登记**规则**，不物化成员，不拟合，不宣称任务合格或模型可比较。

- **总体：** 冻结协议与配置、暴露账目、划分规则、统计计划。  
- **第一层：** 依赖图与隔离、暴露轴、双赛道数据对照、支持预算、指标与分母规则。  
- **第二层：** 按实际拟合对象的赛道、身份／选择／预算、U 认定规则。  
- **第三层：** 依赖与暴露、赛道与预算、指标公式、比较面板与覆盖分母、配置模板。

书面合同优于架构图勾选。

## 2. 只读输入（本步不改写）

S08 只读取、不修改下列已存在材料：

- 总体技术路线的 S08；S09 只读边界（七表／物化／数据侧验收），本步不执行；  
- 第一层指南 S08.1–S08.5；第二层指南 S08.1–S08.2；第三层指南 S08.1–S08.5；  
- `S01_科学问题贡献与任务草案/`、`S02_数据来源与模型注册/`、`S03_原始证据与版本冻结/`、`S04_科学对象与测量含义/`、`S05_任务CO与任务合同/`、`S06_来源任务资格与基准成立审计/`、`S07_协调规则特征与桥接设计/`（只读承接，不改 S01–S07 文件）；  
- 可行性审计缓存与结果数字：只作**暴露约束与风险索引**，**不是**已验收基准；56／56／54 不是已验收配对数；  
- `_drafts/A/`、`_drafts/B/` 及其 `snapshots/`（正式文件用路径引用，不整目录复制）；  
- 个人克隆：模型侧只读引用，**不是** PE Arena 冻结仓。

未打开、未引用旧版存档。未 git commit。未复制 Feat8、FASTQ、`.pt`／`.pkl`／`.sav` 进本目录。未下载 SRA。未物化 parquet 七表。未数值拟合。未跑模型或 DataSAIL。

## 3. 交付清单（四份指南 S08 验收并集）

| 类 | 覆盖的指南验收 | 正式文件 | 权威 |
|---|---|---|---|
| 1. 依赖边与隔离 | 总体连接关系；第一层 S08.1；第三层 S08.1 禁止边 | `dependency_edges.yaml`、`依赖边与隔离规则.md` | A |
| 2. 划分角色 | 总体训练／开发／支持／查询；第一层 S08.3 | `split_protocol.yaml`、`划分角色.md` | A |
| 3. 集合定义 | 第一层 H_m／N_m／Q_m 与 B-method／B-feature | `set_definitions.yaml` | A |
| 4. 支持预算 | 总体／第一层 S08.4；第三层 S08.2 用途 | `support_budget.yaml`、`支持预算.md` | A |
| 5. 审计分母 | 总体覆盖母集；第一层 S08.5 分层计数 | `审计分母.md` | A |
| 6. 双赛道与变体 | 第二层 S08.1–S08.2；第三层 S08.2 | `dual_track.yaml`、`双赛道与变体.md` | B |
| 7. 暴露账 | 总体暴露账目；第一层 S08.2；第二层／第三层逐阶段 | `model_exposure.yaml`、`暴露账.md` | B |
| 8. 指标规范 | 总体主要指标；第一层 S08.5；第三层 S08.3 | `metric_spec.yaml`、`指标规范.md` | B |
| 9. 覆盖与失败政策 | 总体 U 规则；第二层 U；第三层 S08.4 | `coverage_rules.yaml`、`覆盖与失败政策.md` | B |
| 10. 统计计划 | 总体统计计划；第三层 S08.5 | `statistical_plan.yaml` | B |
| 11. 任务配置模板 | 第三层 S08.5 字段模板 | `task_config_template.yaml` | B |
| 12. TFM 普通模型登记 | 承接 S07；本步无新内部材料 | `TFM普通模型登记.md`、`tfm_registry.yaml` | B |
| 13. 创新审计 | 各层 S08 C1／C2 | `创新审计_S08.md` | A 的 C1 + B 的 C2 |
| 14. 步审计 | 各层 S08 C1／C2 机读 | `audits/S08_step_audit.yaml` | C 复算 |

本导航文件：`README.md`。

草稿 snapshots 路径引用（不复制）：`_drafts/A/snapshots/`、`_drafts/B/snapshots/`。

工程试跑名单（DeepPrime、PRIDICT2.0、简单固定参照）**不是**正式模型母集。

## 4. 草稿与正式文件关系

正式包选定一套文件名。`_drafts/` 仍保留为过程文件。正式包**不是**草稿 snapshots 的再打包。正式 YAML 从草稿复制后只加来源／整合字段（`bound_from`、`integrator`、`authority`、`schema_version: S08_formal`），**不改计数、状态词、禁止项**。

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/dependency_edges.yaml` + `依赖边与隔离规则.md` | 同名正式文件 | **身份隔离听 A**。C 只追加与 S07 38 边、B 153 条暴露账的并置，不改 35 条边 |
| `_drafts/A/split_protocol.yaml` + `划分角色.md` | 同名正式文件 | 听 A；赛道身份交叉引用 B，不另立赛道 |
| `_drafts/A/set_definitions.yaml` | 同名正式文件 | 听 A；U／R／S 数据含义 |
| `_drafts/A/support_budget.yaml` + `支持预算.md` | 同名正式文件 | 听 A；B4 不是第三条赛道 |
| `_drafts/A/audit_denominators.md` | **`审计分母.md`** | 听 A；正式名见本 README |
| `_drafts/A/数据侧创新审计草案.md` | `创新审计_S08.md` C1 | 与 C2 合并 |
| `_drafts/B/dual_track.yaml` + `双赛道与变体.md` | 同名正式文件 | **赛道听 B** |
| `_drafts/B/model_exposure.yaml` + `暴露账.md` | 同名正式文件 | **暴露账听 B**。verified_unseen 使用数 0 |
| `_drafts/B/metric_spec.yaml` + `指标规范.md` | 同名正式文件 | **指标数学听 B**。公式不改写 |
| `_drafts/B/coverage_rules.yaml` + `覆盖与失败政策.md` | 同名正式文件 | **覆盖政策听 B**。多数阈值 unset |
| `_drafts/B/statistical_plan.yaml` | 同名正式文件 | 听 B；δ=null；E4 只登记 |
| `_drafts/B/task_config_template.yaml` | 同名正式文件 | 听 B；`scientific_task_id=S01.ST.B1.exact_edit_candidate_selection`；模板 `benchmark_id: null` 与协议占位并置 |
| `_drafts/B/TFM登记_S08.md` | `TFM普通模型登记.md` + `tfm_registry.yaml` | 听 B；U01–U12 仍 unknown |
| `_drafts/B/模型侧创新审计草案.md` | `创新审计_S08.md` C2 | 与 C1 合并 |

根目录此前无提前落盘的同名正式件（仅 `_drafts/`）。本步不覆盖、不删除草稿。

## 5. 硬默认（S08 必须保持）

- **C1／C2 decision** 只能是 **提案** 或 **未验证**。禁止支持／部分支持／不支持。  
- 可直接纳入 ≠ 已验收基准 ≠ 主分析已开放 ≠ `task_eligible=true`。见到 TP53 多候选组 ≠ B1 已成立。  
- Diverse 保守完整窗口 B1 多候选组为 **0**，该窗选优指标与随机闭式都无定义，不得放宽侧翼凑组。  
- MinsePIE percIns 只挂 INS。不冻乘数。不仿射进绝对率。results 与 screendata 行数禁止相加。  
- ClinVar 不是 PRIDICT2 新监督，不是共同未见。不得重划洗掉。  
- 作者 Test／Fold 不自动产生 `verified_unseen`。本步 `verified_unseen` 使用数为 **0**（听 B）。  
- D16 backsub 是同一测量的标签版本，不是新实验，不升格 B1。  
- HEK↔K562：测量互换分别评价；允许带背景堆叠；不得校正掉细胞，也不得说成禁止同表。  
- sheet7 比值可确定重建 ≠ reporter≡内源。56／56／54 是风险索引。  
- Feat8／D16／Diverse 禁止共同 MAE。  
- 两种零分列：`AMB.DP.ZERO` ≠ `BLK.TP53.ZERO`。  
- 启发式 74 nt ≠ DeepPrime WT74；禁止 hg38 补侧翼。  
- PBS=13；Herger HAP1 ≠ 原代 T。Easy-Prime 四行组件 ≠ 四个候选。  
- TP53 单基因。PE3 是背景；ngRNA 是 B7。  
- Track A／B ≠ B1–B7 ≠ B-data／B-method／B-feature。  
- 公共 Tm 不得替换 DeepPrime 原生 Tm。同终点校准 ≠ 测量桥接。严格单调变换不提高组内排序。  
- 禁止 `batch_corrected: true`。ComBat／全局 z-score 不作尺度证明。  
- 普查计数不是已验收 N（12445 只是敏感性；3740／3054 不是已验收 N；259910／28883 是配方成员数不是权重已逐字节验证；27362／40436 不是训练规模）。  
- 工程试跑 ≠ 正式母集。不宣称原生已复现。  
- TFM ordinary unpublished；公开 `public_unavailable`；研究内 unknown；U01–U12 unknown。未知是否读取不得写成 `ignored_by_model`。  
- 零分母不适用；未知分母未核定；不填 0 或 100%。不报告已计算的 `C_task`／`C_end`。  
- 缺权重不得在报表里变成能力外。U 不以「平台已实现」或「权重已取得」定义。  
- 人工例子 2／5／20／40，k=2 选中 5 与 20：最佳所选 20，后悔 20 个百分点，随机期望 27.5，相对随机收益 −7.5。这只验证指标，不代表任何模型。  
- 开发网格 0／4／8／16／32 个支持位点不是领域充分样本量。  
- 四个可行性审计研究族不是四个独立测试来源，也不是全部领域。T01–T15 不是 `task_id`。  
- `k` 报告 [1, 3, 5]；`N_g<k` 不适用，禁止 `min(k,N_g)`。`δ`／`practical_effect_margin` 为 **null**。多数阈值 **unset**。  
- 接口匹配 ≠ 科学兼容。键名对上 ≠ 原生复现。个人克隆不是冻结仓。  
- 需要桥接 ≠ 已经桥接成功。本步不拟合。

## 6. 未决项与 A／B 并置差异

划分／身份隔离／支持字段／分层计数听 A；赛道／暴露账／指标／覆盖政策／统计计划／TFM 听 B。下列差异**没有悄悄删除或升降级**。A 与 B **没有**「对象互相否定」要消掉的条款。

1. **身份边 ≠ 兼容边 ≠ 暴露账。** A 的 35 条是禁止跨集合的身份关系（事实 30／协议选取 5；隔离选取 34／不升格未见 1）。S07 兼容图 38 条（可确定对应 5／需要桥接 5／分别评价 28；节点 35）只作只读对照。B 的暴露记录是族×阶段账（复算 144+9=153）。三套对象并列，不得合并成一张「可用图」。  
2. **verified_unseen。** A：作者 Test／Fold／精确无重合不自动产生确认未见；主表 28883 条 Test 精确无重合是事实，但 `isolation_selected=false`，本协议不选取为 `verified_unseen`。B：本步 verified_unseen 使用数为 **0**。两句都保留。计数听 B：0。  
3. **k 的表述。** A 写「开发候选 1／3／5」；B 写「报告 [1, 3, 5]」。两边一致：报告 [1, 3, 5]；`N_g<k` 不适用，禁止 `min(k,N_g)`。  
4. **`benchmark_id` 模板空值。** B 的 `task_config_template.yaml` 字段 `benchmark_id: null`（实例未填，正式跑前须解析；`track: A-native` 只是模板占位）。协议占位仍为 `BM.S05.draft`。两句都保留：模板空值 ≠ 没有协议占位；占位 ≠ 已封数据包。  
5. **PRIDICT2 名称。** A 数据侧来源叙述多用 `PRIDICT2.0`；B 模型族 ID 复用 S02 `PRIDICT2`。不是两个模型。  
6. **U_m 规则。** A `set_definitions.yaml`／`审计分母.md` 给数据含义与分层计数；B `coverage_rules.yaml` 给失败政策与主要原因优先级。认定规则互补。缺权重不得变成能力外（听 B）；U 在实现前判断（两边一致）。  
7. **支持用途与 B4。** A 四类支持关系是 `support_manifest` 字段合同，并写明 B4 不是第三条赛道、也不是 B-method。B 信息预算用途是赛道侧登记，并写明 B4 必须同时给出真实赛道。两句都保留。  
8. **多数阈值与 δ。** A：未设阈值且名单未物化时不报告实际比例。B：`majority_numeric_threshold: unset`，主张未验证；`practical_effect_margin: null`。不发明 80%。  
9. **暴露事实摘要 vs 族×阶段账。** A `split_protocol.yaml` 有 10 条 `registered_exposure_facts`（数据侧约束摘要）。B 有 153 条暴露记录。前者不是后者的编号子集。  
10. **HEK↔K562、sheet7、backsub。** 两边都保留：分别评价且允许带背景堆叠；比值重建 ≠ 已等价；backsub 不是新实验、不升格 B1。两句都不删。

## 7. 下一步 S09（本步不做）

S09 才按这些规则物化七表并做数据侧验收。需要拟合的变换只能在已物化的合法成员上执行。S10 才生成面板成员。S13 才在揭示正式结果前封存两轨。本步不报告实际可评覆盖。发现身份冲突时修订 **PROT.S08.draft** 开发版本，而不是把本包写成已经封存。

S08 不把「需要桥接」写成「已经桥接成功」。不把规则登记写成成员已物化。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付是否齐（第 3 节 14 类／建议文件） | 是 |
| 是否改了 `_drafts/A/`、`_drafts/B/`、S01–S07、四份指南、架构图、可行性审计、baselines、其他成员 workspace | **否** |
| 是否读取或引用旧版存档 | 否 |
| 是否把草稿 snapshots 整目录复制成新大包 | 否（路径引用） |
| 是否把 Feat8 或 `.pt/.pkl/.sav`／FASTQ 复制进 S08 | 否 |
| 是否下载 SRA 或物化 parquet 七表 | 否 |
| 是否数值拟合、跑模型或 DataSAIL | 否 |
| 是否把 35 条身份边与 S07 的 38 条兼容边合并成「可用图」 | 否 |
| 是否用 A 的边取代 B 的暴露账 | 否 |
| 是否把可直接纳入写成已验收基准／主分析已开放／`task_eligible=true` | 否 |
| 是否把普查组数或 56／56／54 写成已验收 N | 否 |
| 是否把 Diverse 0 组靠放宽侧翼或桥接凑成 B1 | 否 |
| 是否把 MinsePIE 改名为 B1／B2、仿射进绝对率或相加行数 | 否 |
| 是否把 ClinVar 写成 PRIDICT2 新监督或共同未见 | 否 |
| 是否把作者 Test／Fold 写成 verified_unseen | 否（使用数 0） |
| 是否把启发式 74 nt 写成 DeepPrime WT74 或用 hg38 补侧翼 | 否 |
| 是否把两种「零」混成一种 | 否 |
| 是否用公共 Tm 替换 DeepPrime 原生 Tm | 否 |
| 是否只保留 HEK 两句中的一句 | 否（两句都保留） |
| 是否把 sheet7 比值写成 reporter≡内源 | 否 |
| 是否把 backsub 写成新实验或升格 B1 | 否 |
| 是否把 TFM 未知读取写成 ignored_by_model | 否 |
| 是否宣称原生已复现／任务合格／模型可比较 | 否 |
| 是否冻结面板或物化七表 | 否 |
| 是否报告实际可评覆盖或已计算的 C_task／C_end | 否 |
| 是否把多数阈值写成某百分比（如 80%） | 否（unset） |
| 是否写出拟合 b 或乘数 | 否 |
| S08 `decision` 是否均未写成支持 | 是（仅「提案」或「未验证」） |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（写后复验） |
| `fit_executed` 是否全部 false | 是 |
| `task_eligible` 是否全部 false | 是 |
| TFM U01–U12 是否升格 | 否（仍 unknown） |
| 是否 git commit | 否 |
| `scientific_task_id` 是否仍为 `S01.ST.*` | 是 |
| `protocol_id` | `PROT.S08.draft` |
| `benchmark_id` | `BM.S05.draft` |
| `panel_id` | `unassigned` |

### 复算计数（提案，非正式验收）

| 对象 | 复算 | 权威 | 不是 |
|---|---:|---|---|
| 依赖边合计 | **35** | A | 不是 S07 兼容图 38 边，不是已验收 N |
| 其中 fact／protocol_selected | 30／5 | A | |
| 其中 isolation_selected true／false | 34／1 | A | 精确无重合不升格未见 |
| 明确非边 | 20 | A | |
| 边类型 | 7 | A | |
| 角色定义 | 9（主 4＋辅 5） | A | |
| 族×阶段暴露记录 | **144**（18×8） | B | 不是已验收 N |
| 其中 seen／unknown／verified_unseen | 16／128／0 | B | |
| 必写审计约束 | **9** | B | 约束，不是已验收 N |
| **暴露记录合计** | **153**（144+9） | B；本步 `yaml.safe_load` 复算 | 不是身份边 |
| 赛道 | 5 | B | 不是 B1–B7 |
| k | [1, 3, 5] | A 与 B 一致 | 禁止 min(k,N_g) |
| verified_unseen 使用数 | **0** | B | |
| majority_numeric_threshold | unset | B | 不发明 80% |
| practical_effect_margin | null | B | |
| fit_executed true | 0 | A 与 B | |
| Diverse 该窗 B1 组 | 0 | A 与 B | 指标无定义 |

更完整的逐条审计见 `audits/S08_step_audit.yaml`。
