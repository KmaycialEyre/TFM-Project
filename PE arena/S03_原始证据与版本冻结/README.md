# S03 原始证据与版本冻结（正式交付）

**步骤：** S03｜取得原始证据，固定来源和版本  
**状态：** 提案／未验证。本步不定稿任务 CO，不物化七表，不宣称任务合格、模型可比较或原生已复现。已哈希 ≠ 已解释观测。  
**整合：** Agent C 收束 `_drafts/A/`（数据证据包）与 `_drafts/B/`（模型资产包）。**数据身份、提供物、复用图、登录号听 A；模型完整方法、装载状态、环境、暴露分列听 B。** 任务 id 继续用 `S01.ST.*`。

## 1. 本步目的

对应 M01（来源资产基础）与 M05（模型证据包）。在恢复科学对象（S04）和定稿任务合同（S05）之前，把官方入口、缓存文件、登录号、资产摘要与装载探查固定成可回查清单。

四项状态必须分开，禁止压成一个 usable：

| 状态 | 本步允许的最高值 |
|---|---|
| 资源已登记 | 是（承接 S02；本步补资产身份） |
| 观测可解释 | 否（终点合同留给 S04） |
| 任务合格 | **否** |
| 模型可比较 | **否** |
| 原生已复现 | **否**（keys-only 也不构成复现） |

验收并集以四份执行指南的 S03 文字为准：总体（原始资产清单、来源关系图、可重建入口、缺失材料清单）；第一层（`source_asset_manifest`、逐文件／子实验审计、原生复用图、冲突与缺件）；第二层（`artifact_manifest`、环境说明、装载日志、参考资产、待补项）；第三层（资产清单、任务所需终点与暴露证据、原生参考、缺件表；缓存 vs live 分开）。

## 2. 只读输入（本步不改写）

S03 只读取、不修改下列已存在材料：

- 总体技术路线的 S03；第一层指南 S03／S03.1／S03.2；第二层指南 S03；第三层指南 S03；
- `S02_数据来源与模型注册/` 的注册表、TFM 登记与步审计（只读承接，不改 S01／S02 文件）；
- 可行性审计缓存与 `结果/source_manifest.csv`：只作**已审计范围与哈希对照**，范围保持原样；行数不是基准；缓存 ≠ 再分发许可；
- `_drafts/A/`、`_drafts/B/` 及其 `snapshots/`（正式文件用路径引用，不整目录复制）；
- 个人克隆 `workspace/wangheyi/external`：模型侧只读探查记录，**不是** PE Arena 冻结仓。

未打开、未引用 `v1.0（旧版存档，不需参考）`。未 git commit。未复制 Feat8、FASTQ、`.pt`／`.pkl` 进本目录。

## 3. 交付清单（四份指南 S03 验收并集）

| 类 | 覆盖的指南验收 | 正式文件 |
|---|---|---|
| 1. 原始资产清单 | 总体；第一层 `source_asset_manifest` | `source_asset_manifest.yaml`、`source_asset_manifest.csv` |
| 2. 逐文件／子实验审计 | 第一层 | `file_subexperiment_audit.md`、`.yaml`、`.csv` |
| 3. 来源关系／原生复用图 | 总体「来源关系图」；第一层原生复用图 | `native_reuse_graph.md` |
| 4. 可重建入口 | 总体 | `reconstructible_entries.md` |
| 5. 冲突与缺件 | 总体「缺失材料」；第一层冲突与缺件；第二层待补项 | `missing_and_conflicts.md` |
| 6. 模型资产清单 | 第二层 `artifact_manifest`；第三层资产清单 | `artifact_manifest.yaml`、`模型资产清单.md` |
| 7. 环境与装载 | 第二层环境说明、装载日志 | `environment_spec.md`、`load_probe_log.yaml`、`load_probe_log.md` |
| 8. 参考资产 | 第二层参考资产；第三层原生参考 | `reference_assets.md` |
| 9. 终点与暴露证据 | 第三层「任务所需终点与暴露证据」 | `exposure_and_endpoint_evidence.md` |
| 10. TFM 普通模型登记 | 承接 S02；本步无新内部材料 | `TFM普通模型登记.md`、`tfm_registry.yaml` |
| 11. 创新审计与步审计 | 各层 S03 C1／C2 | `创新审计_S03.md`、`audits/S03_step_audit.yaml` |

