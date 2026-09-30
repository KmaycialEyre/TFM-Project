# S07 TFM 普通模型登记（正式）

**文档地位：** 本文件承接 S05／S06 `TFM普通模型登记.md` 与 `tfm_registry.yaml`，是 S07 的接口摘要更新。配套 `tfm_registry.yaml`。**不修改 S01–S06 文件。**  
**听 B。** 草稿：`_drafts/B/TFM登记_S07.md`（路径引用，未改写）。

**硬规则：** TFM = 未公开普通 baseline（ordinary unpublished baseline）；无专属通道、专属特征、胜出要求。关闭未知只能依据实际提供材料。图勾选一律 `not_imported_from_figure`。不因缺席退出分母。

S07 听 B：ordinary unpublished；公开 unavailable；研究内 unknown。本步**没有新内部材料**，因此 U01–U12 科学接口仍 **unknown**。不为 TFM 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp、三类产物头、推荐列或公共「统一 Tm」填接口。

**未知是否读取不得写成 `ignored_by_model`。** 公共 F0–F4 投影对 TFM 全部 `required_missing`／unknown，不是「模型已忽略这些字段」。

## 1. 本步做了什么

- 未打开任何未公开权重、代码包、训练成员清单或原生特征表。  
- 因此：**没有新内部材料**。U01–U12 保持 **unknown**。  
- 公开可分发包仍为 **unavailable**（不等于研究内资产不存在）。  
- 不为 TFM 登记任何 `native_asset_id` 为可原样使用。  
- 不为 TFM 发明公共特征或原生 Tm／MFE 合同。  
- 不预接入 `S01.ST.B2` 绝对率或 `S01.ST.B6` 纯度。挂 B1／B2／R0 无材料则不能声称可评。  
- `P_m(CO)` 对 TFM 全部科学接口仍记 `unknown`／`required_missing`。  

## 2. 身份与角色（承接 S01–S06，未改）

| 字段 | 登记值 |
|---|---|
| `model_family_id` | TFM |
| `role` | `ordinary_baseline` |
| `publication_status` | unpublished |
| `dedicated_channel` / 专属特征 / 胜出要求 | 全部 false |
| `same_contract_as_other_models` | true |
| `platform_innovation_depends_on_tfm_outcome` | false |

## 3. 四条状态轴（S07 未升格）

| 轴 | S06 | S07 | 说明 |
|---|---|---|---|
| `inference_status` | unknown | unknown | 无执行包 |
| `learning_status` | unknown | unknown | 无训练入口材料 |
| `exposure_status` | unknown | unknown | 无成员清单 |
| `asset_status` | public_unavailable | public_unavailable | 仅指公开可分发包 |
| `research_internal_asset_status` | unknown | unknown | 研究内是否存在未查 |

## 4. U01–U12（仍 unknown）

| ID | 项 | S01–S06 | S07 |
|---|---|---|---|
| U01 | 权重／配置／字典／归一化／依赖 | unknown（公开 unavailable） | **unknown** |
| U02 | 推理入口／批／表格上下文 | unknown | **unknown** |
| U03 | 输入对象／窗口／PAM／编辑支持域 | unknown | **unknown**（不得填 74 nt） |
| U04 | 是否读细胞／编辑器／MMR／时间／染色质／ngRNA | unknown | **unknown**（不得写成 ignored） |
| U05 | 输出头／单位／方向／集成 | unknown | **unknown** |
| U06 | 产物／纯度／脱靶／生成 | unknown | **unknown** |
| U07 | 训练成员／预训练／上游／选模 | unknown | **unknown**（不得默认写入 ClinVar） |
| U08 | 查询 seen／verified_unseen／unknown | unknown | **unknown** |
| U09 | 继续学习／从头训练入口 | unknown | **unknown** |
| U10 | 许可／重分发／参考样例／容差 | unknown | **unknown** |
| U11 | 图勾选对应真实能力 | unknown | **unknown** |
| U12 | 文献推荐列是否等于真接口 | unknown | **unknown** |

证据：本步未打开任何未公开权重、代码包或训练成员清单。S03 未装载；keys-only 对本变体不适用。`baselines/模型输入输出格式整理.md` 仍只是写作原材料。

## 5. 与第二／三层的关系

- 原生特征与公共投影对 TFM **当前不合格／required_missing** = 接口未知且公开包不可得，**不是**第一层把 TFM 当数据来源不合格，也**不是**从能力分母消失。  
- 第三层：TFM 参评任何科学主张 = **当前不成立**（无材料）；保留缺口行，不改写其余 28 变体分母。  
- 取得可审计执行包后，按与其他模型同一合同重做装载探查、原生特征合同与静态预审。关闭未知只能依据实际提供材料。  

## 6. 不得填写的内容

- 架构图 PE2／PE3／PAM／>3 bp／Cell／Purity／Off-target／表格表示  
- 文献建议的统一特征列、`tfm_predicted_efficiency`、公共「统一 Tm」作为真接口  
- 把 TFM 排进或排出工程试跑当成正式母集规则  
- 把 S07 写成「已取得 TFM 权重」或「原生已复现」  
- 为 TFM 单设恢复规则去凑 DeepPrime 兼容窗  
- 因缺席工程试跑而退出分母  
- 把「未知是否读取」写成 `ignored_by_model`  

## 7. 下一步

取得可审计执行包后，按与其他模型同一合同做装载探查与 S11 验收。失败则保留 `asset_unavailable` 缺口，平台主结论不依赖 TFM。配套 YAML 与本文冲突时，以更保守的 `unknown` 为准。
