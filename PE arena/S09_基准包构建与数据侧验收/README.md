# S09 基准包构建与数据侧验收（正式交付）

**步骤：** S09｜构建基准包并完成数据侧验收  
**状态：** 提案／未验证。本步是**数据侧候选版本**，**不是**已封基准，**不是**共同面板，**不是** S13 封存。不报告 `C_task`／`C_end`。全部 `task_eligible=false`。`panel_id=unassigned`。`fit_executed=false`。`batch_corrected=false`。`protocol_id=PROT.S08.draft`。  
**整合：** Agent C 收束 `_drafts/A/`（物化包、数量链、E1、E2、缺件）与 `_drafts/B/`（交接 schema、权限、固件、标签使用、接通缺口、TFM）。

- **物化包、数量链、E1、E2 听 A**（`_drafts/A/`）。三个包原样复制到正式 `packages/`：`BM.S09.cand.TP53.D16/v0`、`BM.S09.cand.INS.MinsePIE/v0`、`BM.S09.cand.Diverse.B1/v0`。  
- **交接 schema、权限、固件、标签使用规则、接通缺口、TFM 听 B**（`_drafts/B/`）。固件仍是合成例，不是真实模型分数。  
- A 与 B 若用词并置，两句都保留（第 6 节），不要升级或删除。  

`scientific_task_id` 仍为 `S01.ST.*`。`S05.TS.*` 只是 `task_spec_id`。T01–T15 不是 `task_id`。本步 `scope` 只有 **data**；`scope=model` 行数 **0**。可直接纳入 ≠ 已验收。

本目录只含**新建**正式文件与从草稿 `cp` 的副本。`_drafts/` 一字不改。未读旧版存档。未 git commit。未复制 Feat8、xlsx 源表、`.pt`／`.pkl`／`.sav`、FASTQ。允许复制草稿里已经生成的派生 parquet。未数值拟合。未跑模型或 DataSAIL。未下载 SRA。

## 1. 本步目的

对应总体／第一层／第二层／第三层执行指南的 S09 并集：把已冻结规则物化成 **数据侧候选包**，做数量链、E1 抽查、E2 结论（未拟合的桥接保持分层），并冻结交接权限、七表 schema、空键拦截、标签使用账与可见范围。书面合同优于架构图勾选。

- **总体：** 物化七表、数据侧验收、权限与 schema。  
- **第一层：** 数量链、E1、E2（确定性边在包内复算；需要桥接的边保持未拟合）。  
- **第二层：** 交接 schema、空键、标签账、推理／评分／训练可见范围。  
- **第三层：** 候选包、来源信息仍缺失 ∥ 执行器尚未接通分别归因。

本步不宣称基准已验收、主分析已开放、模型可比较、原生已复现、学习已获益。工程试跑 ≠ 正式母集。接口匹配 ≠ 科学兼容。个人克隆不是冻结仓。

## 2. 只读输入（本步不改写）

S09 只读取、不修改下列已存在材料：

- 总体技术路线的 S09；S10 只读边界（评价资格／面板），本步不执行；  
- 第一层指南 S09；第二层指南 S09；第三层指南 S09；  
- `S01_科学问题贡献与任务草案/`、`S02_数据来源与模型注册/`、`S03_原始证据与版本冻结/`、`S04_科学对象与测量含义/`、`S05_任务CO与任务合同/`、`S06_来源任务资格与基准成立审计/`、`S07_协调规则特征与桥接设计/`、`S08_冻结划分暴露预算指标与审计分母/`（只读承接，不改 S01–S08 文件）；  
- 可行性审计缓存与结果数字：只作**哈希与风险索引**，**不是**已验收基准；56／56／54 不是已验收配对数；  
- `_drafts/A/`、`_drafts/B/` 及其 `snapshots/`（正式文件用 `cp` 复制约定交付物；snapshots 路径引用，不整目录再打包）；  
- 个人克隆：模型侧只读引用，**不是** PE Arena 冻结仓。

未打开、未引用目录名含「v1.0」的旧版存档。未 git commit。未复制 Feat8、xlsx 源表、FASTQ、`.pt`／`.pkl`／`.sav` 进本目录。未下载 SRA。未数值拟合。未跑模型或 DataSAIL。

Feat8 只作 lineage 引用：sha256 `7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263`，100178352 字节，`feat8_copied=false`。

## 3. 交付清单（四份指南 S09 验收并集）

