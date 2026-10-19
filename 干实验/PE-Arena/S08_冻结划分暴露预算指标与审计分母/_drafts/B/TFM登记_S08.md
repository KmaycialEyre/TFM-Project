# S08 TFM 普通模型登记（Agent B 草稿）

日期：2026-09-26。  
**decision：提案 / 未验证。**  
承接 S07 `TFM普通模型登记.md`／`tfm_registry.yaml`。**不修改 S01–S07 文件。** 本步无新内部材料。

**硬规则：** TFM = 未公开普通 baseline（ordinary unpublished baseline）；无专属通道、专属特征、胜出要求。公开可分发包 **unavailable**；研究内资产 **unknown**。图勾选一律 `not_imported_from_figure`。不因缺席退出分母。未知是否读取不得写成 `ignored_by_model`。不为 TFM 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp、三类产物头、推荐列或公共「统一 Tm」。

## 1. 本步做了什么

- 未打开任何未公开权重、代码包、训练成员清单或原生特征表。
- **没有新内部材料。** 因此 U01–U12 仍 **unknown**。
- 暴露账：TFM 八个阶段全部 **unknown**。无成员清单则不能标 `verified_unseen`。
- 不为 TFM 单设赛道捷径或校准方案。无专属通道。
- 不预接入 `S01.ST.B2` 绝对率或 `S01.ST.B6` 纯度。挂 B1／B2／R0 无材料则不能声称可评。
- `task_eligible` 不得 true。不因缺席工程试跑而退出 U 的认定规则。

## 2. 身份与角色（承接 S01–S07，未改）

| 字段 | 登记值 |
|---|---|
| `model_family_id` | TFM |
| `model_variant_id` | `TFM.unpublished_ordinary_baseline` |
| `role` | `ordinary_baseline` |
| `publication_status` | unpublished |
| 专属通道／专属特征／胜出要求 | 全部 false |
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

证据：本步未打开任何未公开权重、代码包或训练成员清单。S03 未装载。`baselines/模型输入输出格式整理.md` 仍只是写作原材料。

## 5. 与 S08 赛道／分母的关系

- TFM 可在身份规则上作为普通族进入母集**规则**；清单 S13 才封存。本步不把 TFM 排进或排出正式母集。
- A-native／A-calibrated 对 TFM **当前不成立**（无基础预测器可冻结）。不得发明校准 `b`。
- 覆盖：缺席 ≠ `intrinsic_capability_limit`。无材料时主结论不依赖 TFM，但分母认定规则保留缺口行。
- 未知是否读取不得写成 `ignored_by_model`。

## 6. 不得填写的内容

- 架构图勾选、文献统一特征列、公共「统一 Tm」作为真接口
- 把 TFM 排进或排出工程试跑当成正式母集规则
- 把 S08 写成「已取得 TFM 权重」或「原生已复现」
- 因缺席退出分母
- 把「未知是否读取」写成 `ignored_by_model`
- 把暴露写成 `verified_unseen`
