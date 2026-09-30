# TFM Prime Editing 项目：模型与数据准备报告

> 历史报告：本文记录 2026-08-10 的旧四细胞协议。2026-08-12 的项目设计声明改为
> HEK293T 固定源域、其余 10 个细胞轮换评估；DLD1 不再是永久密封测试集。历史数值和
> 产物保持原样，仅用于复现；训练配置尚未迁移。

更新日期：2026-08-10

## 1. 当前结论

项目已经具备进入正式特征工程和重复评测的条件。

- 主 TFM 选用 **TabICL v2 回归器**。官方权重已下载，合成数据与真实 prime-editing 数据均已跑通。
- 传统基线已经就绪：ElasticNet、随机森林、XGBoost、小型 MLP。
- 专业参考模型已经准备：PRIDICT、PRIDICT2、DeepPrime、PrimeNet-noEpigenetics。
- 候选 pegRNA 可直接调用 PRIDICT2 的官方生成与打分流程；真实示例生成了 765 条候选并完成官方模型推理。
- TabPFN 代码环境已安装，官方权重需要用户接受一次许可证并设置 `TABPFN_TOKEN`，因此暂列备选。
- 截至本次检索，没有发现公开论文直接把通用表格基础模型用于 prime-editing 效率打分。竞赛中可以把“首次尝试 TFM 打分器”作为创新点，表述为检索范围内的观察。

## 2. 固定的数据隔离

主路线只比较 PE2max 条件，规则见 `configs/splits.yaml`。

| 用途 | 细胞 | 行数 | 靶位点数 | 可否参与拟合 |
|---|---:|---:|---:|---|
| 训练 | HEK293T + A549 | 8,023 | 3,553 | 可以 |
| 跨细胞验证/路线选择 | HeLa | 4,050 | 3,503 | 主路线不可以 |
| 最终密封测试 | DLD1 | 4,085 | 3,533 | 不可以 |

训练内部另建 5 折 `GroupKFold`，分组键是 `target_locus_id`。每个靶位点只属于一个验证折；五折中均不存在 HeLa 或 DLD1。缺失值填补、缩放、编码、特征选择和超参数搜索也必须遵守相同隔离。

DLD1 文件已完成行数、细胞身份和完整性审计。没有计算或查看任何 DLD1 模型指标。路线冻结开关仍为 `false`。

## 3. 数据集准备状态

### 3.1 主数据：DeepPrime Table S2

官方补充表已经下载并校验，四细胞 PE2max 数据已统一为 Parquet，并生成 split manifest 与数据审计。

这套数据很适合做跨细胞实验，因为同一批设计在多个细胞中测量。它的局限也很明确：HeLa 和 DLD1 与训练细胞共享了绝大部分设计。HeLa 相对训练集只有 7 个新靶位点、10 个新设计；DLD1 分别只有 8 和 9 个。因此：

- HeLa/DLD1 轨道回答“相同设计换细胞后能否迁移”；
- 训练内部的靶位点分组交叉验证回答“遇到新靶位点能否泛化”。

### 3.2 第二训练来源：PRIDICT2 Library-Diverse

PRIDICT2 官方补充表 2 共 29,803 条设计，包含多条件实验结果。已经抽取出 22,619 条有 HEK293T 标签的记录，形成 88 列的无泄漏训练表：

- 22,619 行；
- 11,863 个作者分组；
- 22,603 个唯一设计；
- 标签范围 0–93.39%；
- 排除了 PRIDICT、PRIDICT2、ePRIDICT 等现成模型分数列。

该来源使用 PE2 与整合报告系统，主四细胞数据使用 PE2max。它适合放在“多数据集预训练/扩展训练”路线中，并保留 `editor_system` 与 `assay_type`。严格 PE2max 公平比较仍只用 DeepPrime 四细胞数据。

PRIDICT2 补充表 7 另有 146 条阵列内源位点实验，其中 K562 有 146 个标签、HEK293T 有 56 个、HepG2 有 54 个。规模适合做外部验证或案例展示，不用于主训练。

### 3.3 PrimeNet 2025 数据

PrimeNet 官方仓库内附 125,907 行合并表，主要整合 PRIDICT1 与 PRIDICT2 数据，并增加染色质可及性和甲基化编码。文件名提供 HEK293T/K562 来源，合并总表本身没有清晰的细胞列，因此暂时作为外部模型配套数据保存，不直接并入主训练。

### 3.4 推荐的两条数据路线

1. **严格主路线**：DeepPrime PE2max；HEK293T+A549 训练，HeLa 选路线，DLD1 最终测试。
2. **多数据集扩展路线**：在不接触 HeLa/DLD1 的前提下，加入 PRIDICT2 的 HEK293T-PE2 数据；先做多来源学习，再用 HEK293T+A549-PE2max 校准。报告中单独标注该路线，避免把编辑器和测量系统差异混成纯粹的细胞差异。

## 4. TFM 与基线模型

### 4.1 主模型：TabICL v2

选择理由：

- 最新 v2 权重公开，可在本机 CPU 运行；
- 8,023 行、24 个特征的真实训练约 0.2 秒，HeLa 推理约 6.4 秒；
- 不需要为每个数据集训练大型神经网络；
- 1 个估计器已有效，8 个估计器没有改善初测相关性，因此首轮保留轻量设置；
- 在严格的靶位点分组交叉验证中排名第一。

### 4.2 传统重训基线

四个基线都使用与 TabICL 完全相同的训练数据、特征和折分：

- ElasticNet：线性、轻量、可解释下限；
- RandomForest：成熟非线性树模型；
- XGBoost：表格数据强基线；
- SmallMLP：小型神经网络基线。