| 类 | 覆盖的指南验收 | 正式文件 | 权威 |
|---|---|---|---|
| 1. 三个数据侧候选包 | 总体物化七表；第三层候选包 | `packages/BM.S09.cand.TP53.D16/v0/`、`packages/BM.S09.cand.INS.MinsePIE/v0/`、`packages/BM.S09.cand.Diverse.B1/v0/` | A（原样 `cp`） |
| 2. 数量与排除账 | 第一层数量链 | `数量与排除账.md`、各包 `audits/quantity_chain.parquet` | A |
| 3. E1 抽查 | 第一层 E1 | `E1抽查.md`、`audits/e1_checks.parquet` | A |
| 4. E2 兼容 | 第一层 E2 | `E2兼容报告.md`、`audits/measurement_compatibility_report.parquet` | A |
| 5. 来源缺件 | 第一层缺件／非第五个全库包 | `来源缺件账.md` | A |
| 6. 身份冲突记录 | 全量构建若发现冲突须修订开发版本 | `audits/identity_conflict_log.md` | A |
| 7. 七表 schema | 第二层／第三层列、粒度、基数、禁列、scope | `seven_table_schema.yaml` | B |
| 8. 权限与可见范围 | 第二层推理／评分／训练；挂载隔离 | `权限与可见范围.md` | B |
| 9. 工程记录 schema | 第二层 `request_mapping`／`input_validation` | `request_mapping_schema.yaml`、`input_validation_schema.yaml` | B |
| 10. 标签使用规则 | 第一层／第二层获取一次、用途分列、Q 不进训练 | `label_usage_rules.yaml` | B |
| 11. 合成固件 | 空键拦截、泄漏拒绝、失败不填零、指标人工例 | `fixtures/` | B |
| 12. 接通与缺口 | 来源信息仍缺失 ∥ 执行器尚未接通 | `接通与缺口.md` | B |
| 13. TFM 普通模型登记 | 承接 S08；本步无新内部材料 | `TFM普通模型登记.md`、`tfm_registry.yaml`、`TFM登记_S09.md` | B |
| 14. 创新审计 | 各层 S09 C1／C2 | `创新审计_S09.md` | A 的 C1 + B 的 C2 |
| 15. 步审计 | 各层 S09 C1／C2 机读；正式 parquet 复算 | `audits/S09_step_audit.yaml` | C 复算 |

本导航文件：`README.md`。

构建脚本副本：`scripts/build_s09_data_candidate_packages.py`（**禁止执行**：硬编码写入 `_drafts/A/`；正式副本已加拒绝）。只读复算：`scripts/validate_s09_packages.py`（已指向正式 `packages/`）。

草稿 snapshots 路径引用（不复制）：`_drafts/A/snapshots/`、`_drafts/B/snapshots/`。

工程试跑名单（DeepPrime、PRIDICT2.0、简单固定参照）**不是**正式模型母集。

## 4. 草稿与正式文件关系

