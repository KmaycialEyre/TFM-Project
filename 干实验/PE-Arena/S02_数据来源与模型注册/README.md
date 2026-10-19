# S02 数据来源与模型注册（正式交付）

**步骤：** S02｜同时调查数据来源与模型需求，建立两张注册表  
**状态：** 提案／未验证。本步不把任何 C1／C2 主张写成「支持」。任务合格与模型可比较默认未认证。  
**整合：** Agent C 收束 `_drafts/A/`（数据）与 `_drafts/B/`（模型）。**数据身份与来源分层听 A；模型入口、四条状态轴与信息账本听 B。** 任务 id 继续用 `S01.ST.*`。

## 1. 本步目的

对应 M01、M05。在定稿任务合同（S05）和冻结资产哈希（S03）之前，把「有哪些原生实验／设计库」和「现有模型入口实际要什么事实」登记到两张互相引用的注册表。检索覆盖模型论文之外的机制、sensor、内源、原代／体内、植物、长编辑、联合设计与风险研究；并行核查预测器、生成器、专门模型和简单参照。

四项状态必须分开，禁止压成一个 usable：

| 状态 | 本步允许的最高值 |
|---|---|
| 资源已登记 | 是（多数条目） |
| 观测可解释 | 最高 `partial`；没有全真 |
| 任务合格 | **否**（留给 S05 以后） |
| 模型可比较 | **否** |

验收并集以四份执行指南的 S02 文字为准，不以架构图勾选、可行性审计四个研究族、行数／组数、`T01–T15` 或 27 行来源–模型矩阵为准。

## 2. 只读输入（本步不改写）

S02 只读取、不修改下列已存在材料：

- 总体技术路线的 S02 与第六部分候选清单；
- 第一层指南 S02 全节（S02.1 审计队列按族登记）、S02.2–S02.3；
- 第二层指南 S02（模型入口与四条状态轴）；
- 第三层指南 S02（来源×科学问题×模型需求）；
- `S01_科学问题贡献与任务草案/` 的 README、`task_cards.yaml`、科学问题与贡献边界、TFM 登记与 `tfm_registry.yaml`、模型侧任务需求、简单固定参照、预测前信息边界；
- `baselines/模型输入输出格式整理.md` 仅作原材料；
- 可行性审计只作**约束与风险登记**，行数／组数／窗口恢复不是已验收基准。

未打开、未引用任何旧版存档目录。草稿 `_drafts/A/`、`_drafts/B/` 保留，正式文件不覆盖草稿。

## 3. 交付清单（四份指南 S02 验收并集）

| 类 | 覆盖的指南验收 | 正式文件 |
|---|---|---|
| 1. 检索范围／未调查范围 | 总体／第一层／第二层／第三层 | `检索日志.md`、`search_log.yaml` |
| 2. 数据注册表 | 总体「数据注册表」；第一层 `resource_registry` 字段 | `resource_registry.yaml`、`resource_registry.csv` |
| 3. 科学覆盖／缺口与接入优先级 | 第一层 S02.1；第三层代表性缺口 | `科学覆盖与缺口.md`、`coverage_matrix.csv`、`接入优先级.md` |
| 4. 模型能力草表与学习缺件 | 总体「模型能力草表」；第二层四条状态轴、学习条件 | `model_registry.yaml`、`模型能力草表.md`、`学习条件与缺件清单.md` |
| 5. 逐模型信息账本 | 第一层 S02.3 | `model_information_ledger.yaml`、`模型信息账本说明.md` |
| 6. TFM 普通模型登记（S02 更新） | 第二层；承接 S01，不改 S01 文件 | `TFM普通模型登记.md`、`tfm_registry.yaml` |
| 7. 来源×科学问题×模型需求 | 第三层 S02 验收；静态预审，不是 U/R/S | `来源任务模型需求矩阵.md`、`source_task_model_matrix.yaml`、`source_task_model_matrix.csv` |
| 8. 创新审计与步审计 | 总体／各层 S02 创新审计问题 | `创新审计_S02.md`、`audits/S02_step_audit.yaml` |

本导航文件：`README.md`。

