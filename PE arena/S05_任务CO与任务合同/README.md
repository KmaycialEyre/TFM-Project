# S05 任务 CO 与任务合同（正式交付）

**步骤：** S05｜用真实材料定稿任务 CO 与任务合同  
**状态：** 提案／未验证。本步定稿**科学语义**，不定来源×任务资格（S06），不物化七表，不冻结 k／δ／划分／面板，不宣称任务合格、模型可比较或原生已复现。合同已定稿 ≠ 来源已任务合格。见到 TP53 多候选组 ≠ B1 基准已成立。  
**整合：** Agent C 收束 `_drafts/A/`（科学任务 CO）与 `_drafts/B/`（投影与评价合同）。**科学语义、CO 类型、决策组、失败出口、跨任务共享 observation 听 A；`P_m` 四态、request_id、合法输出头、评价卡、TFM 听 B。** `scientific_task_id` 继续用 `S01.ST.*`。`S05.TS.*` 只作 `task_spec_id`，不是新科学问题号，也不是 T01–T15。`benchmark_id=BM.S05.draft`，`panel_id=unassigned`。

B 起草时部分文件先于 A 的 `S05.TS.*`。正式包用 A 的 `task_spec_id` 与 `CO.*.v1` **后挂接** B 的投影与评价卡。对照见第 6 节。

根目录曾有一组 **A 提前落盘的不完整同名文件**（例如旧 `任务合同.md` 约 6.7 KB，相对 `_drafts/A/任务合同.md` 8.0 KB；且无 README／审计／评价卡）。那些不是正式整合包。本步已用完整正式文件覆盖 **仅 S05 根目录** 提前落盘件。`_drafts/` 一字不改。

## 1. 本步目的

对应 M03。用 S04 的真实来源视图检验 S01 的 CO 草案，写出模型无关的任务定义、可实际承载观测的 CO 类型，以及模型专属投影 `P_m(CO)` 与评价任务卡。效率观测和候选组通过引用连接；纯度、产物、脱靶按各自粒度扩展。

验收并集以四份执行指南的 S05 文字为准：

- **总体：** 任务合同、CO 类型／版本、共享身份约定、输入与真值权限、B1—B7 映射。此时定稿科学语义；具体样本划分与预算在 S08 冻结。
- **第一层：** 真实跨来源／跨任务样例。同一观测被两个任务使用时保持同一个 `observation_id`。
- **第二层：** 任务输入白名单、投影合同、共享 ID 与请求关系、合法输出目标草表。四态：`encoded`／`routing_only`／`ignored_by_model`／`required_missing`。
- **第三层：** 用真实样例验证的评价任务卡；六个轴分列。

## 2. 只读输入（本步不改写）

S05 只读取、不修改下列已存在材料：

- 总体技术路线的 S05；第一层指南 S05／S05.1–S05.3；第二层指南 S05；第三层指南 S05；
- `S01_科学问题贡献与任务草案/`、`S02_模型能力与格式/`、`S03_原始证据与版本冻结/`、`S04_科学对象与测量含义/`（只读承接，不改 S01–S04 文件）；
- 可行性审计缓存与结果数字：只作**风险约束与哈希对照**，**不是**已验收基准；组数不是 N；
- `_drafts/A/`、`_drafts/B/` 及其 `snapshots/`（正式文件用路径引用，不整目录复制）；
- 个人克隆：模型侧只读引用，**不是** PE Arena 冻结仓。

未打开、未引用 `v1.0（旧版存档，不需参考）`。未 git commit。未复制 Feat8、FASTQ、`.pt`／`.pkl` 进本目录。

## 3. 交付清单（四份指南 S05 验收并集）

