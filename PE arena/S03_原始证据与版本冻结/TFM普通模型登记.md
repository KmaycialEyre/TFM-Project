# S03 TFM 普通模型登记（承接 S02）

**文档地位：** 本文件承接 S02 `TFM普通模型登记.md` 与 `tfm_registry.yaml`，是 S03 的资产摘要更新。配套 `tfm_registry.yaml`。**不修改 S01／S02 文件。**

**硬规则：** TFM = 未公开普通 baseline（ordinary unpublished baseline）；无专属通道、专属特征、胜出要求。关闭未知只能依据实际提供材料，不能依据架构图或 `baselines/模型输入输出格式整理.md` 的推荐列。图勾选一律 `not_imported_from_figure`。

S03 听 B 与 S02：ordinary unpublished；公开 unavailable；研究内 unknown。本步**没有新内部材料**，因此 U01–U12 科学接口仍 **unknown**。不为 TFM 创建环境或宣称装载。

## 1. 本步做了什么

- 公开检索：未见可分发 TFM 包（承接 S02 2026-09-17 结论，本步无新公开包）。
- 未打开任何未公开权重或训练成员清单。
- 因此：**没有新内部材料**。U01–U12 保持 **unknown**。
- 公开可分发包仍为 **unavailable**（不等于研究内资产不存在）。
- S03 资产摘要：`acquisition_status=missing`；`weight_location_class=public_unavailable_research_internal_unknown`。不是「缺件的公开模型」，是未公开普通 baseline。

## 2. 身份与角色（承接 S01／S02，未改）

| 字段 | 登记值 |
|---|---|
| `model_family_id` | TFM |
| `role` | `ordinary_baseline` |
| `publication_status` | unpublished |
| `dedicated_channel` / 专属特征 / 胜出要求 | 全部 false |
| `same_contract_as_other_models` | true |
| `platform_innovation_depends_on_tfm_outcome` | false |

## 3. 四条状态轴（S03 未升格）

| 轴 | S02 | S03 | 说明 |
|---|---|---|---|
| `inference_status` | unknown | unknown | 无执行包 |
| `learning_status` | unknown | unknown | 无训练入口材料 |
| `exposure_status` | unknown | unknown | 无成员清单，不能标 verified_unseen |
| `asset_status` | public_unavailable | public_unavailable | 仅指公开可分发包 |
| `research_internal_asset_status` | unknown | unknown | 研究内是否存在未查 |

## 4. U01–U12

| ID | S01 | S02 | S03 | 证据 |
|---|---|---|---|---|
| U01 权重/配置/字典/归一化/依赖 | unknown | unknown（公开 unavailable） | **unknown**（公开 unavailable） | 本步无新内部材料 |
| U02 推理入口/批/表格上下文 | unknown | unknown | unknown | 无执行包。图表格框不入库 |
| U03 输入对象/窗口/PAM/编辑支持域 | unknown | unknown | unknown | 不得借用 DeepPrime 74 nt 或 1–3 bp |
| U04 是否读细胞/编辑器/MMR/时间/染色质/ngRNA | unknown | unknown | unknown | 不编码 ≠ 能力外 |
| U05 输出头/单位/方向/集成 | unknown | unknown | unknown | 核实前不预接入 B2 绝对率或 B6 纯度 |
| U06 产物/纯度/脱靶/生成 | unknown | unknown | unknown | 图勾选未导入 |
| U07 训练成员/预训练/上游/选模 | unknown | unknown | unknown | 不得默认写入 ClinVar 等已审计文库 |
| U08 查询 seen / verified_unseen / unknown | unknown | unknown | unknown | 无清单则不能标 verified_unseen |
| U09 继续学习/从头训练入口 | unknown | unknown | unknown | 无新材料 |
| U10 许可/重分发/参考样例/容差 | unknown | unknown | unknown | 公开许可未见 |
| U11 图勾选对应真实能力 | unknown | unknown（图 orientation_only） | unknown | 勾选 `not_imported_from_figure` |
| U12 文献推荐列是否等于真接口 | unknown | unknown | unknown | 推荐格式仅原材料 |

## 5. 仍为 unknown 的项

**U01（研究内）、U02、U03、U04、U05、U06、U07、U08、U09、U10、U11（真实能力）、U12。**

公开可分发包对 U01 记 unavailable，不关闭研究内是否存在。

## 6. 不得填写的内容

- 架构图 PE2／PE3／PAM／>3 bp／Cell／Purity／Off-target／表格表示
- 文献建议的 `source_study`、统一特征列、`tfm_predicted_efficiency` 等作为真接口
- 把 TFM 排进或排出工程试跑当成正式母集规则
- 把 S03 资产摘要写成「已取得 TFM 权重」或「原生已复现」

## 7. 失败后保留的结论（承接 S01／S02）

| 情况 | 允许保留 | 不允许改写成 |
|---|---|---|
| 资产长期不可得 | `asset_unavailable` 缺口；平台主结论不依赖 TFM | 能力外；或从覆盖母集消失 |
| 可推理但无训练入口 | Track A 可执行状态与 learning_status 未验证 | 已证明数据增量对 TFM 有益或无益 |
| 核实后仅有排序分数 | 仅规划同终点选择任务 | 已具备绝对效率或纯度能力 |

## 8. 下一步

取得可审计执行包后，按与其他模型同一合同做装载探查与 S11 验收。失败则保留 `asset_unavailable` 缺口，平台主结论不依赖 TFM。配套 YAML 与本文冲突时，以更保守的 `unknown` 为准。
