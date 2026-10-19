# S10 模型能力匹配与共同面板（正式交付）

**步骤：** S10｜匹配模型能力，生成共同面板与原生覆盖  
**状态：** 提案／未验证。本步是**静态匹配与面板定义**，**不是**原生已复现，**不是**主分析已开放，**不是**模型可比较，**不是**基准已验收，**不是** S13 封存。全部 `task_eligible=false`。`accepted_benchmark=false`。`fit_executed=false`。`batch_corrected=false`。`in_S=false`（`s_status=not_yet_run`）。`native_run_claimed` 全 false。`C_task`／`C_end`：**未核定**。`eligibility_version=ELIG.S10.model.v0`。不覆盖 S09 的 `scope=data` 行。  
**整合：** Agent C 收束 `_drafts/A/` 与 `_drafts/B/`。不改写草稿，不改科学裁定。

- **面板定义、对象是否进面板、组大小审计、阻断对象听 A**（`_drafts/A/`）。共同面板 `PAN.S10.common.prequalified.v0` 状态 **`empty_prequalified_intersection`**，事先合格对象 **0**。未凑成非空主面板。  
- **变体能力路径、198 行模型资格、计划键、原生覆盖、信息账、TFM 听 B**（`_drafts/B/`）。  
- 若两边都写了 information ledger，**正式信息账听 B**（`information_ledger.yaml` 四态）。A 的 `model_information_ledger.yaml` 只作交叉引用，**不要用 A 覆盖 B 的四态**。  
- A 与 B 若用词并置，两句都保留（第 6 节），不要升级或删除。

`scientific_task_id` 仍为 `S01.ST.*`。`S05.TS.*` 只是 `task_spec_id`。T01–T15 不是 `task_id`。本步新增 `scope=model` 资格版本 **198** 行，**不写回** S09 parquet。S 尚未取得，所以**不报告**可评覆盖百分比。

本目录只含**新建**正式文件与从草稿 `cp` 的副本。`_drafts/` 一字不改。未读旧版存档。未 git commit。未复制 Feat8、xlsx 源表、`.pt`／`.pkl`／`.sav`、FASTQ、S09 全库 parquet。未下载 SRA。未数值拟合。未跑模型。未跑 DataSAIL。

## 1. 本步目的

对应总体／第一层／第二层／第三层执行指南的 S10 并集：把 S09 数据快照与 S02 变体清单做成**模型作用域资格**和**事先合格共同面板**（本步为空），写下原生头到指标路径、预期键与接通计划、静态信息账。书面合同优于架构图勾选。S11 才做原生运行与输入输出验收。静态匹配 ≠ 原生已复现。S13 才封存。

- **总体：** 匹配能力、共同面板、原生覆盖。  
- **第一层：** 新信息消费路径、能力内评价入口、窄面板不收缩基准本体。  
- **第二层：** 固定 U／R（S 本步不取得）、`planned_prediction_keys`、`task_access_plan`、覆盖根因词表。  
- **第三层：** 原生头 → 终点合同 → 主指标；专项窄范围不外推全领域。

本步不宣称基准已验收、主分析已开放、模型可比较、原生已复现、学习已获益。工程试跑 ≠ 正式母集。接口匹配 ≠ 科学兼容。个人克隆不是冻结仓。

## 2. 只读输入（本步不改写）

S10 只读取、不修改下列已存在材料：

- 总体技术路线的 S10；S11 只读边界（原生运行／输出合同），本步不执行；  
- 第一层指南 S10.1–S10.2；第二层指南 S10.1–S10.2；第三层指南 S10；  
- `S01_科学问题贡献与任务草案/`、`S02_数据来源与模型注册/`、`S03_原始证据与版本冻结/`、`S04_科学对象与测量含义/`、`S05_任务CO与任务合同/`、`S06_来源任务资格与基准成立审计/`、`S07_协调规则特征与桥接设计/`、`S08_冻结划分暴露预算指标与审计分母/`、`S09_基准包构建与数据侧验收/`（只读承接，**不改** S01–S09 文件，**不把** `scope=model` 写回 S09 parquet）；  
- 可行性审计缓存与结果数字：只作**哈希与风险索引**，**不是**已验收基准；56／56／54 不是已验收配对数；  
- `_drafts/A/`、`_drafts/B/` 及其 `snapshots/`（正式文件用 `cp` 复制约定交付物；snapshots 路径引用，不整目录再打包）；  
- 个人克隆：模型侧只读引用，**不是** PE Arena 冻结仓。

