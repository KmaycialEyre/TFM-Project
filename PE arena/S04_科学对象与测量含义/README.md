# S04 科学对象与测量含义（正式交付）

**步骤：** S04｜逐来源恢复科学对象与测量含义  
**状态：** 提案／未验证。本步不定稿任务 CO（S05），不写来源×任务资格表（S06），不物化七表，不宣称任务合格、模型可比较或原生已复现。已核回方向 ≠ 任务已成立。  
**整合：** Agent C 收束 `_drafts/A/`（数据科学对象）与 `_drafts/B/`（模型输入输出合同）。**科学身份、construct、方向、`endpoint_contract_id`、E1、阻断听 A；input/output 合同、评价单位、状态字典、代表行听 B。** 任务 id 继续用 `S01.ST.*`，仅为提案。

B 起草时 A 正式目录尚未落盘。正式包用 A 的 `endpoint_contract_id`／`BLK.*`／`AMB.*` **绑定** B 的 `I.L1.*`。对照表见第 6 节与 `ambiguity_and_blocked.md`。

## 1. 本步目的

对应 M02。在定稿任务 CO（S05）之前，把靶序列、实际构建、目标产物、spacer／PBS／RTT、子实验测量合同，以及模型消费哪些事实、预测何种量，写成可回查规范。源规范视图保留原生信息；任务资格在 S05—S09 判定。

四项状态必须分开，禁止压成一个 usable：

| 状态 | 本步允许的最高值 |
|---|---|
| 资源已登记 | 是（承接 S03） |
| 观测可解释 | 部分（合同已提案；FASTQ／LUT／P0 文件仍缺） |
| 任务合格 | **否** |
| 模型可比较 | **否** |
| 原生已复现 | **否**（R0 官方函数仍 blocked） |

验收并集以四份执行指南的 S04 文字为准：

- **总体：** 来源规范视图、稳定身份、测量合同、字段证据与 E1 初步核验；尚不执行全来源效率池化。
- **第一层：** 来源规范对象表、字段字典、测量合同、原值／派生链、重复结构、缺失与歧义表、E1 分层报告。
- **第二层：** 来源—输入—输出证据链、代表行映射、歧义表。
- **第三层：** 评价单位、终点合同及状态字典、E1 可回查例证与歧义。

## 2. 只读输入（本步不改写）

S04 只读取、不修改下列已存在材料：

- 总体技术路线的 S04；第一层指南 S04／S04.1–S04.10；第二层指南 S04；第三层指南 S04；
- `S03_原始证据与版本冻结/` 的资产清单、暴露证据与 TFM 登记（只读承接，不改 S01–S03 文件）；
- 可行性审计缓存与结果数字：只作**风险约束与哈希对照**，**不是**已验收基准；行数不是 N；
- `_drafts/A/`、`_drafts/B/` 及其 `snapshots/`（正式文件用路径引用，不整目录复制）；
- 个人克隆 `workspace/wangheyi/external`：模型侧只读引用，**不是** PE Arena 冻结仓。

未打开、未引用 `v1.0（旧版存档，不需参考）`。未 git commit。未复制 Feat8、FASTQ、`.pt`／`.pkl` 进本目录。

## 3. 交付清单（四份指南 S04 验收并集）

