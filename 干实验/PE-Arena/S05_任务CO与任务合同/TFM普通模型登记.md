# S05 TFM 普通模型登记（承接 S04）

**文档地位：** 本文件承接 S04 `TFM普通模型登记.md` 与 `tfm_registry.yaml`，是 S05 的接口摘要更新。配套 `tfm_registry.yaml`。**不修改 S01／S02／S03／S04 文件。** 听 B 与 S04。

**硬规则：** TFM = 未公开普通 baseline（ordinary unpublished baseline）；无专属通道、专属特征、胜出要求。关闭未知只能依据实际提供材料。图勾选一律 `not_imported_from_figure`。

S05 听 B 与 S04：ordinary unpublished；公开 unavailable；研究内 unknown。本步**没有新内部材料**，因此 U01–U12 科学接口仍 **unknown**。不为 TFM 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp、三类产物头或推荐列填接口。

草稿：`_drafts/B/TFM登记_S05.md`。

## 1. 本步做了什么

- 未打开任何未公开权重或训练成员清单。
- 因此：**没有新内部材料**。U01–U12 保持 **unknown**。
- 公开可分发包仍为 **unavailable**（不等于研究内资产不存在）。
- S05 不预接入 `S01.ST.B2` 绝对率或 `S01.ST.B6` 纯度。挂 `S01.ST.B1`／`B2`／`R0` 仅为提案，**无材料则不能声称可评**。
- `P_m(CO)` 对 TFM **全部**科学接口记为 `unknown` / `required_missing`。不得把「未知是否读取」写成 `ignored_by_model`。

## 2. 身份与角色（承接 S01–S04，未改）

| 字段 | 登记值 |
|---|---|
| `model_family_id` | TFM |
| `role` | `ordinary_baseline` |
| `publication_status` | unpublished |
| `dedicated_channel` / 专属特征 / 胜出要求 | 全部 false |
| `same_contract_as_other_models` | true |
| `platform_innovation_depends_on_tfm_outcome` | false |

## 3. 四条状态轴（S05 未升格）

| 轴 | S04 | S05 | 说明 |
|---|---|---|---|
| `inference_status` | unknown | unknown | 无执行包 |
| `learning_status` | unknown | unknown | 无训练入口材料 |
| `exposure_status` | unknown | unknown | 无成员清单 |
| `asset_status` | public_unavailable | public_unavailable | 仅指公开可分发包 |
| `research_internal_asset_status` | unknown | unknown | 研究内是否存在未查 |

## 4. U01–U12

全部保持 **unknown**。公开包对 U01 记 unavailable，不关闭研究内是否存在。证据：本步无新内部材料。不得借用其他模型窗/头。不得填 DeepPrime 74 nt。

## 5. 不得填写的内容

- 架构图 PE2／PE3／PAM／>3 bp／Cell／Purity／Off-target／表格表示
- 文献建议的 `source_study`、统一特征列、`tfm_predicted_efficiency` 等作为真接口
- 把 TFM 排进或排出工程试跑当成正式母集规则
- 把 S05 写成「已取得 TFM 权重」或「原生已复现」
- 为 TFM 单设恢复规则去凑 DeepPrime 兼容窗

## 6. 下一步

取得可审计执行包后，按与其他模型同一合同做装载探查与 S11 验收。失败则保留 `asset_unavailable` 缺口，平台主结论不依赖 TFM。配套 YAML 与本文冲突时，以更保守的 `unknown` 为准。
