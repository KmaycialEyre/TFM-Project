# 终点与暴露证据（S03 正式）

日期：2026-09-17。integrator：Agent C。decision：提案／未验证。  
第三层 S03 验收「任务所需终点与暴露证据、原生参考、缺件表」。

**硬边界：** 本步**没有**恢复靶序列／产物／`endpoint_contract`。sheet 角色、单位字符串、提供物种类已按 A 冻结，**不等于**测量合同已解释。已哈希 ≠ 已解释观测。科学对象恢复是 **S04**。

暴露分列 **听 B**（承接 `_drafts/B/exposure_split_records.md`）。作者 test、逐 fold、完整集成、发布部署分开建记录。五折平均不自动等于每行折外。公开测试只可用于 R0 工程核验身份，**不得**再标为独立科学测试。本步未跑任何作者 test。

工程试跑名单 ≠ 正式母集。DeepPrime ClinVar **不能**当 PRIDICT2.0 新监督。

---

## 1. 终点合同证据（仍未恢复 → S04）

A 已把资产角色挂到 `S01.ST.*`（见 `file_subexperiment_audit.md` §3）。那是**资产角色提案**，不是任务合格，也不是 `endpoint_contract_id`。

| 任务卡 | 本步可挂的资产角色 | 本步明确没有的 |
|---|---|---|
| `S01.ST.R0.native_replay_access_check` | 官方入口、缓存哈希、基础设施行 | 官方函数可重复输出（B：未跑） |
| `S01.ST.B1.exact_edit_candidate_selection` | TP53 设计表（仅设计）；Diverse **不得**在保守全窗口声称多候选组 | 组键／决策单位（S04–S05） |
| `S01.ST.B2.matched_endpoint_precise_edit_prediction` | Diverse/DeepPrime/D16 未选择计数；**MinsePIE 不挂 B2** | 分子／分母／窗口合同 |
| `S01.ST.B3.cross_cell_editor_source_regime` | Small 293T/A549；FineTune 映射未完成故不得写成已覆盖 | 条件可识别性 |
| `S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime` | PRIDICT2 sheet 7；TP53 D3/sensor 表（未重定量）；TRIP LUT 仍缺 | 实际整合位置 |
| `S01.ST.B6.offtarget_risk` / `product_purity` | LargeDel PE 子集未抽出；PE-tag 未取 | 专项终点合同 |
| `S01.ST.INS.relative_insertion_abundance` | MinsePIE percIns | 相对量不得改名为绝对效率 |
| `S01.ST.FUNC` / `S01.ST.SCREEN` | Herger、TP53 Nutlin（未缓存）、CFTR 功能列（未取） | 筛选 ≠ 编辑真值 |
| `S01.ST.CELL.edited_cell_fraction` | UtPE 愈伤/T0（未取） | 分母未取 |

原生参考层级见 `reference_assets.md`：本步无一变体升到「官方函数可重复结果」。

---

## 2. 暴露分列（听 B）

暴露轴与可执行／可学习／资产轴独立。本步不做查询级 seen 认证。

### DeepPrime.GuideRNA_existing / base

| 记录类 | 内容 | 状态 |
|---|---|---|
| 作者 test | yumin-c 配方 b97a1b7：字面 Test 排除，非 Test 259910 / Test 28883 | 配方线索；**不是**已核部署权重的暴露证明 |
| 逐 fold | train_base `n_models=5` 是集成成员，不是数据五折的逐行 OOF | unknown 是否与 Test 列同一划分 |
| 完整集成 | 发布推理平均 model_0..4 | 权重文件在个人克隆；未跑 |
| 发布部署 | Genet / hkimlab 检查点树 | 是否等于 b97a1b7 训练产物：unknown |
| R0 | 作者公开 Test 只可作工程身份 | 本步未跑 |

DeepPrime.DeepPrime_generate：生成空间 ≠ 训练成员。不得用生成条数当实验量。

DeepPrime.base_and_FT_family：FT 常见 20 个 `final_model_*`，不得与 base 五成员混记。无匹配时只能登记外推。

DeepPrime.Off_specified_site：指定位点打分暴露 ≠ 全基因组发现暴露。除「仓库宣布 PE2-off 五成员」外均为 unknown。

### PRIDICT.v1

作者 test / 逐 fold / 完整集成 / 发布部署：成员清单未在本步核文件。本地 run_0..4 存在，是否数据折 vs 随机种子集成：unknown。

### PRIDICT2.deeppridict_existing_candidate

| 记录类 | 内容 | 状态 |
|---|---|---|
| 作者 test（Diverse） | 有 per-fold 与 5-fold 均值 | 均值 ≠ 逐行 OOF |
| 作者 test（DeepPrime ClinVar） | Model B 使用全部 288793 行，**含**原 DeepPrime Test | **不是**新 N；**不是**共同未见 |
| 逐 fold | run_0..4 | 须逐条记录 |
| 完整集成 | `--use_5folds` 平均 0–4 | 与默认部署不同记录 |
| 发布部署 | 默认 `run_ids=[0]`（fold-1） | 缓存 predict.py 静态观察，未跑 |
| 额外实验 | 2023-12-22 exp | **不是**默认发布 |

百分位绑定 `20230913_Library_Diverse_Ranking_Percentile.csv`，不得在 PE Arena 测试集重定义。生成入口会改变产物：B1 必须关闭。

### 其他变体

| 变体 | 暴露记录 |
|---|---|
| DeepPE 三子模型 | 作者 HT 成员／test／fold／集成／部署：unknown。不得把网页枚举设计数当测试集 |
| OptiPrime | 论文新实验与复用须分列。拟用查询暴露：unknown |
| MinsePIE | `test_size=0.3` seed=0，**不是**五折。相对插入标签 ≠ 绝对效率标签 |
| OPED / Easy-Prime / PrimeDesign / ePRIDICT / PrimeNet | 本步 unknown。ePRIDICT 轨道版本会改变输入。PrimeNet 重训目录的「测试」不得记入原版暴露 |
| SimpleFixed | 不消费 PE 监督标签。exposure_status=not_applicable |
| TFM | 对拟用查询的 seen / verified_unseen：**unknown**。不得把 ClinVar 等已审计文库默认写成 TFM 历史。图勾选不导入 |
| DeepPrime6 / DeepPrime7 | 训练范围、测试划分、集成、部署：unknown。不得继承 DeepPrime ClinVar 配方。DeepPrime7 ≠ PE7 原代实验来源 |

R0 备忘：若后续用作者公开测试做工程身份核验，必须标注 `engineering_identity_only: true`，而不是新建「独立科学测试」标签。

---

## 3. 缓存 vs live（第三层要求分开）

| 层 | 位置 | 含义 |
|---|---|---|
| PE Arena 可行性审计缓存 | `可行性审计/原始资料/` | snapshot 2026-09-12/13；58 文件 SHA-256 已核。**不是**再分发许可 |
| 2026-09-17 live | GitHub/Zenodo HEAD 短哈希（A 的 `A.GIT.*`；B 的 live_checked） | 动态网页 ≠ 跨版本承诺 |
| 个人克隆 | `workspace/wangheyi/external` | 只读探查，**不是**冻结仓 |
| 草稿小快照 | `_drafts/A/snapshots/`、`_drafts/B/snapshots/` | 路径引用，不整目录复制 |

原文件不因本报告改写。