工程试跑名单（DeepPrime、PRIDICT2.0、简单固定参照，并核查 OptiPrime 背景路由）**不是**正式模型母集。正式母集规则在看结果前由 S08 规定、S13 封存。

## 4. 草稿与正式文件关系

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/resource_registry.yaml/.csv` | 同名正式文件 | 科学对象／终点／四态原样承接；补 `possible_beneficiary_model_variant_ids` 指向 B 的变体 |
| `_drafts/A/search_log.yaml` + `检索日志.md` | 合并后的检索日志 | 并入 B 的模型检索与未调查模型范围 |
| `_drafts/A/科学覆盖与缺口.md` + `coverage_matrix.csv` | 同名正式文件 | 主旨保留；纠正草稿矩阵中 Cirincione／Herger 与登记表不一致的两处（见未决项，正式听从登记表） |
| `_drafts/A/接入优先级.md` | `接入优先级.md` | 主旨保留；高优先级来源补模型变体交叉引用 |
| `_drafts/A/数据侧创新审计草案.md` | `创新审计_S02.md` 数据侧 | 与模型侧合并；decision 仅提案／未验证 |
| `_drafts/B/model_registry.yaml` + `模型能力草表.md` | 同名正式文件 | 四条状态轴听 B；补 `required_data_facts` 与 `candidate_source_family_ids` |
| `_drafts/B/model_information_ledger.yaml` | 同名正式文件 | 轴不可相加；映射到 A 的 `source_family_id`；消费／效果仍 S11／S15 未验证 |
| `_drafts/B/学习条件与缺件清单.md` | 同名正式文件 | Track A／B 与 B-data／B-method／B-feature 不与 B1–B7 混名 |
| `_drafts/B/TFM登记更新.md` + `tfm_registry_s02.yaml` | `TFM普通模型登记.md`、`tfm_registry.yaml` | 承接 S01；公开包 `public_unavailable`；U01–U12 科学接口仍 unknown |
| `_drafts/B/模型检索日志.md` | 并入检索日志 | 保留「不声称所有模型」 |
| `_drafts/B/模型侧创新审计草案.md` | `创新审计_S02.md` 模型侧 | 与数据侧合并 |

`_drafts/` 仍保留为过程文件。第三层矩阵是 C 新建的静态预审草表，**不是**可行性审计那 27 行的复制。

## 5. 硬默认（S02 必须保持）

- **四项状态分开。** 已登记 ≠ 可解释 ≠ 任务合格 ≠ 模型可比较。
- **TFM：** ordinary unpublished baseline；无专属通道、专属特征、胜出要求。U01–U12 无新内部材料则 **unknown**。公开可分发包记 unavailable，不关闭研究内是否存在。图勾选 `not_imported_from_figure`。
- **已知约束：**
  1. Diverse 保守完整窗口下无多候选组，不能支撑该窗口定义下的 B1；
  2. MinsePIE 不能进 B2 绝对效率（相对插入走 `S01.ST.INS.relative_insertion_abundance`）；
  3. DeepPrime ClinVar 不能当 PRIDICT2.0 新监督／共同未见；
  4. TP53 单基因不支持全基因组代表性。
- **Track A／Track B** 是执行赛道；**B1–B7／R0** 是任务族；**B-data／B-method／B-feature** 是学习用途。三者不得混名。
- **S02 相关 claim 的 decision** 只能是 **提案** 或 **未验证**。
- **T01–T15** 不是 `task_id`。27 行审计矩阵不是正式注册表。四个可行性审计研究族不是全领域，也不是四个独立测试来源。
- 图片勾选不入库。行数／组数不是已验收基准。同研究多条件不增加原生 `source_family` 数。
- PE6／PE7／PE8 **编辑器实验来源** 与 DeepPrime6／DeepPrime7 **预测仓库** 是不同对象，不得混名。

## 6. 未决项与 A／B 并置差异

科学对象与来源分层以 A 为准；模型看见什么、状态轴与缺件以 B 为准。下列差异**没有悄悄删除**，留给后续步骤裁定。

1. **A 内部：Cirincione 细胞／测量。** 草稿 `coverage_matrix.csv` 曾把 Cirincione 标成 HEK293T／U2OS「同文库」和 HT epegRNA 稳定性；`resource_registry` 与 `科学覆盖与缺口.md` 写的是 K562 Stable-PE sensor／StopPR dropout，HEK293T／U2OS 为空。**正式覆盖矩阵听从登记表**，草稿 CSV 不覆盖。冲突本身保留在本列表。
2. **A 内部：Herger 与 B5／原代。** 草稿覆盖矩阵给 Herger 挂了 B5 并注「原代」；登记表明确 HAP1、不是原代 T。**正式：Herger 不填 B5 原代轴**；原代 T 由 PE7 承担。
3. **A vs B：来源已登记 vs 模型暴露未查。** A 已登记 Cirincione、Herger、CFTR、UtPE、PE-tag 等；B 明确未逐条核对它们相对模型历史的暴露。正式：数据身份已登记；这些来源×模型对的 `exposure_status` 保持 unknown。不是互相否定。
4. **A vs B：受益模型粒度。** A 用家族名（DeepPrime、PRIDICT2.0）；B 用变体 id（`DeepPrime.GuideRNA_existing` vs 生成 vs Off）。正式矩阵两者都保留；评分／生成／脱靶分列听 B。
5. **PE-tag 受益模型。** A 指向 DeepPrime／PRIDICT2.0 效率族；B 脱靶专门入口是 `DeepPrime.Off_specified_site`。正式：B6 脱靶优先 Off 变体；效率头不得补造脱靶。这是映射提案。
6. **DeepPrime6／7 vs PE6／PE7／PE8 数据。** A 登记编辑器实验来源；B 登记预测仓库为空壳／稀疏。对象不同。不得用仓库名填数据覆盖，也不得用数据存在证明预测模型可评。
7. **PRIME-Del 模型入口深度。** A 数据已登记；B 模型侧仅指南点名、未深核 README／权重（`repo_seen_sparse`）。数据部分可解释 vs 模型稀疏入口并存。
8. **TFM `asset_status`。** S01 为单一 unknown；S02 把公开包记为 `public_unavailable`、研究内仍 unknown。这是承接更新，不是否定 S01。U01–U12 科学接口仍 unknown。
9. **OptiPrime `PRJNA1211588` 原生身份、DeepPrime 两个 BioProject 映射、DeepPE 自身 SRA、TRIP 完整查找表、PE7 `GSE253424` 映射、PE-Db 入口：** 一律 unverified／unknown，留给 S03。

无未消除的「数据身份互相否定」或「模型状态轴互相否定」。上述条目是并置差异或草稿内部笔误，正式文件已按更保守、与登记表一致的口径书写。

## 7. 下一步 S03

S03｜取得原始证据，固定来源和版本。优先冻结 P0／P1 的许可、登录号、文件角色与模型权重摘要，而不是先给 DeepPrime ClinVar 再打一个哈希。资产缺失（DeepPE 无 SRA、TRIP 无完整查找表、权重未装载）记为资产问题；天然限制（四位点、单基因、PBS=13、相对丰度、0 多候选组）不要写成「下载后就会消失」。装载探查、SHA-256、七表物化、任务 CO 都不在 S02。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付是否齐（第 3 节 8 类） | 是 |
| 是否改了 S02 文件夹以外的已存在文件 | 否 |
| 是否读取或引用 v1.0 目录 | 否 |
| 是否把图片勾选写成能力 | 否（TFM 与架构勾选均为 `not_imported_from_figure`） |
| 是否把四个审计研究族写成全领域 | 否 |
| 是否把 T01 当 task_id、把 27 行当正式注册表 | 否 |
| 是否把图勾选入库 | 否 |
| S02 `decision` 是否均未写成支持 | 是（仅「提案」或「未验证」） |
| 任务合格／模型可比较是否仍为否 | 是 |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（写后复验，见步审计 `self_check`） |
| 工程试跑名单是否升格正式母集 | 否 |
| Track A／B 是否与 B1–B7 混名 | 否 |

更完整的逐条审计见 `audits/S02_step_audit.yaml`。
