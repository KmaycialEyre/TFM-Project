# S01 科学问题、贡献与任务草案（正式交付）

**步骤：** S01｜先确定科学问题、贡献和首批任务草案  
**状态：** 提案／未验证。本步不把任何 C1／C2 主张写成「支持」。  
**整合：** Agent C 收束 `_drafts/A/`（科学）与 `_drafts/B/`（模型）。科学任务定义听 A；模型能力、输出合同与预测前信息边界听 B。

## 1. 本步目的

为三层共同确定研究目标（对应 M03、M11；模型侧同时服务 M05）。先写清「固定什么、允许改变什么、预测前知道什么、怎样测量成功」。将 C1 拆成表示正确、基准有效、新增信息可用、学习收益四级；将 C2 拆成合法可达、比较可信、建议有用三级。每条主张必须有可失败对照、参照和失败后仍可保留的结论。

首批以 **B1 固定同一精确编辑的候选选择**、**B2 匹配终点的精准编辑结果预测** 为主候选；B3–B5 为轴情景；B6／B7／插入专项／功能／筛选／细胞比例为扩展登记；R0 是接入核验，**不是新泛化**。主任务最终范围由 S06—S10 裁定，S01 不承诺全场景总榜。

验收并集以四份执行指南的 S01 文字为准，不以架构图 Task A–E、IID、zero-shot 或模型×任务勾选为准。

## 2. 只读输入（本步不改写）

S01 只读取、不修改下列已存在材料：

- 总体技术路线与三份分层执行指南的 **S01 验收**（任务草案、贡献—证据表、输入／结果边界、TFM 普通模型登记、模型侧需求、简单固定参照、参照与结论范围）；
- 架构图仅作三层定向，勾选不入库为能力；
- 可行性审计只作**约束与风险登记**，行数／组数／窗口恢复不是已验收基准；
- `_drafts/A/`、`_drafts/B/` 过程草稿（保留，不覆盖）。

本步正式文件不使用任何旧版存档目录。

## 3. 交付清单（四份指南 S01 验收并集）

六类均已齐：

| 类 | 覆盖的指南验收 | 正式文件 |
|---|---|---|
| 1. 科学问题与贡献边界 | 总体／第三层「少量主要问题」；C1 四级与 C2 三级 | `科学问题与贡献边界.md` |
| 2. 贡献—证据表 | 总体／第一层／第二层／第三层 | `claim_evidence_plan.yaml`、`claim_evidence_plan.csv`、`模型侧贡献证据表.yaml` |
| 3. 首批任务草案与任务卡 | 总体／第一层；任务 id 为 `S01.ST.*` | `首批任务草案.md`、`task_cards.yaml` |
| 4. 预测前信息边界 | 总体「输入／结果边界」；第一层 | `预测前信息边界.md` |
| 5. 模型侧需求与 TFM 登记 | 第二层；TFM=ordinary unpublished baseline | `模型侧任务需求.md`、`TFM普通模型登记.md`、`tfm_registry.yaml` |
| 6. 参照、失败出口与步审计 | 第二层简单固定参照；第三层参照与结论范围；统一审计字段 | `参照与失败后结论.md`、`简单固定参照.md`、`audits/S01_step_audit.yaml` |

本导航文件：`README.md`。

### 3.1 任务 id（听 A，不用审计 T01）

| scientific_task_id | 族 | 状态 |
|---|---|---|
| `S01.ST.B1.exact_edit_candidate_selection` | B1 | 主候选 |
| `S01.ST.B2.matched_endpoint_precise_edit_prediction` | B2 | 主候选 |
| `S01.ST.B3.cross_cell_editor_source_regime` | B3 | 轴情景 |
| `S01.ST.B4.fixed_support_information_budget` | B4 | 轴情景 |
| `S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime` | B5 | 轴情景 |
| `S01.ST.B6.product_purity` | B6 | 扩展 |
| `S01.ST.B6.offtarget_risk` | B6 | 扩展 |
| `S01.ST.B7.scheme_or_ngRNA_selection` | B7 | 扩展 |
| `S01.ST.INS.relative_insertion_abundance` | 插入专项 | 扩展；不得改名为 B2 |
| `S01.ST.FUNC.functional_recovery` | 功能 | 扩展，不晋升主任务 |
| `S01.ST.SCREEN.enrichment_or_dropout` | 筛选 | 扩展，不晋升主任务 |
| `S01.ST.CELL.edited_cell_fraction` | 细胞比例 | 扩展，不晋升主任务 |
| `S01.ST.R0.native_replay_access_check` | R0 | 接入核验，不是新泛化 |

Track A／Track B 是执行赛道；B-data／B-method／B-feature 是学习用途；均不得与 B1–B7 混名。可行性审计 `review_case_id`（T01—T15）只出现在约束引用里。

