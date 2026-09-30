# S03 暴露分列记录（Agent B 草稿）

日期：2026-09-17。decision：提案 / 未验证。  
作者 test、逐 fold、完整集成、发布部署**分开建记录**。五折平均不自动等于每行折外。公开测试只可用于 R0 工程核验身份，**不得**再标为独立科学测试。  
工程试跑名单 ≠ 正式母集。DeepPrime ClinVar **不能**当 PRIDICT2.0 新监督。

暴露轴与可执行/可学习/资产轴独立。本步不做查询级 seen 认证。

---

## DeepPrime.GuideRNA_existing / base

| 记录类 | 内容 | 状态 |
|---|---|---|
| 作者 test | yumin-c 配方 b97a1b7：字面 Test 排除，非 Test 259910 / Test 28883 | 配方线索；**不是**已核部署权重的暴露证明 |
| 逐 fold | train_base `n_models=5` 是集成成员，不是数据五折的逐行 OOF | unknown 是否与 Test 列同一划分 |
| 完整集成 | 发布推理平均 model_0..4 | 权重文件在个人克隆；未跑 |
| 发布部署 | Genet / hkimlab 检查点树 | 是否等于 b97a1b7 训练产物：unknown |
| 近缘位点 | 可行性审计有部分重叠例子 CSV | 未认证全部阶段 |
| R0 | 作者公开 Test 只可作工程身份 | 本步未跑 |

## DeepPrime.DeepPrime_generate

生成空间 ≠ 训练成员。对 ClinVar/Small 的暴露：unknown。不得用生成条数当实验量。

## DeepPrime.base_and_FT_family

| 记录类 | 内容 | 状态 |
|---|---|---|
| 作者 test | Small 子表（A549–PE2max、HEK293T–PE2 等）可行性审计配方 | 非正式权重认证 |
| 逐 fold | unknown | unknown |
| 完整集成 | FT 常见 20 个 `final_model_*` | 未跑；不得与 base 五成员混记 |
| 发布部署 | 细胞×编辑器目录名 | 无匹配时只能登记外推，不能改检查点冒充 |

## DeepPrime.Off_specified_site

训练成员 unknown。yumin-c 有 `train_off.py`。作者 test / fold / 集成 / 部署：除「仓库宣布 PE2-off 五成员」外均为 unknown。指定位点打分暴露 ≠ 全基因组发现暴露。

## PRIDICT.v1_intended_unintended_unedited

| 记录类 | 内容 | 状态 |
|---|---|---|
| 作者 test | Library-1 类文库（论文 n≈92423） | 成员清单未在本步核文件 |
| 逐 fold | 本地 run_0..4 存在 | 是否数据折 vs 随机种子集成：unknown |
| 完整集成 | 五 run 平均是否为论文数字 | unknown |
| 发布部署 | 本地推理默认未知 | unknown |

## PRIDICT2.deeppridict_existing_candidate

| 记录类 | 内容 | 状态 |
|---|---|---|
| 作者 test（Diverse） | 有 per-fold 与 5-fold 均值 | 均值 ≠ 逐行 OOF |
| 作者 test（DeepPrime ClinVar） | Model B 使用全部 288793 行，**含**原 DeepPrime Test | **不是**新 N；**不是**共同未见 |
| 逐 fold | run_0..4 | 须逐条记录 |
| 完整集成 | `--use_5folds` 平均 0–4 | 与默认部署不同记录 |
| 发布部署 | 默认 `run_ids=[0]`（fold-1） | 缓存 predict.py 静态观察，未跑 |
| 额外实验 | 2023-12-22 exp | **不是**默认发布 |

百分位绑定 `20230913_Library_Diverse_Ranking_Percentile.csv`，不得在 PE Arena 测试集重定义。

## PRIDICT2.pegRNA_design_generate

生成选项（silent bystander 等）会改变产物。B1 必须关闭。生成候选对训练库的暴露 unknown。

## DeepPE 三子模型

作者 HT 文库成员：unknown。作者 test / fold / 集成 / 部署：unknown。不得把网页枚举设计数当测试集。

## OptiPrime.PREDICT_PE / DESIGN_PE

论文新实验与复用须分列。对 PE Arena 拟用查询的暴露：unknown。DESIGN 生成空间单独记录。

## MinsePIE.relative_insertion

| 记录类 | 内容 | 状态 |
|---|---|---|
| 作者 test | `test_size=0.3` seed=0 | **不是**五折 |
| 逐 fold | 无五折记录 | not_applicable 或 unknown |
| 完整集成 | unknown（是否单模型） | unknown |
| 发布部署 | v3.0.1 | 权重未取回 |

相对插入标签 ≠ 绝对效率标签。

## OPED / Easy-Prime / PrimeDesign / ePRIDICT / PrimeNet

作者 test / fold / ensemble / deploy：本步 **unknown**（ePRIDICT 轨道版本会改变输入，须在取得后另建记录）。PrimeNet 重训目录的「测试」不得记入原版暴露。

## SimpleFixed

不消费 PE 监督标签。exposure_status=not_applicable。

## TFM.unpublished_ordinary_baseline

对拟用查询的 seen / verified_unseen：**unknown**。不得把 ClinVar 等已审计文库默认写成 TFM 历史。图勾选不导入。

## DeepPrime6.candidate / DeepPrime7.candidate

训练范围、测试划分、集成、部署：unknown。不得继承 DeepPrime ClinVar 配方。DeepPrime7 ≠ PE7 原代实验来源。

---

R0 备忘：若后续用作者公开测试做工程身份核验，必须在该次记录上标注 `engineering_identity_only: true`，并引用本文件对应行，而不是新建「独立科学测试」标签。