| 类 | 覆盖的指南验收 | 正式文件 |
|---|---|---|
| 1. 任务合同 | 总体任务合同；第一层 `task_spec` | `task_contracts.yaml`、`任务合同.md` |
| 2. CO 类型／版本 | 总体 CO 类型／版本；第一层 CO 视图 | `co_types.yaml`、`CO类型与版本.md` |
| 3. 共享身份约定 | 总体共享身份；第一层共享 ID 字典 | `shared_identity_dictionary.yaml`、`共享身份约定.md` |
| 4. 输入与真值权限 | 总体输入与真值权限；第一层合法输入 | `input_and_label_permissions.md` |
| 5. B1—B7 映射 | 总体 B1—B7 映射；第三层任务族索引 | `b1_b7_mapping.md` |
| 6. 真实跨来源／跨任务样例 | 总体验收样例；第一层；第三层用真实样例验证 | `cross_source_cross_task_examples.md`、`cross_source_cross_task_examples.yaml` |
| 7. 任务输入白名单 | 第二层 | `task_input_whitelist.md` |
| 8. 投影合同 | 第二层 `P_m(CO)` | `projection_contracts.yaml`、`投影合同.md` |
| 9. 共享 ID 与请求关系 | 第二层请求关系 | `request_identity.md` |
| 10. 合法输出目标 | 第二层合法输出目标草表 | `legal_output_targets.md` |
| 11. 评价任务卡 | 第三层任务卡；六个轴分列 | `evaluation_task_cards.md`、`evaluation_task_cards.yaml` |
| 12. TFM 普通模型登记 | 承接 S04；本步无新内部材料 | `TFM普通模型登记.md`、`tfm_registry.yaml` |
| 13. 创新审计 | 各层 S05 C1／C2 | `创新审计_S05.md` |
| 14. 步审计 | 各层 S05 C1／C2 机读 | `audits/S05_step_audit.yaml` |

本导航文件：`README.md`。

草稿 snapshots 路径引用（不复制）：`_drafts/A/snapshots/`、`_drafts/B/snapshots/`。

工程试跑名单（DeepPrime、PRIDICT2.0、简单固定参照）**不是**正式模型母集。

## 4. 草稿与正式文件关系