| 类 | 覆盖的指南验收 | 正式文件 |
|---|---|---|
| 1. 来源规范对象 | 总体「来源规范视图／稳定身份」；第一层规范对象表 | `canonical_objects.yaml`、`canonical_objects.md` |
| 2. 坐标／产物 | 第一层 S04.2 | `coordinate_and_product_recovery.md` |
| 3. 字段字典 | 第一层字段字典 | `field_semantic_dictionary.yaml`、`field_semantic_dictionary.md` |
| 4. 测量／终点合同 | 总体；第一层测量合同；第三层终点合同 | `endpoint_contracts.yaml`、`测量合同.md` |
| 5. 原值／派生链 | 第一层 | `value_lineage.md` |
| 6. 重复与缺失 | 第一层 | `replicate_and_missing.md` |
| 7. 歧义与阻断 | 第一层缺失与歧义；第二层歧义表；第三层歧义 | `ambiguity_and_blocked.md` |
| 8. E1 分层 | 总体 E1 初步核验；第一层 E1 分层报告；第三层可回查例证 | `e1_representation_audit.yaml`、`E1分层报告.md` |
| 9. 模型输入／输出 | 第二层 input/output 合同 | `input_output_contracts.yaml`、`模型输入输出合同草案.md` |
| 10. 代表行 | 第二层代表行映射 | `representative_row_maps.md` |
| 11. 评价单位与状态 | 第三层评价单位、状态字典 | `evaluation_units.md`、`status_dictionary.md` |
| 12. 来源—输入—输出链 | 第二层证据链 | `source_input_output_chain.md` |
| 13. TFM 普通模型登记 | 承接 S03；本步无新内部材料 | `TFM普通模型登记.md`、`tfm_registry.yaml` |
| 14. 创新审计与步审计 | 各层 S04 C1／C2 | `创新审计_S04.md`、`audits/S04_step_audit.yaml` |

本导航文件：`README.md`。

草稿 snapshots 路径引用（不复制）：`_drafts/A/snapshots/`、`_drafts/B/snapshots/`。

工程试跑名单（DeepPrime、PRIDICT2.0、简单固定参照）**不是**正式模型母集。

