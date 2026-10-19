# S05 TFM 普通模型登记（Agent B 草稿）

日期：2026-09-23。  
**decision：提案 / 未验证。**  
承接 S01–S04 `TFM普通模型登记.md`／`tfm_registry.yaml`。**不修改 S01–S04 文件。** 本步无新内部材料。

## 硬规则（未升格）

| 项 | S05 登记 |
|---|---|
| 角色 | ordinary unpublished baseline |
| 公开可分发包 | unavailable |
| 研究内资产 | unknown |
| 专属通道／专属特征／胜出要求 | 全部 false |
| 与其他模型同一合同 | true |
| 平台创新依赖 TFM 胜负 | false |
| 图勾选 | `not_imported_from_figure` |
| 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp、三类产物头、推荐列 | **禁止** |

## 投影合同（本步）

`P_m(CO)` 对 TFM **全部**科学接口记为 `unknown` / `required_missing`。  
不得把「未知是否读取」写成 `ignored_by_model`（那会假装已经知道模型不读）。  
不得用默认值填满接口。核实前不预接入 `S01.ST.B2` 绝对率或 `S01.ST.B6` 纯度。挂 `S01.ST.B1`／`B2`／`R0` 仅为 S04 已有提案，**无材料则不能声称可评**。

四条状态轴本步未升格：`inference_status=unknown`；`learning_status=unknown`；`exposure_status=unknown`；`asset_status=public_unavailable`；`research_internal_asset_status=unknown`。

## U01–U12（仍 unknown）

| ID | 项 | S01–S04 | S05 |
|---|---|---|---|
| U01 | 权重／配置／字典／归一化／依赖 | unknown（公开 unavailable） | **unknown** |
| U02 | 推理入口／批／表格上下文 | unknown | **unknown** |
| U03 | 输入对象／窗口／PAM／编辑支持域 | unknown | **unknown**（不得填 74 nt） |
| U04 | 是否读细胞／编辑器／MMR／时间／染色质／ngRNA | unknown | **unknown** |
| U05 | 输出头／单位／方向／集成 | unknown | **unknown** |
| U06 | 产物／纯度／脱靶／生成 | unknown | **unknown** |
| U07 | 训练成员／预训练／上游／选模 | unknown | **unknown**（不得默认写入 ClinVar） |
| U08 | 查询 seen／verified_unseen／unknown | unknown | **unknown** |
| U09 | 继续学习／从头训练入口 | unknown | **unknown** |
| U10 | 许可／重分发／参考样例／容差 | unknown | **unknown** |
| U11 | 图勾选对应真实能力 | unknown | **unknown** |
| U12 | 文献推荐列是否等于真接口 | unknown | **unknown** |

证据：本步未打开任何未公开权重、代码包或训练成员清单。S03 未装载；keys-only 对本变体不适用。`baselines/模型输入输出格式整理.md` 仍只是写作原材料。

## 不得填写

- 架构图 PE2／PE3／PAM／>3 bp／Cell／Purity／Off-target／表格表示
- 文献建议的 `source_study`、统一特征列、`tfm_predicted_efficiency` 作为真接口
- 把 TFM 排进或排除工程试跑当成正式母集
- 「已取得 TFM 权重」或「原生已复现」
- 为 TFM 单设恢复规则去凑 DeepPrime 兼容窗

缺公开包时保留 `asset_unavailable` 缺口；平台主结论不依赖 TFM。关闭未知只能依据实际提供材料。
