# S07 TFM 普通模型登记（Agent B 草稿）

日期：2026-09-26。  
**decision：提案 / 未验证。**  
承接 S01–S06 `TFM普通模型登记.md`／`tfm_registry.yaml`。**不修改 S01–S06 文件。** 本步无新内部材料。

## 硬规则（未升格）

| 项 | S07 登记 |
|---|---|
| 角色 | ordinary unpublished baseline |
| 公开可分发包 | unavailable |
| 研究内资产 | unknown |
| 专属通道／专属特征／胜出要求 | 全部 false |
| 与其他模型同一合同 | true |
| 平台创新依赖 TFM 胜负 | false |
| 图勾选 | `not_imported_from_figure` |
| 借用 DeepPrime 74 nt、PRIDICT2 窗、1–3 bp、三类产物头、推荐列、公共「统一 Tm」 | **禁止** |
| 因缺席工程试跑退出分母 | **禁止** |
| 原生特征合同 | 全部科学接口 `unknown`／`required_missing` |
| 公共 F0–F4 投影 | 不得把「未知是否读取」写成 `ignored_by_model` |

## 本步做了什么

- 未打开任何未公开权重、代码包、训练成员清单或原生特征表。  
- **没有新内部材料。** 因此 U01–U12 仍 **unknown**。  
- 公开可分发包仍为 **unavailable**（不等于研究内资产不存在）。  
- 不为 TFM 登记任何 `native_asset_id` 为可原样使用。  
- 不为 TFM 发明公共特征或原生 Tm／MFE 合同。  
- 不预接入 `S01.ST.B2` 绝对率或 `S01.ST.B6` 纯度。挂 B1／B2／R0 无材料则不能声称可评。

## 四条状态轴（S07 未升格）

| 轴 | S06 | S07 | 说明 |
|---|---|---|---|
| `inference_status` | unknown | unknown | 无执行包 |
| `learning_status` | unknown | unknown | 无训练入口材料 |
| `exposure_status` | unknown | unknown | 无成员清单 |
| `asset_status` | public_unavailable | public_unavailable | 仅指公开可分发包 |
| `research_internal_asset_status` | unknown | unknown | 研究内是否存在未查 |

## U01–U12（仍 unknown）

| ID | 项 | S01–S06 | S07 |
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

## 与第二／三层的关系

- 原生特征与公共投影对 TFM **当前不合格／required_missing** = 接口未知且公开包不可得，**不是**第一层把 TFM 当数据来源不合格，也**不是**从能力分母消失。  
- 第三层：TFM 参评任何科学主张 = **当前不成立**（无材料）；保留缺口行，不改写其余 28 变体分母。  
- 取得可审计执行包后，按与其他模型同一合同重做装载探查、原生特征合同与静态预审。关闭未知只能依据实际提供材料。
