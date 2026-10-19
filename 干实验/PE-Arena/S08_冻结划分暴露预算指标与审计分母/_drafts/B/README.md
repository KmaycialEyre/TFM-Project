# S08 Agent B 草稿（模型与评价侧：划分、暴露、预算、指标、分母）

日期：2026-09-26  
角色：PE Arena S08 模型与评价侧起草代理（Agent B）  
**decision：提案 / 未验证。**

本目录只含**新建**文件。未改写任何已存在源文件。未读 v1.0。未实现 adapter。未跑模型。未拟合校准偏置 `b`。未物化 U／R／S 成员。未计算实际 `C_task`／`C_end`。未选模。未跑正式查询。未 git commit。未复制 Feat8、FASTQ、`.pt`／`.pkl`／`.sav`。未下载 SRA。未物化 parquet 七表。

书面合同优于架构图勾选。Track A／B ≠ B1–B7／R0 ≠ B-data／B-method／B-feature。工程试跑 ≠ 正式母集。S06 静态可用 ≠ 已参评。S13 才封存两轨最终清单。S14 结果不得反过来选择 S15 方案。

`task_eligible` 不得 true。不宣称任务合格已验收、模型可比较、原生已复现、主分析已开放。

## 责任分开（本步强制）

| 操作 | 本目录是否裁定 |
|---|---|
| 双赛道变体身份、信息预算用途、校准／区间方案自由度 | 是（规则；不拟合、不物化成员） |
| 逐已登记模型族 × 阶段暴露账 | 是（约束账；不是已验收 N） |
| 指标数学定义、并列／缺失／弃权／失败政策 | 是（按第三层书面公式冻结） |
| `U_m`／`R_m`／`S_m` 认定规则与多数阈值 | 规则冻结；成员不物化；多数阈值 **unset** |
| 统计计划与 E4 备选规则 | 登记；本步不执行 E4 |
| 第一层兼容图／桥接拟合 | **否** |
| 正式母集清单 | **否**（S13） |

## 硬限制（本步不放开）

- Diverse 保守完整窗口 B1 组数为 0，指标无定义，不得用桥接凑组。
- MinsePIE ≠ B1／B2。ClinVar ≠ PRIDICT2 新监督。
- 启发式 74 nt ≠ WT74；禁止 hg38 补侧翼。
- PBS=13；HAP1 ≠ 原代 T。
- 两种零分列。Feat8／D16／Diverse 禁止共同 MAE。
- 公共 Tm 不得替换 DeepPrime 原生 Tm。校准修不了分母。
- 禁止 `batch_corrected: true`。不报告已计算的可评覆盖百分比。
- 接口匹配 ≠ 科学兼容。键名对上 ≠ 原生复现。个人克隆不是冻结仓。
- `fit_executed` 全部 **false**。高自由度映射归入 B 的学习变体，不能临时选最优算法。
- `decision` 只能 **提案** 或 **未验证**。

## 模型族（复用 S02，不另造）

`DeepPrime`／`PRIDICT`／`PRIDICT2`／`DeepPE`／`OptiPrime`／`MinsePIE`／`OPED`／`EasyPrime`／`PrimeNet`／`ePRIDICT`／`PrimeDesign`／`SimpleFixedReference`／`TFM`／`DeepPrime6`／`DeepPrime7`／`NYGenomePrimeEdit`／`PrimeVar`／`PRIMEDel`。

## 交付

| 文件 | 内容 |
|---|---|
| `dual_track.yaml` + `双赛道与变体.md` | A-native／A-context／A-calibrated／A-interval／B-controlled；身份绑定；信息预算用途；校准方案不拟合 |
| `model_exposure.yaml` + `暴露账.md` | 18 族 × 8 阶段 + 必写审计约束 |
| `metric_spec.yaml` + `指标规范.md` | 第三层公式冻结；人工例子 2／5／20／40 |
| `coverage_rules.yaml` + `覆盖与失败政策.md` | U／R／S；多数阈值 unset |
| `statistical_plan.yaml` | 推断对象、独立单位、δ=null、E4 只登记 |
| `task_config_template.yaml` | `S01.ST.B1.exact_edit_candidate_selection`；k=[1,3,5] |
| `TFM登记_S08.md` | 承接 S07；U01–U12 仍 unknown |
| `模型侧创新审计草案.md` | C2；decision 仅提案／未验证 |
| `snapshots/` | 本步新建小索引；不复制源数据 |

## 本步明确不做

不物化成员、不计算实际覆盖百分比、不选模、不跑正式查询、不拟合 `b`、不把静态可用升格为已参评。