未打开、未引用目录名含「v1.0」的旧版存档。未 git commit。未复制 Feat8、xlsx 源表、FASTQ、`.pt`／`.pkl`／`.sav`、S09 全库 parquet 进本目录。未下载 SRA。未数值拟合。未跑模型或 DataSAIL。

Feat8 只作 lineage 引用：sha256 `7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263`，100178352 字节，`feat8_copied=false`。`in_R` 的 ClinVar 切片**不**表示 Feat8 行已进入候选包。

## 3. 交付清单（四份指南 S10 验收并集）

| 类 | 覆盖的指南验收 | 正式文件 | 权威 |
|---|---|---|---|
| 1. 共同／专项面板定义 | 第一层 S10.2；第二层／第三层共同面板 | `panel_definitions.yaml`、`共同面板与专项面板.md` | A |
| 2. 对象进／不进面板 | 第一层派生比较面板 | `object_panel_membership.yaml` | A |
| 3. 组大小审计 | 第一层：输入交集后 `N_g'<k` 不再支持选优主指标 | `group_size_audit.md`、`audits/group_size_counts.yaml` | A |
| 4. 阻断对象 | Diverse 0 组、MinsePIE≠B1/B2、ClinVar 暴露、455 行不填 | `blocked_objects.md` | A |
| 5. 族级资格规则（交叉引用） | A 的 `scope=model` 规则行；变体清单哨兵 | `eligibility_model_scope.yaml` | A（**不是** 198 行权威） |
| 6. A 信息账（交叉引用） | 第一层消费路径草稿 | `model_information_ledger.yaml` | A（**不得覆盖** B 四态） |
| 7. 变体能力路径 | 第二层／第三层：原生头 → 目标 → 终点 → 任务 → 主指标 | `capability_paths.yaml`、`输出头到指标.md` | B |
| 8. 198 行模型资格 | 第二层／第三层不可变 `scope=model` 版本 | `model_eligibility.yaml`、`model_eligibility.parquet` | B |
| 9. 预期键 | 第二层／第三层 `planned_prediction_keys`；本步行数 0 | `planned_prediction_keys.yaml` | B |
| 10. 任务接通计划 | 第二层 `task_access_plan` | `task_access_plan.yaml` | B |
| 11. 原生覆盖 | 第三层各族合法范围另报 | `native_coverage.md` | B |
| 12. 正式信息账 | 第一层／第二层四态：`encoded`／`routing_only`／`ignored_by_model`／`required_missing` | `information_ledger.yaml` | B |
| 13. TFM 普通模型登记 | 承接 S09；本步无新内部材料 | `TFM普通模型登记.md`、`tfm_registry.yaml`、`TFM登记_S10.md` | B |
| 14. 创新审计 | 各层 S10 C1／C2 | `创新审计_S10.md` | A 的 C1 + B 的 C2 |
| 15. 步审计 | 各层 S10 C1／C2 机读；组数与 198 行复算 | `audits/S10_step_audit.yaml` | C 复算 |

本导航文件：`README.md`。

只读复算：`scripts/recount_s10_formal.py`（禁止写回 `_drafts/` 或 S09）。

草稿 snapshots 路径引用（不复制大文件）：`_drafts/A/snapshots/`、`_drafts/B/snapshots/`。小摘要：`snapshots/eligibility_summary.yaml`（从 B `cp`）。

工程试跑名单（DeepPrime、PRIDICT2、SimpleFixedReference）**不是**正式模型母集，也不是已验收主面板。

## 4. 草稿与正式文件关系