正式包选定一套文件名，并映射 A 的双套草稿名。`_drafts/` 仍保留为过程文件。正式包**不是**草稿 snapshots 的再打包。

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/task_contracts.yaml` + `任务合同.md` | 同名正式文件 | 科学语义听 A。另名草稿 `task_specs.yaml` **不采用** |
| `_drafts/A/co_types.yaml` + `CO类型与版本.md` | 同名正式文件 | CO 类型听 A；C 加投影绑定（FUNC／SCREEN／CELL 无变体挂接） |
| `_drafts/A/shared_identity_dictionary.yaml` + `共享身份约定.md` | 同名正式文件 | 组键／`observation_id` 听 A。另名草稿 `shared_identity_dictionary.md` **不采用** |
| `_drafts/A/input_and_label_permissions.md` | 同名正式文件 | 科学标签权限听 A。另名草稿 `input_and_truth_permissions.md` **不采用** |
| `_drafts/A/b1_b7_mapping.md` | 同名正式文件 | 听 A；C 加与 B 投影的并置 |
| `_drafts/A/cross_source_cross_task_examples.md` + `.yaml` | 同名正式文件 | 科学键听 A。另名草稿 `cross_task_cross_source_examples.md` **不采用** |
| `_drafts/A/数据侧创新审计草案.md` | `创新审计_S05.md` C1 | 与 C2 合并 |
| `_drafts/B/projection_contracts.yaml` + `投影合同.md` | 同名正式文件 | 四态听 B；C 绑定 A 的 `S05.TS.*`／`CO.*.v1`／`obs.*` |
| `_drafts/B/task_input_whitelist.md` | 同名正式文件 | 听 B；科学 `scoring_only` 仍听 A |
| `_drafts/B/request_identity.md` | 同名正式文件 | `request_id` 听 B；组键听 A |
| `_drafts/B/legal_output_targets.md` | 同名正式文件 | 听 B |
| `_drafts/B/evaluation_task_cards.md` + `.yaml` | 同名正式文件 | 评价合同听 B；后挂接 A 的 `task_spec_id` 与 CO 版本 |
| `_drafts/B/cross_task_observation_sharing.md` | 并入 `共享身份约定.md`、`request_identity.md`、评价卡第 16 节 | 路径引用草稿，不另立正式文件 |
| `_drafts/B/TFM登记_S05.md` | `TFM普通模型登记.md` + `tfm_registry.yaml` | 听 B 与 S04；不改 S01–S04 |
| `_drafts/B/模型侧创新审计草案.md` | `创新审计_S05.md` C2 | 与 C1 合并 |

### 覆盖了哪些根目录提前落盘件

| 根目录提前落盘件 | 处理 |
|---|---|
| `任务合同.md` | **覆盖**为完整正式稿（听 A 后期 `任务合同.md`） |
| `CO类型与版本.md` | **覆盖** |
| `b1_b7_mapping.md` | **覆盖** |
| `co_types.yaml` | **覆盖** |
| `shared_identity_dictionary.yaml` | **覆盖** |
| `projection_contracts.yaml` | **覆盖**（听 B 草稿 + 绑定 A） |
| `task_specs.yaml` | **删除**（正式采用 `task_contracts.yaml`） |
| `shared_identity_dictionary.md` | **删除**（正式采用 `共享身份约定.md`） |
| `input_and_truth_permissions.md` | **删除**（正式采用 `input_and_label_permissions.md`） |
| `cross_task_cross_source_examples.md` | **删除**（正式采用 `cross_source_cross_task_examples.md`） |

## 5. 硬默认（S05 必须保持）

- **四项状态分开。** 科学语义定稿 ≠ 任务合格 ≠ 模型可比较 ≠ 原生已复现。合同已定稿 ≠ 来源已任务合格。
- **C1／C2 decision** 只能是 **提案** 或 **未验证**。
- **可行性审计数字与普查组数是独立观察，不是已验收 N。** 3740／3054／29767／0／2529 不得写成已验收分母或资格。
- **Diverse 保守完整窗口 0 多候选组 → 该窗 B1 无定义**（随机闭式同样无定义）。不得放宽侧翼凑组。B1 **主候选保留**，关掉的是 Diverse 选优路径。
- **MinsePIE ≠ B1／B2。** percIns 只挂 INS。不为套进 B1／B2 改变测量含义。
- **ClinVar ≠ PRIDICT2 新监督／共同未见。**
- **TP53 单基因**；启发式 74 nt ≠ DeepPrime WT74；禁止 hg38 补侧翼。该入口 `required_missing`。
- **两种「零」分列：** `AMB.DP.ZERO`（Feat8 处理后 0）≠ `BLK.TP53.ZERO`（D16 零对齐，定义未知）。
- **接口匹配 ≠ 科学兼容。** 输出归一化不能解决分母错配。
- **忽略 ≠ 缺必需。** 张量等价不删候选。
- **FUNC／SCREEN／CELL：** 扩展登记占位，零发明观测。29 变体未挂这三项。
- **E1／S04 硬限制写入合同，不是缺下载。** OptiPrime PBS=13；Herger HAP1 ≠ 原代 T。
- **k／δ／划分／面板未冻。** `benchmark_id` 只占位 `BM.S05.draft`；`panel_id=unassigned`。
- **TFM：** ordinary unpublished；公开 unavailable；研究内 unknown；U01–U12 仍 unknown。
- **工程试跑 ≠ 正式母集。** 官方函数仍 blocked。不宣称原生已复现。
- T01–T15 不是 `task_id`。四个可行性审计研究族不是全领域。
- 预测列、PEGG_score、ClinVar 致病分类、BE 效率不得填补缺失 PE 测量。

## 6. 未决项与 A／B 并置差异

科学语义听 A；投影与评价听 B。下列差异**没有悄悄删除**。

1. **A 有两套文件名。** `task_contracts.yaml` vs `task_specs.yaml`；`共享身份约定.md` vs `shared_identity_dictionary.md`；`input_and_label_permissions.md` vs `input_and_truth_permissions.md`；`cross_source_cross_task_examples` vs `cross_task_cross_source_examples`。正式选定前一套，草稿另名保留在 `_drafts/A/`。
2. **TP53 双视图。** A：该 construct 定义下本步见到 ≥2 peg 组（独立观察 3740／3054）。B：评价卡用 `peg_2` 共享 B1+B2。正式**听 A 的组键**（`(WT_sensor, CorrectEdit_sensor)` × A549 × D16 × 同一 EC）；组数不是资格。不得把「见到多候选组」写成「B1 基准已成立」。
3. **B 起草时部分文件先于 A 的 `S05.TS.*`。** B 原 `agent_a_s05_drafts_present: false`、评价卡原绑 `_drafts/A/task_specs.yaml`。正式后挂接 `task_contracts.yaml` 与 `CO.*.v1`。B 原等待句保留为已绑定，不是删除冲突。
4. **`benchmark_id` 占位 vs「未冻」。** A 用 `BM.S05.draft`。B 评价／请求文件原写本步未冻。正式：**占位 `BM.S05.draft`，`panel_id=unassigned`**；占位 ≠ S08／S10 已冻结。
5. **`candidate_id`／`decision_unit_id`。** 第三层定义听 S04／B；**组键组成听 A**。对照保留。
6. **TFM。** 听 B 与 S04——ordinary unpublished；公开 unavailable；研究内 unknown；U01–U12 仍 unknown。本步无新内部材料。
7. **FUNC／SCREEN／CELL。** A 因缺文件锁为扩展登记占位。B 未挂 29 变体。正式保持扩展、零发明观测。
8. **PRIDICT2 变体仍提案挂 B1。** B 的 `scientific_task_attachments` 含 B1，同时 `blocked_by_hard_limit: 保守完整窗口B1无定义`。正式不删该挂接；该窗指标无定义听 A。
9. **零对齐状态码用词。** 科学阻断听 `BLK.TP53.ZERO`／`undefined_no_coverage`；B 状态字典示例可用 `not_measured`。两边都不是 `measured_zero`。对照保留。
10. **无未消除的「对象互相否定」或「合同互相否定」。** 上述是并置差异或占位用词差。

## 7. 下一步 S06（本步不做）

S06｜完成来源—任务匹配，先审计基准能否成立。对每个子实验逐任务给出「可直接纳入／需确定性恢复／需桥接或补充材料／当前不合格」。本步不写该资格表，不把「见到 TP53 多候选组」写成「B1 基准已成立」，不物化七表，不冻结 k／δ／划分／面板。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付是否齐（第 3 节 14 类／建议文件） | 是 |
| 是否改了 `_drafts/A/`、`_drafts/B/`、S01–S04、四份指南、可行性审计、baselines、v1.0 | **否** |
| 是否读取或引用 v1.0 目录 | 否 |
| 是否把草稿 snapshots 整目录复制成新大包 | 否（路径引用） |
| 是否把 Feat8 或 `.pt/.pkl`／FASTQ 复制进 S05 | 否 |
| 是否把普查组数写成已验收 N／已验收资格 | 否 |
| 是否把「见到 TP53 多候选组」写成「B1 基准已成立」 | 否 |
| 是否把 Diverse 0 组写成缺下载或已有 B1 组池 | 否 |
| 是否把 MinsePIE 改名为 B1／B2 | 否 |
| 是否把 ClinVar 写成 PRIDICT2 新监督 | 否 |
| 是否把启发式 74 nt 写成 DeepPrime WT74 | 否 |
| 是否用 hg38 补 TP53 侧翼 | 否 |
| 是否把两种「零」混成一种 | 否 |
| 是否把忽略写成缺必需 | 否 |
| 是否按张量去重删候选 | 否 |
| 是否宣称原生已复现／任务合格／模型可比较 | 否 |
| S05 `decision` 是否均未写成支持 | 是（仅「提案」或「未验证」） |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（写后复验） |
| 工程试跑名单是否升格正式母集 | 否 |
| TFM U01–U12 是否升格 | 否（仍 unknown） |
| 是否写了 S06 来源×任务资格表 | 否 |
| 是否物化七表或冻结 k／δ／划分／面板 | 否 |
| 是否 git commit | 否 |
| `scientific_task_id` 是否仍为 `S01.ST.*` | 是 |
| `S05.TS.*` 是否仅作 `task_spec_id` | 是 |

更完整的逐条审计见 `audits/S05_step_audit.yaml`。