## 4. 草稿与正式文件关系

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/科学问题与贡献边界.md` | `科学问题与贡献边界.md` | 主旨保留；补模型侧交叉引用 |
| `_drafts/A/claim_evidence_plan.yaml` | `claim_evidence_plan.yaml` 及 csv | claim_id 与 decision 保留；补 `evidence_level: feasibility` |
| `_drafts/A/首批任务草案.md` + `task_cards.yaml` | 同名正式文件 | 保留 `S01.ST.*`；填入 B 的输出合同与信息边界 |
| `_drafts/A/参照与失败后结论.md` | `参照与失败后结论.md` | 与 B 的简单固定参照合成对照表 |
| `_drafts/B/模型侧任务需求.md` | `模型侧任务需求.md` | 主旨保留；挂上 `S01.ST.*` |
| `_drafts/B/预测前信息边界.md` | `预测前信息边界.md` | 主旨保留；按任务卡衔接 |
| `_drafts/B/TFM普通模型登记.md` + `tfm_registry.yaml` | 同名正式文件 | 全部关键能力 `unknown`；`not_imported_from_figure` |
| `_drafts/B/简单固定参照.md` | `简单固定参照.md`（细则）+ 写入参照合成文件 | 互链，不两套打架 |
| `_drafts/B/模型侧贡献证据表.yaml` | `模型侧贡献证据表.yaml` | 旧 `C1_representation_only` 等改映射到 A 的 `C1.L*`／`C2.L*` |

`_drafts/` 仍保留为过程文件，正式文件不覆盖草稿。

## 5. 硬默认（S01 必须保持）

- **TFM：** ordinary unpublished baseline；可执行／可学习／暴露／资产一律 `unknown`；图勾选 `not_imported_from_figure`；无专属通道或胜出要求。
- **信息边界：** 目标标签、实验后计数、完整结果表、查询真值、划分索引、文件名捷径、来源 ID 特征默认 `forbidden` 或 `scoring_only`。测量对照定义真值时为 `scoring_only`。支持集／校准／检索另计预算。
- **已知约束**（同时写入任务卡 `known_feasibility_constraints` 与 `audits/S01_step_audit.yaml` 的 `limitations`）：
  1. Diverse 保守完整窗口下无多候选组；
  2. MinsePIE 不能直接进 B2 绝对效率；
  3. DeepPrime ClinVar 不能当 PRIDICT2.0 新监督／共同未见；
  4. TP53 单基因不支持全基因组代表性。
- **k、δ、质量门槛、共同面板、正式模型母集：** 仅提案，S08／S13 冻结。

## 6. 未决项与 A／B 并置差异

科学终点与分组规则以 A 为准；模型看见什么、必须输出什么以 B 为准。下列差异**没有悄悄删除**，留给后续步骤裁定。

1. **工程试跑名单 ≠ 正式母集。** B 建议 DeepPrime、PRIDICT2.0、简单固定参照作接入风险样本，并并行核查 OptiPrime 背景路由。A 规定 S01 不定稿模型名单。正式文件保留该试跑建议，并写明它不是正式科学比较母集。母集规则在看结果前由 S08 规定、S13 封存。
2. **B1 的 k=1,3,5。** 仅 A 给出数值提案；B 只要求 S08 按用途与重复性冻结。两者并存为提案，不是已冻结规则。
3. **B3「跨来源」与来源 ID 禁令。** 来源可作为评价分层轴（lineage／scoring）；`source_family_id` 不得作为预测特征或文件名路由。若把跨来源情景读成允许来源 ID 进模型，以 `预测前信息边界.md` 为准。
4. **TFM 是否依赖表格上下文、真实输入输出头。** A／B 均要求保持 unknown，不得从图或文献推荐格式填写。取得可审计材料前不预接入 B2 绝对率或 B6 纯度。
5. **字段级未关闭项（B）：** 同名窗口究竟是物理构建还是训练视图；PrimeNet mutated 表观是否仅为预测前坐标映射；作者原生特征是否已含标签统计；OptiPrime 文件名路由如何被平台隔离。关闭前不得按「图上有该列」放行。

无未消除的「科学任务定义互相否定」冲突。模型侧证据表一度使用非 `C1.L*` 的 claim_id，正式主键已改回 A 的主张号。

## 7. 下一步 S02

S02｜同时调查数据来源与模型需求，建立两张注册表。按本文件夹的缺口扩展检索，**不**把当前可行性审计四族写成检索已穷尽；**不**把图勾选写入 `model_registry` 能力；把本草案中的 TFM 未知项改为有证据的 `seen / unknown / unavailable`。资源按「研究—原生文库—子实验—派生文件」连接。正式任务语义仍待 S05，划分与预算仍待 S08。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付 6 类是否齐 | 是（见第 3 节） |
| 是否改了 S01 文件夹以外的已存在文件 | 否 |
| 是否使用旧版存档 | 否 |
| 是否把图片勾选写成能力 | 否（TFM 与 Task A–E 均为定向／`not_imported_from_figure`） |
| 是否把可行性审计数量写成已验收基准 | 否（仅作约束） |
| S01 `decision` 是否均未提前支持 | 是（仅「提案」或「未验证」） |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（见 `audits/S01_step_audit.yaml` 的 `self_check`，写后复验） |
| 任务 id 是否为 `S01.ST.*` 而非 T01 | 是 |

更完整的逐 claim 审计见 `audits/S01_step_audit.yaml`（22 条 `C1.L*`／`C2.L*` 全部出现；C1 四级与 C2 三级均覆盖）。