本导航文件：`README.md`。

草稿 snapshots 路径引用（不复制）：`_drafts/A/snapshots/`、`_drafts/B/snapshots/`。

工程试跑名单（DeepPrime、PRIDICT2.0、简单固定参照）**不是**正式模型母集。

## 4. 草稿与正式文件关系

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/source_asset_manifest.yaml/.csv` | 同名正式文件 | 数据身份原样承接；C 只加 `model_variant_crossref_ids` |
| `_drafts/A/file_subexperiment_audit.*` | 同名正式文件 | 逐文件事实听 A；权重交叉引用指向模型清单 |
| `_drafts/A/native_reuse_graph.md` | `native_reuse_graph.md` | 复用图听 A；PRJNA1211588／GSE253424 身份听 A |
| `_drafts/A/reconstructible_entries.md` | `reconstructible_entries.md` | 数据入口听 A；文末补模型重建入口（听 B） |
| `_drafts/A/missing_and_conflicts.md` | `missing_and_conflicts.md` 数据分区 | 与 B 模型待补分区并列，冲突不删 |
| `_drafts/A/数据侧创新审计草案.md` | `创新审计_S03.md` C1 | 与 C2 合并；decision 仅提案／未验证 |
| `_drafts/B/artifact_manifest.yaml` + `模型资产清单.md` | 同名正式文件 | 完整方法听 B；缓存脚本补 SHA-256；个人克隆 status 改为 `personal_clone_inspected_not_frozen` |
| `_drafts/B/environment_spec.md` | `environment_spec.md` | 听 B；未建容器 |
| `_drafts/B/load_probe_log.*` | 同名正式文件 | keys-only ≠ 原生复现 |
| `_drafts/B/reference_assets.md` | `reference_assets.md` | 听 B；本步无一变体升到官方函数层 |
| `_drafts/B/exposure_split_records.md` | `exposure_and_endpoint_evidence.md` 暴露分区 | 终点合同仍未恢复，指向 S04 |
| `_drafts/B/model_missing_items.md` | `missing_and_conflicts.md` 模型分区 | 缺件保留潜在资格 |
| `_drafts/B/模型侧创新审计草案.md` | `创新审计_S03.md` C2 | 与 C1 合并 |
| S02 `TFM普通模型登记.md` / `tfm_registry.yaml` | 本目录同名 | 承接 S02；本步无新内部材料，U01–U12 仍 unknown |

`_drafts/` 仍保留为过程文件。正式包**不是**草稿 snapshots 的再打包。

## 5. 硬默认（S03 必须保持）

- **四项状态分开。** 已登记 ≠ 可解释 ≠ 任务合格 ≠ 模型可比较 ≠ 原生已复现。
- **可行性审计已审计范围保持原样。** 不外推成全来源已取证。行数不是基准。
- **缓存 ≠ 再分发许可。** 个人克隆 ≠ PE Arena 冻结仓。可行性审计缓存 ≠ 个人克隆。
- **硬限制不是缺下载：** Diverse 保守全窗口 0 多候选组；MinsePIE ≠ B2；ClinVar 不能当 PRIDICT2.0 新监督／共同未见；TP53 单基因；OptiPrime PBS=13；Herger HAP1 ≠ 原代 T。
- **S03 相关 claim 的 decision** 只能是 **提案** 或 **未验证**。
- **T01–T15** 不是 `task_id`。四个可行性审计研究族不是全领域。工程试跑 ≠ 正式母集。
- PE6／PE7／PE8 **编辑器实验来源** 与 DeepPrime6／DeepPrime7 **预测仓库** 是不同对象。
- 预测列、PEGG_score、ClinVar 致病分类、BE 效率不得填补缺失 PE 测量。
- 已哈希 ≠ 已解释观测。终点／产物／`endpoint_contract` 留给 S04。

## 6. 未决项与 A／B 并置差异

科学身份与登录号以 A 为准；方法是否完整、装载与暴露以 B 为准。下列差异**没有悄悄删除**。

1. **权重在哪。** A：「权重不在数据侧完成」。B：在个人克隆 `workspace/wangheyi/external` 做了 keys-only 与部分 SHA-256。正式：数据清单不把个人克隆当冻结仓；模型清单可引用「个人克隆只读探查」，`acquisition_status=personal_clone_inspected_not_frozen`，与可行性审计缓存分开。禁止写成「PE Arena 已冻结权重」。
2. **DeepPrime6／7。** S02 记空壳／稀疏；B 说 2026-09-17 live README 已非空壳，但仍不是原版 DeepPrime，权重未取回。正式保留分叉：**live 描述可变 ≠ 资产已取得 ≠ 原版 DeepPrime**。
3. **TRIP／位置模型。** A：sheet 12 ≠ 完整实际整合 LUT。B：ePRIDICT 轨道未下载。两边一致：位置／染色质转换暂停。
4. **PRJNA1211588。** A 已核到 Sousa 2025 AHC／ATP1A3 in vivo PE（Broad）；OptiPrime 派生复用（R024），**不新开** `source_family`。`A.ENTRY.024` 的 `official_url` 仍残留 S02「原生元数据未在本轮核完」字样，与 `notes`／`reconstructible_entry` 不一致。**身份听从 notes 与复用图，不改 A 草稿。** 原生若要独立接入须另走 S02。
5. **GSE253424。** A：K562 small RNA-seq + PE7 mRNA-seq，related to GSE255003，**不是 pegRNA HT**。文件未取。
6. **PRIDICT2 仓库名。** A 钉 `uzh-dqbm-cmi/PRIDICT2` HEAD `c133c35e`；B live 另写 `pinellolab/pridict2` 同一提交 SHA。是否镜像未字节验收。数据登录号听 A；模型 live 入口听 B。
7. **A.GIT.007。** A 把 PrimeNet HEAD `820e0db` 记在 `SF.DEEPPE.KIM2021` 下；B 把 PrimeNet 当独立模型族。数据身份听 A（PrimeNet processed／重训不增实验）；模型完整方法听 B（PrimeNet ≠ DeepPE 原版）。
8. **个人克隆 `.pt` vs genet-models blob** 字节是否相同：unknown（B）。
9. **`mean.csv` vs `mean_231124.csv`** 列名不同、数值观察相同：未用官方函数验收（B）。GenET `exp(mean)-1` vs 论文 softplus：入口未冻结。
10. **PrimeNet.pth** 个人克隆 zip 损坏；官方 GitHub 仍为重建入口。损坏副本不得冒充已装载。
11. **P0／P1 登录号已冻 ≠ 文件齐。** Herger Zenodo 超时、PE7 矩阵、CFTR counts、UtPE XLSX、FineTune run 映射、TRIP LUT、DeepPE 自身 SRA 等仍缺。
12. **终点合同。** 第三层所需 `endpoint_contract` 本步未恢复。sheet／列角色已冻，测量含义留给 S04。

无未消除的「登录号互相否定」或「提供物互相否定」。上述是并置差异或草稿残留字样。

## 7. 下一步 S04（本步不做）

S04｜逐来源恢复科学对象与测量含义：靶序列、实际构建、目标产物、spacer／PBS／RTT、`endpoint_contract_id`（分子、分母、产物窗口、背景扣除、时间点、筛选与聚合）。本步不把「已哈希」写成「已解释观测」。不定稿 CO，不物化七表，不跑官方查询当科学测试。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付是否齐（第 3 节 11 类） | 是 |
| 是否改了任何已存在文件（含 `_drafts/A/`、`_drafts/B/`、S01、S02、可行性审计缓存） | **否** |
| 是否读取或引用 v1.0 目录 | 否 |
| 是否把草稿 snapshots 整目录复制成新大包 | 否（路径引用） |
| 是否把 Feat8 或 `.pt/.pkl` 复制进 S03 | 否 |
| 是否把四个审计研究族写成全领域 | 否 |
| 是否把行数写成已验收基准 | 否 |
| 是否把缓存写成再分发许可 | 否 |
| 是否把个人克隆写成 PE Arena 冻结仓／已冻结权重 | 否 |
| 是否把硬限制写成缺下载 | 否 |
| 是否宣称原生已复现／任务合格／模型可比较 | 否 |
| S03 `decision` 是否均未写成支持 | 是（仅「提案」或「未验证」） |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（写后复验，见步审计 `self_check`） |
| 工程试跑名单是否升格正式母集 | 否 |
| 是否 git commit | 否 |

更完整的逐条审计见 `audits/S03_step_audit.yaml`。