正式包选定一套文件名。`_drafts/` 仍保留为过程文件。三个物化包及 A／B 约定交付物用 **`cp` 原样复制**，不改 parquet、不改科学裁定。C 只新建 README、创新审计、步审计、TFM 正式摘要，并给正式目录中的构建脚本加拒绝执行。

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/packages/BM.S09.cand.TP53.D16/v0/` | `packages/BM.S09.cand.TP53.D16/v0/` | **原样 `cp`**。听 A |
| `_drafts/A/packages/BM.S09.cand.INS.MinsePIE/v0/` | `packages/BM.S09.cand.INS.MinsePIE/v0/` | **原样 `cp`**。听 A |
| `_drafts/A/packages/BM.S09.cand.Diverse.B1/v0/` | `packages/BM.S09.cand.Diverse.B1/v0/` | **原样 `cp`**。听 A |
| `_drafts/A/数量与排除账.md` | 同名正式文件 | 听 A；普查计数不是已验收 N |
| `_drafts/A/E1抽查.md` | 同名正式文件 | 听 A；E1 门槛未宣布已过 |
| `_drafts/A/E2兼容报告.md` | 同名正式文件 | 听 A；`fit_executed=false` |
| `_drafts/A/来源缺件账.md` | 同名正式文件 | 听 A；Feat8 只引用哈希 |
| `_drafts/A/audits/*` | `audits/`（不含本步 `S09_step_audit.yaml`） | 派生 parquet／json／冲突记录原样复制 |
| `_drafts/A/scripts/build_s09_data_candidate_packages.py` | `scripts/` | 副本禁止执行，以免改写草稿 |
| `_drafts/A/数据侧创新审计草案.md` | `创新审计_S09.md` C1 | 与 C2 合并；草稿不改写 |
| `_drafts/B/seven_table_schema.yaml` 等四份 YAML | 同名正式文件 | **schema／规则听 B**。原样 `cp` |
| `_drafts/B/权限与可见范围.md`、`接通与缺口.md` | 同名正式文件 | 听 B |
| `_drafts/B/fixtures/` | `fixtures/` | 合成固件原样 `cp`；**不要**在草稿上跑固件（会写回 parquet） |
| `_drafts/B/TFM登记_S09.md` | `TFM登记_S09.md` + `TFM普通模型登记.md` + `tfm_registry.yaml` | 听 B；U01–U12 仍 unknown |
| `_drafts/B/模型侧创新审计草案.md` | `创新审计_S09.md` C2 | 与 C1 合并 |

根目录此前无提前落盘的同名正式件（仅 `_drafts/`）。本步不覆盖、不删除草稿。

## 5. 硬默认（S09 必须保持）

- **C1／C2 decision** 只能是 **提案** 或 **未验证**。禁止支持／部分支持／不支持。  
- 本步是数据侧候选版本，不是已封基准，不是共同面板，不报告 `C_task`／`C_end`。  
- 可直接纳入 ≠ 已验收基准 ≠ 主分析已开放 ≠ `task_eligible=true`。见到 TP53 多候选组 ≠ B1 已成立。B1 保持需确定性恢复。  
- Diverse 保守完整窗口 B1 多候选组为 **0**，该窗选优指标与随机闭式都无定义，不得放宽侧翼凑组。B2／B3 的「可直接纳入」是未重解析的资格引用，不是已验收；B3 不是净效应已证明。  
- MinsePIE ≠ B1／B2。percIns 只挂 INS。不冻乘数。不仿射进绝对率。不写 z。results 与 screendata 行数禁止相加当一个 N。`row_counts_must_not_be_added_across_views=true`。禁止把 67798 写成一个已验收 N。  
- ClinVar 不是 PRIDICT2 新监督，不是共同未见。Feat8 未进目录。  
- 两种零分列：`AMB.DP.ZERO` ≠ `BLK.TP53.ZERO`。`peg_0` 不是实测零。  
- 启发式 74 nt ≠ DeepPrime WT74。禁止 hg38 补侧翼。`deepprime_wt74_status` 全是 `required_missing`。`heuristic_74nt_written` 全 false。`public_Tm_injected` 全 false。wt74 序列空。  
- TP53 `WT_sensor` 长度 60 的有 112876 行；另外 455 行值为字符串 `"None"`（parquet 中为 Python `NoneType`，`pandas.astype(str)` 后为 `"None"`）且 `in_design=false`。这不是 4 nt 生物传感器，不要用 hg38 或任何序列去填。不要「修正」parquet。  
- PBS=13；Herger HAP1 ≠ 原代 T。Easy-Prime 四行组件 ≠ 四个候选。  
- HEK 与 K562 可带背景分列，不得校正掉细胞。  
- sheet7 比值 ≠ reporter≡内源。56／56／54 是风险索引。  
- 公共 Tm 不替换原生 Tm。校准不修分母。  
- 禁止共同 MAE。Feat8／D16／Diverse 百分数分列。  
- 禁止 `batch_corrected: true`。`fit_executed` 全部 **false**。需要拟合的桥接仍然未执行。  
- 普查计数不是已验收 N（12445 只是敏感性；3740／3054 不是已验收 N；27362／40436 不是训练规模，也不得相加）。  
- 工程试跑 ≠ 正式母集。不宣称原生已复现。  
- TFM ordinary unpublished；公开 `public_unavailable`；研究内 unknown；U01–U12 unknown。未知读取不得写成 `ignored_by_model`。  
- 零分母不适用；未知分母未核定；不填 0 或 100%。  
- 缺权重不得变成能力外。adapter 未写 ≠ 数据不合格。  
- 固件数字 **20／20／27.5／−7.5** 只验证指标，不代表任何模型，不是本步正式评分。  
- k 报告 [1, 3, 5]；`N_g<k` 不适用，禁止 `min(k,N_g)`。`δ` 为 **null**。多数阈值 **unset**。  
- D16 backsub 是同一测量的标签版本，不是新实验，不升格 B1。R1 零对齐差异不要抹平。  
- 一观测多任务关系，不是两次独立实验。  
- `scope=data` 无模型 ID 是正常粒度。本步禁止任何 `scope=model` 行。  

## 6. 未决项与 A／B 并置差异

物化包／数量链／E1／E2 听 A；交接 schema／权限／固件／标签账／接通缺口／TFM 听 B。下列差异**没有悄悄删除或升降级**。A 与 B **没有**「对象互相否定」要消掉的条款。

1. **物化 vs B 草稿职责边界。** A 已物化三个 `scope=data` 候选包。B 的 schema／固件草稿写「本步不物化 TP53／MinsePIE 全库（Agent A）」「非交付：真实七表物化」。两句都保留：B 说的是 B 目录职责与合成固件，不是否定 A 的包。正式：包听 A；schema／固件听 B。  
2. **`benchmark_id`。** A 包为 `BM.S09.cand.*`。B 的 TFM 仍占位 `BM.S05.draft`（承接 S08 协议占位）。两句都保留：候选包标识 ≠ S08 协议占位；占位 ≠ 已封数据包。`audits/identity_conflict_log.md` 已记录这不是互相否定的实验身份。  
3. **可直接纳入 vs `task_eligible`。** A 的 TP53 eligibility `match_state` 有「可直接纳入」86022。B 强制 `task_eligible` 不得 true。两句都保留：可直接纳入 ≠ 已验收 ≠ `task_eligible=true`。Diverse B2／B3 的「可直接纳入」是未重解析的资格引用，不是已验收。  
4. **真实核回 vs 合成固件。** A：`obs.TP53.D16.R1.unfiltered.peg_2` aligned=1431、correct=23、corr_perc≈1.607。B：人工例最佳所选 20、后悔 20、随机期望 27.5、相对随机收益 −7.5，只验证指标。不得混成同一成绩。  
5. **真实派生 parquet vs 合成 fixtures。** A 的 `packages/` 是来源派生表。B 的 `fixtures/` 是合成例。固件通过 ≠ 任务合格已验收。  
6. **B「未调查：真实来源七表行数（Agent A）」。** 保留为 B 起草时点（B 不裁定行数）。正式数量链听 A，由 C 对正式 parquet 复算。不是「行数未知」。  
7. **MinsePIE。** A：`sealed_truth` 67798 = results 40436 + screendata 27362，分视图，禁止相加当一个 N。B：MinsePIE ≠ B1／B2。两句都保留。  
8. **Diverse。** A：显式阻断包，保守窗当前不合格，未重解析大表，未放宽侧翼。B：组数 0 时指标无定义，不得用桥接凑组。两句都保留。  
9. **HEK↔K562、sheet7、backsub、两种零、74 nt≠WT74、PBS=13、HAP1≠原代 T、公共 Tm、禁止共同 MAE。** 两边都保留，不删一句。  
10. **TFM。** 听 B：U01–U12 仍 unknown。未知读取不得写成 `ignored_by_model`。A 未改 TFM。  
11. **`WT_sensor` 455 行。** 抽查写字符串 `"None"` 且 `in_design=false`。正式复算：parquet 中为 Python `NoneType`，`astype(str)` 后为 `"None"`，`in_design=false`，长度 60 的有 112876 行。两句都保留。不要用序列去填，不要改 parquet。  

## 7. 下一步 S10（本步不做）

S10 才在**新的评价资格版本**增加 `scope=model` 并生成面板；**不覆盖**这些 `scope=data` 行。S11 才做原生运行。S13 才封存。需要拟合的桥接仍然未执行。本步不把「需要桥接」写成「已经桥接成功」。不把数据侧候选包写成已封基准或共同面板。不报告 `C_task`／`C_end`。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付是否齐（第 3 节 15 类） | 是 |
| 是否改了 `_drafts/A/`、`_drafts/B/`、S01–S08、四份指南、架构图、可行性审计、baselines、其他成员 workspace | **否** |
| 是否读取或引用目录名含「v1.0」的旧版存档 | 否 |
| 是否把 Feat8、xlsx 源表、`.pt/.pkl/.sav`、FASTQ 复制进 S09 正式目录 | 否（`feat8_copied=false`） |
| 是否下载 SRA | 否 |
| 是否数值拟合、跑模型或 DataSAIL | 否 |
| 是否改写草稿 parquet 或「修正」数字 | 否（`cp` 原样；C 只复算） |
| 是否把可直接纳入写成已验收基准／主分析已开放／`task_eligible=true` | 否 |
| 是否把普查组数或 67798／339993 写成已验收 N | 否 |
| 是否把 Diverse 0 组靠放宽侧翼或桥接凑成 B1 | 否 |
| 是否把 MinsePIE 改名为 B1／B2、仿射进绝对率、写 z、冻乘数或相加行数当一个 N | 否 |
| 是否把 ClinVar 写成 PRIDICT2 新监督 | 否 |
| 是否把启发式 74 nt 写成 DeepPrime WT74 或用 hg38 补侧翼／填 455 行 | 否 |
| 是否把两种「零」混成一种 | 否 |
| 是否用公共 Tm 替换 DeepPrime 原生 Tm | 否 |
| 是否只保留 HEK 两句中的一句 | 否（两句都保留） |
| 是否把 sheet7 比值写成 reporter≡内源 | 否 |
| 是否把 backsub 写成新实验或升格 B1 | 否 |
| 是否抹平 R1 零对齐 6386≠5934 | 否 |
| 是否把一观测多任务写成两次独立实验 | 否 |
| 是否把 TFM 未知读取写成 ignored_by_model | 否 |
| 是否宣称原生已复现／任务合格／模型可比较 | 否 |
| 是否生成共同面板或 `scope=model` 行 | 否（0 行） |
| 是否报告已计算的 C_task／C_end | 否 |
| 是否把固件 20／20／27.5／−7.5 写成模型成绩 | 否 |
| S09 `decision` 是否均未写成支持 | 是（仅「提案」或「未验证」） |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（写后复验） |
| `fit_executed` 是否全部 false | 是 |
| `task_eligible` 是否全部 false | 是 |
| `scope` 是否只有 data | 是 |
| TFM U01–U12 是否升格 | 否（仍 unknown） |
| 是否 git commit | 否 |
| `protocol_id` | `PROT.S08.draft` |
| `panel_id` | `unassigned` |

### 复算计数（提案，非正式验收）

正式 parquet 由 `/Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python` + pandas 再读，不是口头抄写。

| 对象 | 复算 | 权威 | 不是 |
|---|---:|---|---|
| TP53 `task_manifest` | **339993** = B2 170679 + B1 169314 | A | 不是两次独立实验；unique observation **170679** |
| TP53 `sealed_truth` | **170679** = unfiltered 86022 + backsub 84657 | A | 不是已验收 N |
| TP53 `eligibility` | **341358**；scope 只有 data | A | `task_eligible` 全 false |
| TP53 `match_state` | 需确定性恢复 **253971**／可直接纳入 **86022**／当前不合格 **1365** | A | 可直接纳入 ≠ 已验收 |
| TP53 `model_inputs` | **113331**；无效率列 | A | 不是已编码 DeepPrime |
| TP53 `WT_sensor` 长度 60 | **112876** | A | 不是 WT74 |
| TP53 `WT_sensor` `"None"` 且 `in_design=false` | **455** | A | 不是 4 nt 传感器；禁止序列填补 |
| `deepprime_wt74_status=required_missing` | **113331**／113331 | A | 不是数据缺失 |
| `heuristic_74nt_written=false` | **113331**／113331 | A | |
| `public_Tm_injected=false` | **113331**／113331 | A | |
| wt74 序列非空 | **0** | A | |
| peg_2 aligned／correct／corr_perc | **1431**／**23**／**1.607267645003494** | A | 不是固件成绩 |
| backsub `peg_2` `derived_from` | `obs.TP53.D16.R1.unfiltered.peg_2` | A | 不是新实验 |
| R1 零对齐 unfiltered／backsub | **6386**／**5934** | A | 已知未消解，未删行 |
| MinsePIE `sealed_truth` | **67798** = results 40436 + screendata 27362 | A | 禁止相加当一个已验收 N |
| MinsePIE `row_counts_must_not_be_added_across_views` | 全 true | A | |
| MinsePIE 仿射／冻乘数／写 z | 全 false | A | |
| Diverse 七表 | 1／1／1／3／1／1／3 | A | 阻断包，不是空文件冒充覆盖 |
| Diverse `n_groups_ge2` | **0** | A | 不得凑组 |
| `scope=model` 行 | **0** | A 与 B | S10 才在新版本增加 |
| `feat8_copied` | false | A | 只引用 sha256 |
| E2 `fit_executed` | 全 false；边 10（可确定对应 3／需要桥接 3／分别评价 4） | A | 需要桥接 ≠ 已经桥接 |
| 固件指标例 | 20／20／27.5／−7.5 | B | 只验证指标 |

更完整的逐条审计见 `audits/S09_step_audit.yaml`。