正式包选定一套文件名。`_drafts/` 仍保留为过程文件。A／B 约定交付物用 **`cp` 原样复制**，不改 YAML 科学裁定。C 只新建 README、创新审计、步审计、TFM 正式摘要、snapshots 导航，以及只读复算脚本。

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/panel_definitions.yaml` | 同名正式文件 | **原样 `cp`**。面板定义听 A |
| `_drafts/A/共同面板与专项面板.md` | 同名正式文件 | 听 A；空交集不放宽 |
| `_drafts/A/object_panel_membership.yaml` | 同名正式文件 | 听 A；规则行 + 计数，不是 17 万行已物化 |
| `_drafts/A/group_size_audit.md`、`audits/group_size_counts.yaml` | 同名正式文件 | 听 A；普查组数不是已验收 N |
| `_drafts/A/blocked_objects.md` | 同名正式文件 | 听 A |
| `_drafts/A/eligibility_model_scope.yaml` | 同名正式文件 | A 族占位规则；**198 行听 B** |
| `_drafts/A/model_information_ledger.yaml` | 同名正式文件 | **交叉引用**；四态听 B |
| `_drafts/A/数据侧创新审计草案.md` | `创新审计_S10.md` C1 | 与 C2 合并；草稿不改写 |
| `_drafts/B/capability_paths.yaml`、`输出头到指标.md` | 同名正式文件 | **原样 `cp`**。听 B |
| `_drafts/B/model_eligibility.yaml`、`model_eligibility.parquet` | 同名正式文件 | **198 行听 B**。parquet 是序列无关资格表，不是全库序列、不是 Feat8 |
| `_drafts/B/planned_prediction_keys.yaml`、`task_access_plan.yaml` | 同名正式文件 | 听 B；本步真实预测行数 0 |
| `_drafts/B/native_coverage.md` | 同名正式文件 | 听 B；不是共同面板 |
| `_drafts/B/information_ledger.yaml` | 同名正式文件 | **正式四态听 B** |
| `_drafts/B/TFM登记_S10.md` | `TFM登记_S10.md` + `TFM普通模型登记.md` + `tfm_registry.yaml` | 听 B；U01–U12 仍 unknown |
| `_drafts/B/模型侧创新审计草案.md` | `创新审计_S10.md` C2 | 与 C1 合并 |
| `_drafts/B/snapshots/eligibility_summary.yaml` | `snapshots/eligibility_summary.yaml` | 听 B 的计数摘要 |
| `_drafts/B/build_s10_draft_b.py` | **不复制** | 生成器会写回草稿；正式包禁止执行 |

根目录此前无提前落盘的同名正式件（仅 `_drafts/` 与本步 C 新建）。本步不覆盖、不删除草稿。

## 5. 硬默认（S10 必须保持）

- **C1／C2 decision** 只能是 **提案** 或 **未验证**。禁止支持／部分支持／不支持。  
- 共同面板事先合格对象 **0**，状态 **`empty_prequalified_intersection`**。不得用成功预测求交、放宽侧翼、hg38、公共 Tm、或把试跑三人组当母集，凑成非空主面板。  
- 可直接纳入 ≠ 已验收 ≠ `task_eligible=true`。见到 TP53 多候选组 ≠ B1 已成立。B1 仍是**需确定性恢复**。  
- TP53 B1 unfiltered 按 `decision_unit_id`、`N_g`＝去重 `candidate_id`：组 **3850**；`N_g≥2` **3740**；`N_g≥3` **3578**；`N_g≥5` **2599**；`N_g<3` **272**；`N_g<5` **1251**。这是**独立观察，不是已验收 N**。禁止 `min(k,N_g)`。k 报告 **[1, 3, 5]**。`δ` 为 **null**。多数阈值 **unset**。  
- 模型资格 **198** 行，`scope=model`，**33** 变体。`in_U`：true **47**／false **127**／unknown **24**。`in_R` true 只有 **3** 行。`in_S` 全 false。`task_eligible` 全 false。`C_task` 与 `C_end` 全是「未核定」。`native_run_claimed` 全 false。`verified_unseen` 使用数 **0**。  
- 那 3 行 `in_R`：两个 DeepPrime 变体 × ClinVar 来源内 B2（`package_materialized=false`，`primary_reason=asset_unavailable`）；`MinsePIE.relative_insertion` × INS（包已物化，仍 `asset_unavailable`）。`in_R` 表示合同级数据就绪，**不**表示权重已装、原生已跑，也**不**表示 Feat8 行已进入候选包。不要为此复制 Feat8。  
- TP53×DeepPrime：`in_U` true，`in_R` false，`input_reason=required_missing_wt74`，`primary_reason` 为空。不是 `data_missing`，不是能力外。  
- `data_missing` 只有 `PrimeNet.with_epigenetics` 的 **4** 行。传感器坐标不能当物理位点；Feat8 的 WT74 不是基因组位点。**不授权用 hg38 或源坐标填染色质；F3 仍关闭。**  
- Diverse B1：`endpoint_unidentifiable`，组数 **0**，不是工程缺口。不得放宽侧翼。  
- ClinVar→PRIDICT2：`exposure_disqualified`。不得当新监督或共同未见。  
- 缺权重是 `asset_unavailable`，不是 `intrinsic_capability_limit`。  
- MinsePIE ≠ B1／B2。results **40436** 与 screendata **27362** 禁止相加。不冻乘数。不仿射进绝对率。不写 z。  
- ClinVar 不是 PRIDICT2 新监督，不是共同未见。Feat8 未进目录。  
- 启发式 74 nt ≠ DeepPrime WT74。禁止 hg38 补侧翼。公共 Tm 不替换 DeepPrime 原生 Tm。60 nt sensor 被忽略 ≠ 74 nt 已恢复。  
- 455 行 `WT_sensor` 缺失不进合法传感器池，不要填序列。  
- HEK 与 K562 可带背景分列，不得校正掉细胞。禁止 `batch_corrected: true`。B3 不是净效应已证明。  
- backsub 不是新实验。PBS=13。HAP1 ≠ 原代 T。Easy-Prime 四行组件 ≠ 四个候选。  
- 两种零分列。Feat8／D16／Diverse 禁止共同 MAE。  
- 工程试跑 ≠ 正式母集。接口匹配 ≠ 科学兼容。  
- TFM ordinary unpublished；公开 `public_unavailable`；研究内 unknown；U01–U12 unknown。未知读取不得写成 `ignored_by_model`。  
- 零分母不适用；未知分母未核定；不填 0 或 100%。不报告可评覆盖百分比。  
- `fit_executed` 全部 **false**。需要拟合的桥接仍然未执行。

## 6. 未决项与 A／B 并置差异

面板／对象／组数／阻断听 A；变体路径／198 行资格／计划键／原生覆盖／四态信息账／TFM 听 B。下列差异**没有悄悄删除或升降级**。A 与 B **没有**「对象互相否定」要消掉的条款。

1. **共同面板标识。** A：`panel_id=PAN.S10.common.prequalified.v0`，`status=empty_prequalified_intersection`，事先合格对象 0。B 的资格表头：`panel_id=unassigned`，`members=[]`。两句都保留：A 给出空的事先合格共同面板定义；B 表示本步资格行尚未挂到已验收面板成员。正式：**面板定义听 A**；B 的 `unassigned` 不是把空交集改成非空，也不是另造主面板。  
2. **空交集的理由表述。** A：S09 快照上比较用固定模型组（含拟议母集与诊断三人组）事先合格交集为空——TP53×DeepPrime 为 `required_missing`，Diverse 该窗 0 组，MinsePIE 不进 B1／B2。B：本步 `in_R` 仅 3 个来源内切片（ClinVar×DeepPrime B2；MinsePIE INS），终点与对象不相交。两句都保留：都禁止把这 3 行写成「已经可以比所有模型」。  
3. **信息账。** A 写 `model_information_ledger.yaml`（族级预期，含 `required_missing`／`ignored_by_model`／「直接可用」等）。B 写 `information_ledger.yaml`，四态仅为 `encoded`／`routing_only`／`ignored_by_model`／`required_missing`。**正式四态听 B**。A 的文件只作交叉引用，不用 A 覆盖 B。  
4. **模型资格粒度。** A：`eligibility_model_scope.yaml` 用非空哨兵 `VARIANT_LIST_LISTEN_TO_B`，规则行不是逐变体×包已物化。B：33 变体 × 四包任务共 198 行。两句都保留：**198 行听 B**；A 的哨兵表示起草时变体清单听 B，不是空键互配。  
5. **TP53×DeepPrime 原因码。** A 数据侧写 `reason_code=required_missing`（不是 `data_missing`）。B 写 `input_reason=required_missing_wt74`，`primary_reason` 为空。两句都保留：都不是把整族划出 U，都禁止 hg38。正式资格行听 B。  
6. **MinsePIE 静态入口 vs `in_R`。** A：INS 静态输入「直接可用」，缺 `.sav` 记资产缺口。B：`in_R=true` 且 `primary_reason=asset_unavailable`。两句都保留：合同级数据就绪 ≠ 权重已装 ≠ 原生已跑。  
7. **工程试跑三人组。** A 允许诊断用 `MG.S10.diagnostic.trial_trio` 核对该三人组交集同样为空。B：工程试跑 ≠ 正式母集。两句都保留：诊断不等于已验收主面板。  
8. **HEK↔K562、sheet7、backsub、两种零、74 nt≠WT74、PBS=13、HAP1≠原代 T、公共 Tm、禁止共同 MAE。** 两边都保留，不删一句。  
9. **TFM。** 听 B：U01–U12 仍 unknown。未知读取不得写成 `ignored_by_model`。A 未改 TFM。  
10. **B「共同面板为空／未指定固定模型组」。** 保留为 B 起草时点（B 不裁定面板对象计数）。正式事先合格对象数听 A（0）。不是「面板未定义所以可以事后求交」。

## 7. 下一步 S11（本步不做）

S11 才做原生运行与输入输出验收。本步静态匹配不等于原生已复现。S13 才封存。需要拟合的桥接仍然未执行。本步不把「需要桥接」写成「已经桥接成功」。不把空共同面板写成已开放主分析。S 仍未取得，所以不报告可评覆盖百分比，不计算已填的 `C_task`／`C_end`。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付是否齐（第 3 节 15 类） | 是 |
| 是否改了 `_drafts/A/`、`_drafts/B/`、S01–S09、四份指南、架构图、可行性审计、baselines、其他成员 workspace | **否** |
| 是否把 `scope=model` 写回 S09 parquet | **否**（S09 三包 `scope` 仍只有 data） |
| 是否读取或引用目录名含「v1.0」的旧版存档 | 否 |
| 是否把 Feat8、xlsx 源表、`.pt/.pkl/.sav`、FASTQ、S09 全库 parquet 复制进 S10 正式目录 | 否（`feat8_copied=false`；仅复制 B 的序列无关资格 parquet） |
| 是否下载 SRA | 否 |
| 是否数值拟合、跑模型或 DataSAIL | 否 |
| 是否改写草稿或「修正」数字 | 否（`cp` 原样；C 只复算） |
| 是否把空交集凑成非空主面板 | 否 |
| 是否把普查组数写成已验收 N | 否 |
| 是否使用 `min(k,N_g)` | 否 |
| 是否把 MinsePIE 改名为 B1／B2、仿射进绝对率、写 z、冻乘数或相加行数当一个 N | 否 |
| 是否把 ClinVar 写成 PRIDICT2 新监督 | 否 |
| 是否把启发式 74 nt 写成 DeepPrime WT74 或用 hg38 补侧翼／填 455 行 | 否 |
| 是否用公共 Tm 替换 DeepPrime 原生 Tm | 否 |
| 是否把缺权重写成能力外 | 否 |
| 是否把 TFM 未知读取写成 ignored_by_model | 否 |
| 是否宣称原生已复现／任务合格／模型可比较／主分析已开放 | 否 |
| 是否报告已计算的 C_task／C_end 或可评覆盖％ | 否 |
| 是否把 F3 染色质写成已开放，或用 hg38／源坐标填表观 | 否 |
| S10 `decision` 是否均未写成支持 | 是（仅「提案」或「未验证」） |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（写后复验） |
| `fit_executed` 是否全部 false | 是 |
| `task_eligible` 是否全部 false | 是 |
| `batch_corrected` 是否全部 false | 是 |
| TFM U01–U12 是否升格 | 否（仍 unknown） |
| 是否 git commit | 否 |
| `protocol_id` | `PROT.S08.draft` |
| `eligibility_version` | `ELIG.S10.model.v0` |

### 复算计数（提案，非正式验收）

正式 YAML／S09 只读 parquet 由 `/Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python` + `yaml.safe_load` + pandas 再读，不是口头抄写。

| 对象 | 复算 | 权威 | 不是 |
|---|---:|---|---|
| 共同面板事先合格对象 | **0**；`empty_prequalified_intersection` | A | 不是非空主面板 |
| TP53 B1 unfiltered 组 | **3850** | A | 不是已验收 N |
| `N_g≥2` | **3740** | A | 见到多候选 ≠ B1 已成立 |
| `N_g≥3`／`N_g<3` | **3578**／**272** | A | 禁止 `min(k,N_g)` |
| `N_g≥5`／`N_g<5` | **2599**／**1251** | A | 不是已验收 N |
| `scope=model` 行 | **198**；33 变体 | B | 不是 S09 data 行覆盖 |
| `in_U` true／false／unknown | **47**／**127**／**24** | B | unknown 不删行 |
| `in_R` true | **3** | B | 不是权重已装／原生已跑 |
| `in_S` true | **0** | B | S 未取得 |
| `task_eligible` true | **0** | B | |
| `C_task`／`C_end` | 全「未核定」 | B | 不填 0 或 100 |
| `native_run_claimed` true | **0** | B | |
| `verified_unseen` 使用数 | **0** | B | Test／Fold 不自动产生 |
| `data_missing` | **4**（仅 PrimeNet.with_epigenetics） | B | 不授权 hg38 填染色质；F3 仍关闭 |
| Diverse `n_groups_ge2` | **0** | A | `endpoint_unidentifiable`，不是工程缺口 |
| MinsePIE results／screendata | **40436**／**27362** | A | 禁止相加 |
| S09 三包 `scope=model` | **0** | S09 只读 | 本步未写回 |
| `feat8_copied` | false | A 与 B | 只引用 sha256 |

更完整的逐条审计见 `audits/S10_step_audit.yaml`。
