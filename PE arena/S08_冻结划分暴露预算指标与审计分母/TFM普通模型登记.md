# S08 TFM 普通模型登记（正式）

**文档地位：** 本文件承接 S05／S06／S07 `TFM普通模型登记.md` 与 `tfm_registry.yaml`，是 S08 的接口摘要更新。配套 `tfm_registry.yaml`。**不修改 S01–S07 文件。**  
**听 B。** 草稿：`_drafts/B/TFM登记_S08.md`（路径引用，未改写）。

**硬规则：** TFM = 未公开普通 baseline（ordinary unpublished baseline）；无专属通道、专属特征、胜出要求。关闭未知只能依据实际提供材料。图勾选一律 `not_imported_from_figure`。不因缺席退出分母。

S08 听 B：ordinary unpublished；公开 unavailable；研究内 unknown。本步**没有新内部材料**，因此 U01–U12 科学接口仍 **unknown**。暴露账：TFM 八个阶段全部 **unknown**。无成员清单则不能标 `verified_unseen`。不为 TFM 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp、三类产物头、推荐列或公共「统一 Tm」。不为 TFM 单设赛道捷径或校准方案。不得发明校准 `b`。

**未知是否读取不得写成 `ignored_by_model`。** 不得把「未知是否读取」写成模型已忽略这些字段。

`protocol_id=PROT.S08.draft`。`benchmark_id` 仍占位 `BM.S05.draft`。`panel_id=unassigned`。`task_eligible` 不得 true。本步 `verified_unseen` 使用数为 0。`fit_executed=false`。本步是开发期协议登记，不是 S13 封存。

## 1. 本步做了什么

- 未打开任何未公开权重、代码包、训练成员清单或原生特征表。
- 因此：**没有新内部材料。** U01–U12 保持 **unknown**。
- 公开可分发包仍为 **unavailable**（不等于研究内资产不存在）。
- 暴露账：TFM 八个阶段全部 **unknown**。无成员清单则不能标 `verified_unseen`。
- 不为 TFM 登记任何 `native_asset_id` 为可原样使用。
- 不为 TFM 发明公共特征、原生 Tm／MFE 合同或校准 `b`。
- 不为 TFM 单设赛道捷径。A-native／A-calibrated 对 TFM **当前不成立**（无基础预测器可冻结）。
- 不预接入 `S01.ST.B2` 绝对率或 `S01.ST.B6` 纯度。挂 B1／B2／R0 无材料则不能声称可评。
- `P_m(CO)` 对 TFM 全部科学接口仍记 `unknown`／`required_missing`。
- 不因缺席工程试跑而退出 U 的认定规则。

## 2. 身份与角色（承接 S01–S07，未改）

| 字段 | 登记值 |
|---|---|
| `model_family_id` | TFM |
| `model_variant_id` | `TFM.unpublished_ordinary_baseline` |
| `role` | `ordinary_baseline` |
| `publication_status` | unpublished |
| `dedicated_channel` / 专属特征 / 胜出要求 | 全部 false |
| `same_contract_as_other_models` | true |
| `platform_innovation_depends_on_tfm_outcome` | false |

## 3. 四条状态轴（S08 未升格）

| 轴 | S07 | S08 | 说明 |
|---|---|---|---|
| `inference_status` | unknown | unknown | 无执行包 |
| `learning_status` | unknown | unknown | 无训练入口材料 |
| `exposure_status` | unknown | unknown | 八阶段全部 unknown |
| `asset_status` | public_unavailable | public_unavailable | 仅指公开可分发包 |
| `research_internal_asset_status` | unknown | unknown | 研究内是否存在未查 |

## 4. U01–U12（仍 unknown）

| ID | 项 | S01–S07 | S08 |
|---|---|---|---|
| U01 | 权重／配置／字典／归一化／依赖 | unknown（公开 unavailable） | **unknown** |
| U02 | 推理入口／批／表格上下文 | unknown | **unknown** |
| U03 | 输入对象／窗口／PAM／编辑支持域 | unknown | **unknown**（不得填 74 nt） |
| U04 | 是否读细胞／编辑器／MMR／时间／染色质／ngRNA | unknown | **unknown**（不得写成 ignored） |
| U05 | 输出头／单位／方向／集成 | unknown | **unknown** |
| U06 | 产物／纯度／脱靶／生成 | unknown | **unknown** |
| U07 | 训练成员／预训练／上游／选模 | unknown | **unknown**（不得默认写入 ClinVar） |
| U08 | 查询 seen／verified_unseen／unknown | unknown | **unknown**（暴露账八阶段 unknown） |
| U09 | 继续学习／从头训练入口 | unknown | **unknown** |
| U10 | 许可／重分发／参考样例／容差 | unknown | **unknown** |
| U11 | 图勾选对应真实能力 | unknown | **unknown** |
| U12 | 文献推荐列是否等于真接口 | unknown | **unknown** |

证据：本步未打开任何未公开权重、代码包或训练成员清单。S03 未装载；keys-only 对本变体不适用。`baselines/模型输入输出格式整理.md` 仍只是写作原材料。

## 5. 与 S08 赛道／分母的关系

- TFM 可在身份规则上作为普通族进入母集**规则**；清单 S13 才封存。本步不把 TFM 排进或排出正式母集。
- A-native／A-calibrated 对 TFM **当前不成立**（无基础预测器可冻结）。不得发明校准 `b`。
- 覆盖：缺席 ≠ `intrinsic_capability_limit`。无材料时主结论不依赖 TFM，但分母认定规则保留缺口行。
- 未知是否读取不得写成 `ignored_by_model`。
- 原生特征与公共投影对 TFM **当前不合格／required_missing** = 接口未知且公开包不可得，**不是**第一层把 TFM 当数据来源不合格，也**不是**从能力分母消失。
- 第三层：TFM 参评任何科学主张 = **当前不成立**（无材料）；保留缺口行，不改写其余变体分母。
- 取得可审计执行包后，按与其他模型同一合同重做装载探查、原生特征合同与静态预审。关闭未知只能依据实际提供材料。

## 6. 不得填写的内容

- 架构图 PE2／PE3／PAM／>3 bp／Cell／Purity／Off-target／表格表示
- 文献建议的统一特征列、`tfm_predicted_efficiency`、公共「统一 Tm」作为真接口
- 把 TFM 排进或排出工程试跑当成正式母集规则
- 把 S08 写成「已取得 TFM 权重」或「原生已复现」
- 为 TFM 单设恢复规则去凑 DeepPrime 兼容窗
- 因缺席工程试跑而退出分母
- 把「未知是否读取」写成 `ignored_by_model`
- 把暴露写成 `verified_unseen`

## 7. 下一步

取得可审计执行包后，按与其他模型同一合同做装载探查与 S11 验收。失败则保留 `asset_unavailable` 缺口，平台主结论不依赖 TFM。配套 YAML 与本文冲突时，以更保守的 `unknown` 为准。S13 才封存两轨最终清单。

## 交叉引用（Agent C，不改科学裁定）

- 暴露账听 B：`model_exposure.yaml` 中 TFM 八阶段及 `AUD.TFM.ALL_STAGES_UNKNOWN`。
- 覆盖认定听 B：`coverage_rules.yaml`。缺权重不得变成能力外。
- 数据侧 TFM 条款听 A：`split_protocol.yaml` 的 `tfm` 块。普通 unpublished／公开 `public_unavailable`／研究内 unknown／U01–U12 unknown，两边一致。