## 4. 草稿与正式文件关系

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/canonical_objects.*` | 同名正式文件 | 科学身份与 `construct_id` 听 A；C 注明 `candidate_id`／`decision_unit_id` 听 B 第三层 |
| `_drafts/A/coordinate_and_product_recovery.md` | 同名正式文件 | 方向／产物听 A；74 nt 听 A：DeepPrime 兼容窗本步未恢复 |
| `_drafts/A/field_semantic_dictionary.*` | 同名正式文件 | 同名字段听 A；C 加模型入口交叉引用 |
| `_drafts/A/endpoint_contracts.yaml` + `测量合同.md` | 同名正式文件 | 分子／分母／窗口听 A；B 的 output 合同只引用 `EC.*` |
| `_drafts/A/value_lineage.md` | `value_lineage.md` | 听 A |
| `_drafts/A/replicate_and_missing.md` | `replicate_and_missing.md` | 科学缺失听 A；评分状态码听 B，对照不删 |
| `_drafts/A/ambiguity_and_blocked.md` | `ambiguity_and_blocked.md` | A 的 `BLK.*`／`AMB.*` + B 的 `I.L1.*` 绑定；冲突写入未决项 |
| `_drafts/A/E1分层报告.md` + `e1_representation_audit.yaml` | 同名正式文件 | E1 分账听 A；禁止合并准确率 |
| `_drafts/A/数据侧创新审计草案.md` | `创新审计_S04.md` C1 | 与 C2 合并 |
| `_drafts/B/input_output_contracts.yaml` + `模型输入输出合同草案.md` | 同名正式文件 | input 指向 A 的对象名与 `EC.*`；B 起草时 A 未落盘的等待项按 A 裁定改写为绑定，原等待句保留在歧义表 |
| `_drafts/B/representative_row_maps.md` | `representative_row_maps.md` | 听 B；单元格仍引用 `_drafts/B/snapshots/representative_rows.tsv` |
| `_drafts/B/evaluation_units.md` | `evaluation_units.md` | 评价单位听 B；`construct_id` 仍听 A |
| `_drafts/B/status_dictionary.md` | `status_dictionary.md` | 听 B；与 A 的「定义未知」对照见未决项 |
| `_drafts/B/source_input_output_chain.md` | `source_input_output_chain.md` | 听 B；终点引用 `EC.*` |
| `_drafts/B/ambiguity_for_models.md` | 并入 `ambiguity_and_blocked.md` | `I.L1.*` 绑定 A |
| `_drafts/B/TFM登记_S04.md` | `TFM普通模型登记.md` + `tfm_registry.yaml` | 听 B 与 S03；不改 S01–S03 |
| `_drafts/B/模型侧创新审计草案.md` | `创新审计_S04.md` C2 | 与 C1 合并 |

`_drafts/` 仍保留为过程文件。正式包**不是**草稿 snapshots 的再打包。

## 5. 硬默认（S04 必须保持）

- **四项状态分开。** 合同已建 ≠ 任务合格 ≠ 模型可比较 ≠ 原生已复现。
- **可行性审计数字是约束不是已验收基准。** A 的普查计数（如设计键 28219、barcode 内连接 22956）写成「独立观察」，禁止写成已验收 N。
- **硬限制不是缺下载：** Diverse 保守完整窗口 0 多候选组；MinsePIE ≠ B2；ClinVar 不能当 PRIDICT2.0 新监督／共同未见；TP53 单基因；OptiPrime PBS=13；Herger HAP1 ≠ 原代 T。
- **S04 claim 的 decision** 只能是 **提案** 或 **未验证**。
- **E1 概率抽样与压力难例禁止合并成一个总体准确率。** 参考零错误 ≠ 全库无错。
- **两种「零」分列：** `AMB.DP.ZERO`（Feat8 处理后 0，`unknown_denominator`）≠ `BLK.TP53.ZERO`（D16 零对齐，定义未知；backsub `WT%=100` 不是实测零）。
- **PRIDICT2 双窗口分列；** R0 窗口身份 unknown。不得挑相关更高者。
- **TP53 74 nt：** 启发式 74 mer ≠ DeepPrime WT74；`WT_sensor` 恒 60 nt；完整 `CorrectEdit_sensor` 不是 oligo 连续子串。模型侧对该来源 74 nt 入口保持 `required_missing`。禁止 hg38 补侧翼。
- **评价单位不按行数。** `candidate_id`／`decision_unit_id` 听 B；`construct_id` 听 A（不含 B1 可变 PBS／RTT）。
- **接口匹配 ≠ 科学兼容。** 选错列也可能保持高相关。输出归一化不能解决分母错配。
- **挂 `S01.ST.*` 仅为提案。** 已核回方向不得写成任务已成立。
- T01–T15 不是 `task_id`。四个可行性审计研究族不是全领域。工程试跑 ≠ 正式母集。
- 预测列、PEGG_score、ClinVar 致病分类、BE 效率不得填补缺失 PE 测量。
- P0 登录号已冻 ≠ 文件齐：缺文件则 `endpoint_contract=unknown_missing_files`，暂停转换。

## 6. 未决项与 A／B 并置差异

科学身份与终点听 A；模型消费与评价单位听 B。下列差异**没有悄悄删除**。

1. **B 起草时 A 正式目录未落盘。** B 的 `I.L1.*` 原为「交回第一层」。正式包完成绑定（见 `ambiguity_and_blocked.md`），但不把绑定写成任务合格。
2. **TP53 74 nt。** A：启发式 74 nt ≠ DeepPrime WT74；`WT_sensor` 恒 60 nt；完整 `CorrectEdit_sensor` 不是 oligo 连续子串；装配 hg19 为 reconstructed。B：`I.L1.74NT.TP53` 等待第一层。正式：**听 A**——DeepPrime 兼容 74 nt 产物本步未恢复；模型侧对该来源 74 nt 入口保持 `required_missing`，禁止 hg38 补侧翼。
3. **PRIDICT2 发布权重拟合哪一窗。** A 已分列物理 `wide_initial_target` vs `wide_initial_train`。B：R0 未跑，不知 live 权重拟合哪一列。正式：两列分存；R0 窗口身份 unknown。不得挑相关更高者。
4. **Feat8 效率 0 vs D16 零对齐。** A 分列 `AMB.DP.ZERO`（`unknown_denominator`）与 `BLK.TP53.ZERO`（定义未知）。B 代表行把 D16 `peg_0` 写成未测／失败覆盖。正式：两种「零」不合并；科学身份听 A 的定义未知／无覆盖。
5. **零对齐状态码用词。** A：`undefined_no_coverage`／定义未知。B 状态字典把 `peg_0` 标为 `not_measured`，同时 `failed_experiment_or_quant` 也覆盖零深度。正式：二者都**不是** `measured_zero`；评分器不填零。科学阻断听 `BLK.TP53.ZERO`。用词对照保留，不删任一侧。
6. **R1 零对齐计数口径。** A 独立观察：unfiltered R1／R2／R3 = 6386／6975／7204；设计键 backsub `aligned=0` 且 `WT_perc_backsub=100` = 5934／6523／6752。B／审计常写 R1 5934。正式：5934 是 **backsub／设计子集** 独立观察，不是 unfiltered 全表，也不是已验收 N。
7. **「至少两重复 ≥100」12445。** A：敏感性规则观察，不是已验收筛选分母，也不是作者所有图的过滤。B 第三层把它记为必须记账的筛选分母。正式：作为独立观察记账；**不是**已验收分母。S05／S09 再裁定是否采用。
8. **评价单位 vs 科学对象。** `candidate_id`／`decision_unit_id` 听 B 的第三层定义；`construct_id` 听 A（不含 B1 可变 PBS／RTT）。同一设计多次测量不增加候选数。
9. **Feat8 分子分母。** A 已登记 `EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0`（处理后终点，无类别计数）。B 原写「第一层尚未冻结」。正式：合同已提案但仍不可反演三类分母，不得与 D16 共同 MAE。
10. **D16 `corr_perc`。** A 已核回 `100*correct/aligned`（aligned=0 时文件为 0.0）。B 可引用该合同作标签候选。正式：合同提案 ≠ B2 任务成立。
11. **TFM。** 听 B 与 S03——ordinary unpublished；公开 unavailable；研究内 unknown；U01–U12 仍 unknown。本步无新内部材料。
12. **TRIP LUT。** A／B 一致暂停位置转换。sheet12 可作未认证 processed 行，不得当源基因组 LUT。
13. **DeepPrime6／7、ePRIDICT 轨道、Easy-Prime rawX、PrimeNet mutated 表观、DeepPE 窗口、OptiPrime 文件名路由、PE-tag vs Off、PRIDICT2 `W_mu` 三维。** A 本步无新裁定。正式保留 B 的 `I.L1.*` 隔离。
14. **无未消除的「对象互相否定」或「合同互相否定」。** 上述是并置差异或状态码用词差。

## 7. 下一步 S05（本步不做）

S05｜用真实材料定稿任务 CO 与任务合同。用本步代表性观测检验 S01 的 CO 视图。逐任务写清必要事实、允许缺失、结果合同、决策组及候选变化。本步不把「已核回方向」写成「任务已成立」。不做来源×任务资格表（S06），不物化七表。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付是否齐（第 3 节 14 类） | 是 |
| 是否改了任何已存在文件（含 `_drafts/A/`、`_drafts/B/`、S01–S03、可行性审计缓存） | **否** |
| 是否读取或引用 v1.0 目录 | 否 |
| 是否把草稿 snapshots 整目录复制成新大包 | 否（路径引用） |
| 是否把 Feat8 或 `.pt/.pkl`／FASTQ 复制进 S04 | 否 |
| 是否把四个审计研究族写成全领域 | 否 |
| 是否把普查计数写成已验收基准／已验收 N | 否 |
| 是否把 E1 概率抽样与压力集合并成一个总体准确率 | 否 |
| 是否把参考零错误写成全库无错 | 否 |
| 是否把启发式 74 nt 写成 DeepPrime WT74 | 否 |
| 是否用 hg38 补 TP53 侧翼 | 否 |
| 是否把两种「零」混成一种 | 否 |
| 是否挑选 PRIDICT2 相关更高窗口 | 否 |
| 是否把 Diverse 0 组／MinsePIE≠B2／ClinVar 复用写成缺下载 | 否 |
| 是否宣称原生已复现／任务合格／模型可比较 | 否 |
| 是否把已核回方向写成任务已成立 | 否 |
| S04 `decision` 是否均未写成支持 | 是（仅「提案」或「未验证」） |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（写后复验，见步审计 `self_check`） |
| 工程试跑名单是否升格正式母集 | 否 |
| TFM U01–U12 是否升格 | 否（仍 unknown） |
| 是否 git commit | 否 |

更完整的逐条审计见 `audits/S04_step_audit.yaml`。
