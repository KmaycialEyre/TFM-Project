# S10 TFM 普通模型登记（正式）

**文档地位：** 本文件承接 S05／S06／S07／S08／S09 `TFM普通模型登记.md` 与 `tfm_registry.yaml`，是 S10 的接口摘要更新。配套 `tfm_registry.yaml`。**不修改 S01–S09 文件。**  
**听 B。** 草稿 `_drafts/B/TFM登记_S10.md` 已原样复制为同目录 `TFM登记_S10.md`（未改科学裁定）。

**硬规则：** TFM = 未公开普通 baseline（ordinary unpublished baseline）；无专属通道、专属特征、胜出要求。公开可分发包 **public_unavailable**；研究内资产 **unknown**。图勾选一律 `not_imported_from_figure`。不因缺席退出分母。未知是否读取不得写成 `ignored_by_model`。不为 TFM 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp、三类产物头、推荐列或公共「统一 Tm」。

`eligibility_version=ELIG.S10.model.v0`。`scope=model` 行的 `model_variant_id=TFM.unpublished_ordinary_baseline` 非空。`task_eligible` 不得 true。A 的共同面板为 `PAN.S10.common.prequalified.v0` 且事先合格对象 0；B 的资格表头 `panel_id=unassigned`（并置见 README 第 6 节）。共同面板不因 TFM 缺席而改写其他族。`fit_executed=false`。禁止 `batch_corrected: true`。`in_S=false`。`C_task`／`C_end` 未核定。本步静态匹配不是 TFM 原生复现。

## 1. 本步做了什么

- 未打开任何未公开权重、代码包、训练成员清单或原生特征表。
- **没有新内部材料。** 因此 U01–U12 仍 **unknown**。
- 公开可分发包仍为 **public_unavailable**（不等于研究内资产不存在）。
- 研究内资产仍 **unknown**。
- 无专属通道。不为 TFM 单设赛道捷径或校准方案。
- 在四个候选包上都保留资格行：`in_U=unknown`（单列，不删）。Diverse.B1 同时记录组数 0。缺公开包记 `asset_unavailable`，**不**改成 `intrinsic_capability_limit`。
- 未知是否读取不得写成 `ignored_by_model`（正式四态见 `information_ledger.yaml`，听 B）。
- 不因缺席工程试跑或本步未接通执行器而退出分母。
- `task_eligible` 不得 true。不预接入 B1／B2／R0 为可评。

## 2. 身份与角色（承接 S01–S09，未改）

| 字段 | 登记值 |
|---|---|
| `model_family_id` | TFM |
| `model_variant_id` | `TFM.unpublished_ordinary_baseline` |
| `role` | `ordinary_baseline` |
| `publication_status` | unpublished |
| 专属通道／专属特征／胜出要求 | 全部 false |
| `same_contract_as_other_models` | true |
| `platform_innovation_depends_on_tfm_outcome` | false |

## 3. 四条状态轴（S10 未升格）

| 轴 | S09 | S10 | 说明 |
|---|---|---|---|
| `inference_status` | unknown | unknown | 无执行包；本步不跑模型 |
| `learning_status` | unknown | unknown | 无训练入口材料 |
| `exposure_status` | unknown | unknown | 不得写成 `verified_unseen` |
| `asset_status` | public_unavailable | public_unavailable | 仅指公开可分发包 |
| `research_internal_asset_status` | unknown | unknown | 研究内是否存在未查 |

## 4. U01–U12（仍 unknown）

| ID | 项 | S01–S09 | S10 |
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

证据：本步未打开任何未公开权重、代码包或训练成员清单。S03 未装载。`baselines/模型输入输出格式整理.md` 仍只是写作原材料。未知是否读取不得写成 `ignored_by_model`。不得借用公共统一 Tm。A-native／A-calibrated 对 TFM **当前不成立**。不得发明校准 `b`。

## 5. 与 S10 分母的关系

- TFM 留在 U 的 **unknown** 列；不因缺席写成能力外，也不因缺席退出分母。
- 主结论将来若不依赖 TFM，缺口行仍保留。
- 执行器尚未接通是工程列；不得改写成数据不合格，也不得改写成能力外。
- 四个候选包都不是 TFM 已接通。静态匹配不是 TFM 原生复现。
- 共同面板为空不因 TFM 缺席而改写其他族的资格行。

## 6. 不得填写的内容

- 架构图勾选、文献统一特征列、公共「统一 Tm」作为真接口
- 把「未知是否读取」写成 `ignored_by_model`
- 把暴露写成 `verified_unseen`
- 因缺席退出分母
- 把 S10 静态资格写成「已取得 TFM 权重」或「原生已复现」
- 专属通道、专属特征、胜出要求
- 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp 或三类产物头填写 TFM