这些模型已经在真实数据上完成最小运行测试，后续可直接加入重复实验与有限超参数搜索。

### 4.3 冻结专业参考

- **PRIDICT2**：候选生成和官方示例推理已通过；适合比较排序能力。
- **DeepPrime**：四个 PE2max 细胞的权重均能加载，真实样本推理已通过。
- **PrimeNet-noEpigenetics**：2025 公开模型，4,698,107 个参数；权重加载和前向推理通过。
- **PRIDICT**：原始官方代码已保存，用作历史参考。

PrimeNet 仓库中的完整表观模型权重 `PrimeNet.pth` 在官方原始文件中就是 4 MiB 截断文件，缺少 PyTorch ZIP 中央目录，无法加载；无表观版本权重完整可用。这个问题属于上游资源问题，已记录校验值，不能把完整表观模型写成“已跑通”。

2026 年 OptiPrime 是值得关注的新模型，目前检索到的是预印本，没有找到可直接复现的官方代码仓库。提交竞赛前应再检查一次。

## 5. 特征方案

文献中存在两套可以直接借用的成熟特征来源：

1. DeepPrime 数据与代码中已经计算好的长度、编辑位置、GC、熔解温度、RNA 最低自由能和 DeepSpCas9 等数值特征。
2. PRIDICT2 补充表 1 给出完整特征说明，补充表 2 提供 128 个实验、序列、结构和模型输出字段。

项目采用三层特征集：

- **F0（已运行）**：24 个成熟数值特征，用于快速验证和公平基线；
- **F1（正式主集）**：目标 70–100 列，加入局部碱基、PAM、连续碱基风险、更多结构与实验条件；
- **F2（消融）**：位置级碱基编码和少量有生物意义的交互项。

以下字段禁止进入训练特征：

- 字面细胞系名称；
- 数据集 ID、来源行号、作者给定折号；
- PRIDICT/DeepPrime/PrimeNet 的预测分数；
- 用验证集或测试集计算的均值、缩放参数、目标统计量。

## 6. 初步可行性结果

### 6.1 训练细胞内部：新靶位点 5 折

固定 24 特征、无调参烟雾测试，指标为 Spearman：

| 模型 | 五折平均 | 标准差 |
|---|---:|---:|
| TabICL | **0.433** | 0.019 |
| SmallMLP | 0.355 | 0.024 |
| ElasticNet | 0.355 | 0.026 |
| XGBoost | 0.347 | 0.010 |
| RandomForest | 0.334 | 0.015 |

TabICL 在五个折上都高于四个基线，说明它没有依赖单一划分偶然获胜。

### 6.2 HeLa 跨细胞初测

训练仍只使用 HEK293T+A549：

| 模型 | HeLa Spearman |
|---|---:|
| RandomForest | **0.761** |
| TabICL | **0.696** |
| XGBoost | 0.685 |
| SmallMLP | 0.571 |
| ElasticNet | 0.433 |

TabICL 跑过了四个基线中的三个，距离当前最好的随机森林约 0.066。这个结果已经足以消除“一个基线都跑不过”的主要风险。随机森林在相同设计跨细胞时表现突出；TabICL 在新靶位点分组测试中更强。两类结果可以共同构成竞赛叙事。

以上都属于固定参数的首轮可行性测试。正式结论需要重复随机种子、有限调参、置信区间和消融实验。

## 7. 当前待办与进入正式训练的门槛

1. 把 F1 的 70–100 个字段落成统一特征表，并对两来源做字段覆盖率审计。
2. 先在训练细胞 5 折内选择 F1/F2、缺失值策略和有限超参数。
3. 冻结候选路线后只使用 HeLa 做一次主要路线比较；保留单独 few-shot HeLa 实验。
4. 写入 `route_frozen: true` 后才允许计算一次 DLD1 最终指标。
5. 如需启用 TabPFN，在本机访问 Prior Labs 完成许可证后设置环境变量 `TABPFN_TOKEN`；不要把令牌写进代码或聊天记录。

## 8. 关键文件

- 数据切分规则：`configs/splits.yaml`
- 特征规划：`configs/features.yaml`
- 模型规划：`configs/models.yaml`
- 资源与校验：`workspace/wangheyi/configs/assets.yaml`、`workspace/wangheyi/configs/recent_models.yaml`
- DeepPrime 四细胞数据：`data/deepprime/processed/pe2max/`
- PRIDICT2 HEK293T 数据：`data/pridict2/processed/`
- 分组交叉验证结果：`workspace/wangheyi/reports/benchmarks/group_cv_training_cells.json`
- HeLa 初测：`workspace/wangheyi/reports/smoke/baselines_HeLa.json`、`workspace/wangheyi/reports/smoke/tabicl_1est_HeLa.json`

## 9. 官方来源

- PRIDICT2 论文与数据：<https://www.nature.com/articles/s41587-024-02268-2>
- PRIDICT2 代码：<https://github.com/uzh-dqbm-cmi/PRIDICT2>
- DeepPrime 论文：<https://www.cell.com/cell/fulltext/S0092-8674(23)00331-8>
- DeepPrime 代码：<https://github.com/hkimlab/DeepPrime>
- PrimeNet 论文：<https://pmc.ncbi.nlm.nih.gov/articles/PMC12204610/>
- PrimeNet 代码：<https://github.com/bm2-lab/PrimeNet>
- TabICL v2：<https://arxiv.org/abs/2602.11139> 与 <https://github.com/soda-inria/tabicl>
- TabPFN：<https://www.nature.com/articles/s41586-024-08328-6> 与 <https://github.com/PriorLabs/TabPFN>
- OptiPrime 预印本：<https://www.biorxiv.org/content/10.64898/2026.02.20.706353v1>
