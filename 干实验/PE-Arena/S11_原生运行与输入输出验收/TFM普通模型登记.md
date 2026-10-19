# S11 TFM 普通模型登记（正式）

**文档地位：** 本文件承接 S05／S06／S07／S08／S09／S10 `TFM普通模型登记.md` 与 `tfm_registry.yaml`，是 S11 的接口摘要更新。配套 `tfm_registry.yaml`。**不修改 S01–S10 文件。**  
**听 B。** 草稿 `_drafts/B/TFM登记_S11.md` 已原样复制为同目录 `TFM登记_S11.md`（未改科学裁定）。

**硬规则：** TFM = 未公开普通 baseline（ordinary unpublished baseline）；无专属通道、专属特征、胜出要求。公开可分发包 **public_unavailable**；研究内资产 **unknown**。图勾选一律 `not_imported_from_figure`。不因缺席退出分母。未知是否读取不得写成 `ignored_by_model`。不为 TFM 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp、三类产物头、推荐列或公共「统一 Tm」。DeepPrime 对 60 nt sensor 的 `ignored_by_model` 是该入口的既有合同，**不要推广成 TFM**。

同一预测合同，不增加专用通道。`task_eligible` 不得 true。`fit_executed=false`。禁止 `batch_corrected: true`。`in_S=false`。`C_task`／`C_end` 未核定。S 仍未取得。不宣称原生已复现、模型可比较、主分析已开放。工程试跑 ≠ 正式母集。接口匹配 ≠ 科学兼容。个人克隆不是冻结仓。本步拒绝结果不能当成模型表现。

## 1. 本步做了什么

- 未打开任何未公开权重、代码包、训练成员清单或原生特征表。
- 未从个人克隆拷权重。未下载权重。未编造模型输出。
- **没有新内部材料。** 因此 U01–U12 仍 **unknown**。
- 公开可分发包仍为 **public_unavailable**（不等于研究内资产不存在）。
- 研究内资产仍 **unknown**。
- 无专属通道。不为 TFM 单设赛道捷径、校准方案或输出头。
- `attempted_runs.yaml` 中 TFM 一行：`status=runtime_error`，`score` 空，`reason_code=asset_unavailable`。不是 `ok`，不是零效率。
- 未知是否读取不得写成 `ignored_by_model`。
- 不因缺席工程试跑或本步未接通执行器而退出分母。
- 不把 `output_kind` 从图勾选或 baselines 推荐列填成四类词表中的某一个。
- 合成验收表使用 `SYNTH.engineering_only`，**不是** TFM 原生复现。

## 2. 身份与角色（承接 S01–S10，未改）

| 字段 | 登记值 |
|---|---|
| `model_family_id` | TFM |
| `model_variant_id` | `TFM.unpublished_ordinary_baseline` |
| `role` | `ordinary_baseline` |
| `publication_status` | unpublished |
| 专属通道／专属特征／胜出要求 | 全部 false |
| `same_contract_as_other_models` | true |
| `platform_innovation_depends_on_tfm_outcome` | false |

## 3. 四条状态轴（S11 未升格）

| 轴 | S10 | S11 | 说明 |
|---|---|---|---|
| `inference_status` | unknown | unknown | 无执行包；本步不跑模型 |
| `learning_status` | unknown | unknown | 无训练入口材料 |
| `exposure_status` | unknown | unknown | 不得写成 `verified_unseen` |
| `asset_status` | public_unavailable | public_unavailable | 仅指公开可分发包 |
| `research_internal_asset_status` | unknown | unknown | 研究内是否存在未查 |

本步尝试结果是工程账本上的 `asset_unavailable`，不是把 TFM 改写成能力外，也不是已取得推理状态。

## 4. U01–U12（仍 unknown）

| ID | 项 | S01–S10 | S11 |
|---|---|---|---|
| U01 | 权重／配置／字典／归一化／依赖 | unknown（公开 unavailable） | **unknown** |
| U02 | 推理入口／批／表格上下文 | unknown | **unknown** |
| U03 | 输入对象／窗口／PAM／编辑支持域 | unknown | **unknown**（不得填 74 nt） |
| U04 | 是否读细胞／编辑器／MMR／时间／染色质／ngRNA | unknown | **unknown**（不得写成 ignored） |
| U05 | 输出头／单位／方向／集成 | unknown | **unknown**（不得填 ranking_score 冒充已接通） |
| U06 | 产物／纯度／脱靶／生成 | unknown | **unknown** |
| U07 | 训练成员／预训练／上游／选模 | unknown | **unknown**（不得默认写入 ClinVar） |
| U08 | 查询 seen／verified_unseen／unknown | unknown | **unknown** |
| U09 | 继续学习／从头训练入口 | unknown | **unknown** |
| U10 | 许可／重分发／参考样例／容差 | unknown | **unknown** |
| U11 | 图勾选对应真实能力 | unknown | **unknown** |
| U12 | 文献推荐列是否等于真接口 | unknown | **unknown** |

证据：本步未打开任何未公开权重、代码包或训练成员清单。不得借用公共统一 Tm。A-native／A-calibrated 对 TFM **当前不成立**。不得发明校准 `b`。

## 5. 与 S11 分母和预测合同的关系

- TFM 留在 U 的 **unknown** 列；不因缺席写成能力外，也不因缺席退出分母。
- 主结论将来若不依赖 TFM，缺口行仍保留。
- 执行器尚未接通是工程列；不得改写成数据不合格。
- 合成验收表使用 `SYNTH.engineering_only`，**不是** TFM 原生复现。
- 同一最小键 `(run_id, request_id, model_variant_id, output_kind, output_target)`；TFM 不另开通道。
- `output_kind` 本步对 TFM 为 unassigned：未知头不得塞进四类词表。
- 共同面板仍空。`task_eligible` 不得 true。本步拒绝不能当成 TFM 表现。

## 6. 不得填写的内容

- 架构图勾选、文献统一特征列、公共「统一 Tm」作为真接口
- 把「未知是否读取」写成 `ignored_by_model`
- 把 DeepPrime 60 nt sensor 的入口 ignored 合同推广成 TFM
- 把暴露写成 `verified_unseen`
- 因缺席退出分母
- 把 S11 拒绝行写成「已取得 TFM 权重」或「原生已复现」
- 专属通道、专属特征、胜出要求
- 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp 或三类产物头填写 TFM
