# Prime Editing 文献横评、项目背景与研究动机

> 版本：v0.1（草案）
> 日期：2026-08-17
> 范围：`projects/prime-editing-tfm/reference-papers-uniparser/` 下 46 篇论文的机器解析全文
> 方法：5 个并行 subagent 分组精读（PE 奠基与蛋白工程 / pegRNA 设计工具 / ML 预测与数据 / 新型系统与大片段编辑 / 应用递送综述与 TFM 方法），再由项目组横向合成
> 注意：本文引用的定量数字来自 PDF 解析文本，存在个别 OCR 噪声；正式对外使用前应逐条回到原文或补充表核对。

---

## 0. 一页结论

Prime Editing（PE）已经走完“从 0 到 1”的技术发明阶段，进入“从大量合法候选中选出真正高效 pegRNA”的工程化与预测阶段。46 篇文献的横向比较显示：

1. **规则能生成候选，但不能可靠排序。** 2021 年前后的设计工具（PrimeDesign、pegFinder、PnB Designer、pegIT、PE-Designer）以规则枚举和启发式打分为主；PnB 的 `pegRNA Score` 与实验效率仅弱相关，PrimeDesign 推荐的 20 个内源位点中仅 35% 平均编辑 ≥10%。
2. **机器学习已证明排序价值，但跨细胞/跨实验室仍是核心短板。** PRIDICT 在自有测试集 Spearman 0.85，跨实验室降至 0.55；DeepPE 在 PRIDICT 数据上仅 0.20。PRIDICT2.0（训练规模 >40 万条）与 ePRIDICT 联合后，在染色质差异位点上 R 从 0.41 提升到 0.66，说明“序列 + 染色质上下文”是当前最有效的建模路线。
3. **编辑效率由五层因素共同决定：编辑器蛋白 × pegRNA 设计 × DNA 修复 × 染色质 × 递送/表达。** 同一组合 PE4max+epegRNA 在 MMR 正常的 HeLa 可提升 72 倍，在 MMR 缺陷的 HEK293T 仅提升 3.5 倍；同一条 pegRNA 在不同染色质位点的效率可从 0 到 94%。任何忽略上下文的预测模型都会系统性失准。
4. **数据已经足够大，但“统一、可审计、防泄漏”的数据工程仍是空白。** DeepPrime 补充表（410,531 行原始行，381,035 行 on-target）与 PRIDICT2 补充表（83,623 条观察）是目前最大的两个公开训练资源，但序列方向、标签口径、测量体系、实验身份并不天然一致。
5. **本项目的定位因此清晰：不重新发明候选生成或编辑器，而是在统一数据之上，构建一个轻量、可迁移、可解释的表格基础模型（TFM）评分器，回答“同一靶点的众多 pegRNA 候选，哪个更可能在未见过的细胞/条件下更高效”。**
6. **真实实验是多轮的，而 TFM 的显式 context 恰好支持“随做随加、即时更新”的闭环。** 固定 16/32/64/128-shot 只是单轮特例；更自然的用法是：先做第一轮小批量实验，把结果追加进 context 后立刻重新评分剩余候选，再用 Bayesian optimization（BO）/不确定性+多样性采集函数选下一轮实验，直到预算或目标满足。整个过程无需重新训练模型，这是深度模型难以具备的滚动决策能力。

---

## 1. Prime Editing 技术背景

### 1.1 从碱基编辑到 Prime Editing

2016 年 Liu 等报道碱基编辑器 BE1–BE3，首次实现无需 DNA 双链断裂（DSB）和供体模板的 C→T/G→A 单碱基编辑，在四种细胞系中永久纠正总 DNA 的 15–75%，indel 通常 ≤1%。碱基编辑确立了“无 DSB + 操纵 DNA 修复”的范式，但只能完成有限类型的单碱基转换，不能做颠换、插入或删除。

2019 年 Liu 等发表 Prime Editing：将 SpCas9(H840A) 切口酶与逆转录酶（RT）融合，由 pegRNA 携带 spacer、primer binding site（PBS）和 reverse transcription template（RTT）。PE1 为初代系统；PE2 引入五突变 M-MLV RT；PE3/PE3b 增加第二条 nicking sgRNA。论文在人类细胞中执行了超过 175 种编辑，覆盖全部 12 类点突变、≤44 bp 插入、≤80 bp 删除和组合编辑，PE3 典型效率 20–50%、indel 1–10%，理论上可覆盖约 89% 的 ClinVar 致病变异。PE 由此成为“搜索-替换”式通用精准编辑平台。

### 1.2 pegRNA 是效率的核心设计对象

pegRNA 由三部分组成：

- **spacer**：决定靶点与 PAM；
- **PBS**：与切口链 3' 端杂交，启动逆转录；
- **RTT**：编码目标编辑及同源臂。

同一目标编辑通常存在大量满足基本规则的候选。早期文献给出的经验区间为 PBS 8–15 nt、RTT 10–20 nt（大编辑更长），推荐初筛 PBS 10/13/15 nt × 3 种 RTT 的 3×3 矩阵，并避免 ≥4 连续 U（U6 终止风险）与 RTT 首碱基 C。但多篇论文一致承认：**最优 PBS/RTT 组合“位点依赖、不可由简单规则预测”，往往需要几十条候选实验筛选。** 这正是计算预测的原始动机。

### 1.3 已形成的技术改进路线

| 轮次 | 代表工作 | 关键内容 | 关键数字（来自解析文本） |
| --- | --- | --- | --- |
| 蛋白工程 | PE4/PE5/PEmax（2021） | MMR 抑制 + 密码子/NLS/接头优化 | PE4 较 PE2 在 MMR+ 细胞平均 6.5 倍、MMR− 细胞 2.0 倍；PEmax 在 HeLa 平均 2.8 倍 |
| pegRNA 工程 | epegRNA（2022） | 3' 端结构 motif 抗降解 | HEK293T/K562/HeLa/U2OS 分别提升 1.5/2.4/3.1/5.6 倍 |
| 修复调控 | Loizou 2022 / PE4/PE5 | MMR 识别并逆转 PE 中间体 | MMR 缺失使效率提高 2–17 倍；1 nt 插入在 ΔMLH1 vs WT 差 23–28 倍 |
| 染色质 | P65 招募（2023）、Li & Shendure（2024） | 染色质开放度直接决定效率 | 同靶点跨位点效率 0–94%；CRISPRa 最高提升 21.9 倍 |
| 紧凑/高效编辑器 | PE6a–g（2023）、PE7（2024） | 紧凑 RT、La 稳定 pegRNA | 编辑器缩小 516–810 bp；PE7+PE5 中位效率 50.2% |
| 低错误编辑器 | vPE（2025） | 切口松弛突变抑制 indel | 效率相当，indel 最多降 60 倍，edit:indel 比 543:1 |
| 体内递送 | 双 AAV（2024） | intein 拆分 + epegRNA + bystander | 小鼠脑/肝/心分别 42%/46%/11% |

---

## 2. 46 篇文献的横向对比

### 2.1 文献版图：五条主线

#### 主线 A：PE 奠基与编辑器/pegRNA/修复工程（10 篇）
从 PE1–PE3 的发明，到 PE4/PE5/PEmax、epegRNA、PE6/PE7、vPE，形成了“蛋白轴、pegRNA 轴、细胞修复轴”三条可叠加但强交互的优化路径。代表证据：PE4max+epegRNA 相对 PE2+普通 pegRNA 在 HeLa 平均提升 72 倍，而在 HEK293T 仅 3.5 倍——说明**策略组合 × 细胞背景的交互效应极大，预测模型必须显式编码编辑器版本、pegRNA 骨架和 MMR 状态**。

#### 主线 B：pegRNA 设计工具（8 篇）
PE-Designer、PrimeDesign/PrimeVar、pegFinder、PnB Designer、pegIT、PlantPegDesigner、EditABLE 的共性：输入参考/目标序列，枚举 spacer/PBS/RTT/ngRNA 候选，再用规则排序。横向比较发现：

- PBS 策略分化：默认 13 nt（PrimeDesign/PnB/pegIT）、GC 公式 `24 − GC%/5`（pegFinder）、Tm=30°C 定向选长（植物）。
- 规则能筛选但不能精确排序：PnB 惩罚分与效率仅弱相关；PrimeDesign 20 个内源位点中仅 35% 平均编辑 ≥10%。
- 已验证的设计规则包括：PAM 破坏平均提升 1.8 倍；植物 PBS Tm=30°C 提升 1.5–4.3 倍；dual-pegRNA 平均提升 4.2 倍（最高 45.8 倍）。
- 2026 年的 EditABLE 开始把 PRIDICT2.0/ePRIDICT 作为 ML 精选层，标志领域从“规则枚举”走向“规则粗筛 + ML 精选”。

#### 主线 C：效率预测模型与大规模数据（8 篇）
PRIDICT（92,423 条 pegRNA / 13,349 个致病变异，双向注意力 RNN，同时预测目标编辑与副产物）是该路线的底座。后续工作在其数据与标签体系上不断扩展：

| 模型/资源 | 输入 | 训练数据 | 主要指标 | 泛化表现 |
| --- | --- | --- | --- | --- |
| PRIDICT 2023 | 序列 + 67 手工特征 | 92,423 条，HEK293T | 目标编辑 Spearman 0.85 | 跨实验室降至 0.55；DeepPE 在其数据仅 0.20 |
| PRIDICT2.0 2025/2026 | 序列，支持 1–40 bp | >40 万条，HEK293T/K562 | HEK293T R=0.91、K562 R=0.81 | K562-MLH1dn 上 HEK 模型 R=0.88；小鼠肝体内 R=0.70 |
| ePRIDICT 2025 | 455 个 ENCODE 染色质特征 | K562 TRIP 1,182 位点 | R=0.67 | 与 PRIDICT2.0 联合：跨染色质位点 R 0.41→0.66 |
| PrimeNet 2025 | 8 通道 pseudo-image（碱基 + DNase + 甲基化 + 功能域） | HEK293T 107,165 / K562 18,742 | 有效编辑 Spearman 0.94（HEK）/0.82（K562） | 无真正外部验证 |
| crispAIPE 2025 | transformer + Dirichlet 不确定性 | PRIDICT Library-1 | 总体 Spearman 0.881 | 预印本，多细胞证据弱 |
| DeepPrime 数据 | 四细胞 PE2max 主表 | 410,531 原始行（381,035 on-target） | 本项目主数据 | 原始工作簿含公式错误、重复行等异常，需合同化处理 |
| Sensor/SPE | TP53 >28,000 条；NPC1/BRCA2 1,404 个变异 | 高信噪比功能筛选 | sensor 与内源编辑 Spearman ≥0.9 | 单体系为主，适合外部验证 |

共同规律：**同源数据上 R 可达 0.85–0.95，跨实验室/跨细胞普遍回落到 0.4–0.6；加入染色质特征可显著缓解，但尚未解决。**

#### 主线 D：新型编辑系统与大片段编辑（10 篇）
twinPE、PRIME-Del、HOPE、sPE/petRNA、Cas12a circular PE、TJ-PE、GRAND、PASTE、PrimeRoot、evoPASSIGE 的共同趋势：

- 设计对象从“单条 pegRNA”扩展到“pegRNA 对/模块化模板”，新增互补/同源关系、PAM-in 距离、flap 重叠长度、attB/attP 安装效率等特征。
- 长度-效率曲线强衰减：GRAND 150 bp 插入 42–50%，458 bp 降至 0.38%；TJ-PE 200/300/500 bp 插入 50.5%/35.1%/11.4%。
- 效率与纯度必须联合预测：PRIME-Del 10 kb 删除接头干净率 97% vs Cas9 42%；HOPE 效率接近最优 PE3 的同时 indel 降低 6–11 倍。
- 多阶段瓶颈需要拆分建模：PASTE/evoPASSIGE 显示“PE 安装 att 位点”与“整合酶重组”是两个可分离步骤，最优 attB 长度在两阶段甚至冲突。
- 染色质继续决定整合：attB/attP 安装效率与 H3K27ac/H3K4me3 正相关、与 H3K9me3 负相关。

#### 主线 E：递送、应用、综述与 TFM 方法（10 篇）
- 体内递送：双 AAV 使小鼠脑/肝/心编辑达 42%/46%/11%，但递送仍是最大瓶颈；AAV 4.7 kb 限制驱动紧凑编辑器与拆分系统。
- 报告系统：PEAR 荧光富集可将成功编辑细胞比例提升至 84%，提示未来可用高信噪比报告子产生训练标签。
- 机制综述：MMR、HLTF、TREX1/2、FEN1 等修复因子决定 PE 中间体命运；“修复结果决定编辑成败”已成为共识。
- TFM 方法：TL-ANDI 针对 TabPFN 上下文预算有限和源-目标分布偏移提出后验感知最优传输蒸馏 + 残差校准；MICP 用聚类路由与固定预算提示器把 TabPFN 扩展到大数据。两者与本项目“有限上下文 + 跨细胞少样本迁移”问题完全同构。

### 2.2 五个最重要的横评结论

1. **效率是多层条件共同作用的结果，不是纯序列函数。** 序列模型只能解释主效应；MMR 状态、染色质、pegRNA 3' 稳定性、递送/表达必须作为可观测上下文进入模型或作为迁移学习的目标域变量。
2. **“候选生成”与“效率排序”是两个应当解耦的任务。** 设计工具负责全候选枚举和合法性过滤；排序层应交给数据驱动模型。EditABLE 已经验证了“规则粗筛 + ML 精选”的产品形态。
3. **序列 + 染色质上下文是当前最强公开路线。** ePRIDICT 联合 PRIDICT2.0 的增益（0.41→0.66）比任何单模型微调都更稳定；PrimeNet 的表观通道在 K562 达到 0.82。
4. **多来源数据整合的真正难点不是规模，而是语义统一与防泄漏。** 四种测量体系（自靶向整合文库、TRIP 染色质文库、内源测序、sensor 配对）、三类标签（编辑/未编辑/错误编辑）、不同坐标起点和序列方向，使“同名特征”未必可比。
5. **领域缺的不是又一个更深的模型，而是一个公平、可复现、面向跨细胞与少样本的统一基准。** 现有模型很少做零样本跨实验室验证；没有公开的 TFM 基线；不确定性量化刚起步；sensor/SPE 等高质量外部数据尚未被主流模型系统使用。
6. **几乎所有现有工具都是“一次预测、静态交付”，没有把“多轮实验—结果回流—下一轮选点”做成原生能力。** PRIDICT2/ePRIDICT 输出分数后流程就结束了；真实实验者会做第一轮、看结果、改设计、做第二轮。TFM 的 context 可以在每轮后即时追加新标签、更新排序和采集函数，天然适合把 pegRNA 筛选升级为多轮主动学习/BO 闭环。

---

## 3. 这些工作对 Prime Editing 领域的影响

### 3.1 已产生的影响

- **把 PE 从“可行”变成“可常规使用”**：PE1→PE7 与 epegRNA、双 AAV 递送共同把典型效率从百分之几提升到细胞水平 20–50%、体内水平 40% 上下。
- **把 pegRNA 设计从手工试错变成规模化流程**：PrimeDesign、PnB、pegIT 使全基因组/ClinVar 批量设计成为可能；PrimeVar 覆盖 69,481 个致病变异，PnB 覆盖 109,565 个变异。
- **把效率预测变成设计闭环的一环**：PRIDICT/PRIDICT2 证明高评分候选在体外中位效率高 12 倍、体内高 10 倍，使“先评分、后实验”成为标准操作。
- **把染色质与修复调控纳入设计空间**：Li & Shendure 2024 和 ePRIDICT 证明染色质模型可对内源靶点排序；MMR 逃避/连续替换设计成为提高编辑与纯度的可学习特征。
- **把 PE 的适用范围扩展到大片段编辑与治疗**：twinPE、PASTE、PrimeRoot、evoPASSIGE 实现了 kb 级整合；功能筛选（SPE、TP53 sensor）证明 PE 可支撑变异解读。

### 3.2 尚未解决的问题

- **跨细胞/跨实验室泛化**：所有模型的相关系数在外部数据上显著下降，最优模型仍不稳定。
- **真正防泄漏的统一数据契约**：公开模型大多按自己定义的 split 报告，少有多来源、按靶位点分组、密封测试的完整基准。
- **少样本迁移与多轮实验闭环**：新细胞/新编辑系统往往只有几十到几百个标注样本，现有深度模型需要重新训练或微调；更关键的是，真实实验是分批进行的——第一轮结果出来后，实验者会修改 PBS/RTT、候选或靶点再做第二轮。现有工具和模型几乎都是“一次打分、静态交付”，没有把“上一轮结果即时进入模型、指导下一轮选点”做成标准能力。
- **可解释性与不确定性**：crispAIPE 刚开始做不确定性；特征重要性多为计算层面证据，缺少配对湿实验验证。
- **轻量可用工具**：PRIDICT2/PrimeNet 需要专门环境或权重；面向普通实验者、可本地运行、支持自定义少样本适配的评分工具仍然缺乏。

---

## 4. 本项目背景（结合仓库现状）

### 4.1 项目定位

本项目面向第一届全球大学生生命科学挑战赛“AI 基因编辑与核酸工具设计”赛道，目标是：

> 输入一个目标编辑，先由 PRIDICT2 兼容生成器枚举合法 pegRNA 候选，再由以 TFM（TabICL/TabPFN）为核心的评分器预测编辑效率并排序；模型应在未见细胞上具备跨细胞迁移能力，并能利用用户少量实验数据快速适配。

项目不重新发明编辑器，也不替代候选生成规则，而是补齐“**候选排序层**”。

### 4.2 现有数据与工程基础

- **主数据**：DeepPrime Supplementary Table S2，固定 PE2max 路线。HEK293T+A549 训练 8,023 行 / 3,553 靶点；HeLa 路线选择 4,050 行 / 3,503 靶点；DLD1 密封测试 4,085 行 / 3,533 靶点；内部按 `target_locus_id` 做 5 折 GroupKFold。
- **扩展数据**：PRIDICT2 Library-Diverse 抽取 HEK293T 22,619 行 / 11,863 目标组 / 22,603 个唯一设计，作为多数据集扩展路线；PrimeNet 125,907 行作为外部参考。
- **统一数据包 v1.1**：on-target 465,080 条观察、clean-training 465,067 条；F0 17 列、F1 sequence 73 列、F1 context 82 列已冻结；所有 Tm/MFE 按固定软件与参数重算；异常行隔离、来源可追溯。
- **候选生成器**：模型无关的 PRIDICT2 兼容 PE2-NGG 生成器，输出候选、PE3/PE3b guide、NGS primer 与 73 列冻结特征。
- **模型栈**：TabICL v2 为主 TFM；TabPFN 为备选；ElasticNet/RandomForest/XGBoost/SmallMLP 为同划分重训基线；PRIDICT/PRIDICT2/DeepPrime/PrimeNet 作为冻结外部参考。
- **方法学组件**：TL-ANDI 流水线用于上下文受限的少样本迁移；跨细胞 0/16/32/64/128-shot、5 个固定种子、嵌套 context、共享 query 的评估协议已配置化。在此基础上预留**多轮实验接口**：每轮实验的新标签可追加进 TFM context 即时更新排序，下一轮候选由 BO/不确定性+多样性采集函数决定。

### 4.3 实验纪律

- 所有可学习步骤只能用 HEK293T+A549 训练数据；
- 内部验证按 `target_locus_id` 分组；
- HeLa 只用于路线选择；DLD1 在路线冻结前不查看模型指标；
- 多轮 BO 中，每轮被选中的靶点标注进入 context 后必须从该轮的 query 中移除，禁止“已看过标签的靶点再评估自己”；每轮 context 追加都要记录 round、来源和模型版本；
- 零样本特征禁止字面细胞名、来源行号、作者模型预测分数和全数据统计量；
- 大文件与权重通过资产清单 + SHA-256 复现，不入 Git。

---

## 5. 研究 Motivation（逐条论证）

### M1. 候选空间巨大，而现有设计工具只能“粗筛”，不能可靠排序

PrimeDesign 对 69,481 个 ClinVar 变异平均每个给出 3.7 个 spacer，并对每个 spacer 枚举 PBS 10–17 nt × RTT 10–80 nt；PnB 对 109,565 个变异生成全量候选。面对几十条候选，实验者需要排序依据，但：

- PnB 的启发式 `pegRNA Score` 与实验效率仅弱相关；
- PrimeDesign 内源验证中仅 35% 位点平均编辑 ≥10%；
- 2022 Protocol 明确推荐 9 条 epegRNA 初筛矩阵，意味着默认仍需大量实验。

**本项目动机**：把排序从规则交给数据，在合法候选上训练 TFM 评分器，直接输出效率排序与 top-k 推荐。

### M2. 多来源数据规模已足够，但缺少统一、可审计、防泄漏的数据契约

PRIDICT Library-1（92,423 条）、PRIDICT2.0（>40 万条）、DeepPrime 工作簿（410,531 行）提供了足够的训练规模。但不同来源在序列方向、坐标起点、标签口径、测量体系上不一致；原始工作簿还存在公式错误、重复行、mismatch sheet 无序列等异常。直接合并会导致“同名特征不同义”、批次混淆和同一靶点跨折泄漏。

**本项目动机**：建立合同化的统一数据包（输入哈希、行数锁定、序列方向规范、稳定 ID、异常隔离、按 `target_locus_id` 分组），让任何模型在同一防泄漏基准上比较。

### M3. 跨细胞/跨实验室泛化是领域最痛、也最有价值的未解决问题

文献给出了清晰证据：

- PRIDICT 自有测试 R=0.85，跨实验室 R=0.55；DeepPE 在 PRIDICT 数据仅 0.20；
- PE4max+epegRNA 增益在 HeLa 为 72 倍、HEK293T 为 3.5 倍；
- 同一条 pegRNA 跨染色质位点效率 0–94%；
- HEK293T 天然 MMR 缺陷，其数据学到的规则不能直接迁移到 MMR 正常细胞。

**本项目动机**：用 HEK293T+A549 训练、HeLa 做跨细胞路线选择、DLD1 做密封测试，并显式编码 MMR/编辑器/实验体系，系统回答“相同设计换细胞后模型还能否排序”。

### M4. 真实实验是多轮滚动的；显式 context 支持“做完一轮、把结果加进去、再决定下一轮”，并自然升级为 BO

这是本项目区别于“一次性预测工具”的关键设计。pegRNA 筛选在实验室里几乎不会一次做几百条就结束，而是分批进行：先做第一轮小批量，观察哪些候选有效、哪些靶点异常，再修改 PBS/RTT、候选或靶点，做第二轮、第三轮，直到达到目标或预算耗尽。

传统深度模型的痛点在于：每来一批新数据就要重新训练或微调，计算成本高、结果不稳定，且新细胞/新体系往往没有足够数据支撑重训。规则工具则完全不吸收新数据。而 TFM 的推理完全由显式 context 驱动：

- **Round 0（零样本）**：把源域训练数据 + 本轮候选作为 context，给出初始效率排序与不确定性；
- **Round 1**：按初始排序或采集函数选出一小批候选做湿实验，得到真实标签；
- **Context 即时更新**：把第一轮结果直接追加进 context，**无需任何梯度更新**，立即得到对剩余候选的新排序；
- **Round 2+（BO）**：以 TFM 作为 surrogate，用“预测效率 + 不确定性 + 候选多样性”构造 acquisition function，选择下一批最有信息量的实验；每一轮结果继续回流 context；
- **停止条件**：预算耗尽、top-k 候选达到预设效率阈值，或两轮之间的排序不再明显变化。

这样，固定的 16/32/64/128-shot 只是“单轮、一次性 context”的特例；更一般的协议是**多轮、每轮 K-shot、context 滚动增长**。在同等总湿实验预算下，应比较：

1. 一次性 K-shot（当前静态协议）；
2. 每轮随机选点；
3. 规则工具选点（PAM 破坏、PBS Tm、GC 等）；
4. TFM + uncertainty sampling；
5. TFM + BO（联合效率与多样性）。

文献证据也支持这个方向：crispAIPE 已经证明不确定性输出能识别高置信预测；PEAR 这类报告子系统可以快速产生高信噪比标签；sensor 文库则说明经验编辑率能显著降低跨位点噪声。但目前没有任何公开工作把“TFM context 滚动更新 + 多轮 BO”用于 pegRNA 筛选。

**本项目动机**：把 pegRNA 筛选定义为一个**多轮主动学习/BO 闭环问题**。交付的不只是一次性排序器，而是一个“实验—回流—重排序—下一轮选点”的工作流；用仿真（在训练细胞内部 holdout 与 HeLa 历史数据上回放多轮选择，DLD1 不参与）先证明协议，再进入真实湿实验。

### M5. 单轮少样本适配是基础能力，需要“不做梯度更新”即可提升

新细胞、新编辑系统或新物种往往只有几十个有标签靶点。现有深度模型通常需要冻结权重微调或重新训练，计算与数据成本高。TFM 的 in-context learning 天然适合该场景：把源域数据与少量目标域标注作为上下文，无需梯度更新即可推理。

- TL-ANDI 证明：直接混合异质源域会负迁移，需要后验感知锚点选择与残差校准；
- MICP 证明：有限上下文预算下可用聚类路由组织异构表格数据；
- 本项目的 16/32/64/128-shot 配对协议是 M4 多轮闭环的单轮基线，先证明“加入少量标注就能提升”，再扩展到逐轮滚动。

**本项目动机**：先验证“零样本跨细胞排序”与“32/64 个目标细胞靶点标注即可明显提升”，再把同样的 context 机制用于多轮 BO。

### M6. 预测工具必须能解释、能量化不确定性，才能指导下一轮湿实验

crispAIPE 显示不确定性量化可识别高置信预测；Li & Shendure 与 Song 显示染色质特征是决定性的但尚未进入大多数工具。项目内部扰动实验已能指出模型依赖的特征组，但仍停留在计算层面。在多轮实验里，可解释性和不确定性不是附属品，而是采集函数的直接输入：选择哪些候选做下一轮，取决于模型预测了什么、对什么不确定、哪些特征方向最值得探索。

**本项目动机**：在 TFM 评分器上做分组扰动、条件置换和正交化解释，提出可验证特征假设；再用“高分候选 vs 一对一匹配对照”的配对湿实验，检验模型筛选能力和关键特征的生物学相关性。目标不是宣称分子机制，而是形成“预测→选点→湿实验→context 回流→修正模型与下一轮选点”的闭环。

### M7. 轻量、可复现、面向真实数据与真实验证

现有高质量预测器通常绑定大型深度学习模型或专用数据库；竞赛强调“真问题、真数据、真验证”。本项目以表格特征（70–100 列）和 TFM 为主，训练/推理轻量，普通机器可运行；数据、配置、代码和评估协议版本化；外部模型结果单独标记为审计参考。最终交付物是可在新数据上复现的候选评分流程，而不是一个只在论文数据上高分的大模型。多轮 BO 的“context 只增不改”特性进一步降低了版本管理与复现成本：每一轮的新增标签都有来源记录，可完整审计。

---

## 6. 本项目要回答的核心研究问题

| 编号 | 研究问题 | 对应证据/数据 | 主要指标 |
| --- | --- | --- | --- |
| Q1 | 在训练细胞的新靶点上，TFM 能否比传统基线和规则工具更准确地排序 pegRNA？ | HEK293T+A549 内部 GroupKFold | Spearman、MAE、top-k 命中 |
| Q2 | 相同设计跨细胞时，模型能否迁移到 HeLa/DLD1？ | 四细胞 DeepPrime PE2max | 零样本 Spearman、相对基线提升 |
| Q3 | 单轮少量目标细胞标注（16/32/64/128 靶点）能否稳定提升排序？ | 嵌套 context/query、5 种子 | 相对零样本提升、跨种子稳定性 |
| Q4 | 在多轮、固定总预算下，“每轮实验→context 回流→BO 选下一轮”能否超过一次性 K-shot、随机选点和规则选点？ | HeLa 历史数据回放仿真 + 真实湿实验 | 等预算 top-k 命中率、轮末中位效率、达标所需轮数 |
| Q5 | 模型依赖的关键特征是否有真实生物学效应？ | 特征扰动 + 配对湿实验 | 配对效应方向、跨位点一致性 |
| Q6 | 统一多数据集是否比单来源训练更稳健？ | DeepPrime + PRIDICT2 扩展路线 | 跨来源性能、失败模式 |

### 边界与表述纪律

- 只主张“**在统一协议与防泄漏切分下，TFM 评分器在跨细胞少样本排序、以及多轮 context 滚动 + BO 选点任务中的优势**”；
- 不主张任意新位点/新物种/新编辑系统的泛化，除非有对应实验；
- 官方模型权重与自训基线分开报告；不把作者模型预测分数当特征；
- DLD1 在路线冻结前保持密封，最终只评估一次；
- 湿实验结论只表述为“筛选能力/特征相关性的实验证据”，不越界为分子机制证明。

---

## 7. 与已有工作的差异化定位

| 维度 | PRIDICT/PRIDICT2 | DeepPrime | PrimeNet | 本项目 |
| --- | --- | --- | --- | --- |
| 输入 | 序列/手工特征 | 序列 + 24 维特征 | 8 通道 pseudo-image | 统一 F1 表格特征（73 序列 + 9 上下文） |
| 模型 | RNN 集成 | CNN 集成 | MixConv + Attention | TFM（TabICL/TabPFN）+ 重训基线 |
| 数据 | 自建文库为主 | 四细胞 PE2max | PRIDICT 数据 + ENCODE | DeepPrime + PRIDICT2 合同化统一 |
| 跨细胞 | 分 MMR+/MMR− 模型 | 7 细胞系 | 两细胞系混合训练 | 训练/HeLa/DLD1 严格隔离 + K-shot |
| 防泄漏 | 按位点分组 | 按靶点分组 | 8:1:1 随机/混合 | target_locus_id GroupKFold + 密封测试 |
| 可解释/不确定 | 有限 | 有限 | 有限 | 特征扰动 + 配对湿实验，置信度直接进入 BO 采集函数 |
| 实验闭环 | 一次性评分交付 | 一次性评分交付 | 一次性评分交付 | 每轮实验标签即时追加进 context，重排序 + BO 选下一轮 |
| 定位 | 通用预测器 | 领域预测器 | 表观增强预测器 | 轻量候选排序层 + 少样本适配 + 多轮主动学习工具 |

本项目不是要在绝对精度上宣称“全面超越 PRIDICT2”，而是要填补“**多来源统一基准 + 防泄漏跨细胞协议 + TFM 少样本适配 + 多轮 context 滚动/BO + 湿实验解释闭环**”这个更接近真实使用场景的空白。

---

## 8. 风险与应对

1. **PDF 解析数字可能不准确**：本报告仅用于内部研究定位；正式引用前逐条核对原文与补充表。
2. **HeLa/DLD1 与训练集共享大量设计**：跨细胞结论应表述为“相同设计的跨细胞迁移”，未见靶点泛化需要单独说明。
3. **数据许可与再分发**：原始 XLSX、第三方仓库和权重不入 Git，按资产清单 + SHA-256 复现；引用数据遵循原出版方条款。
4. **TFM 上下文预算与负迁移**：采用 TL-ANDI 的锚点选择与残差校准，并用 target-only 基线防止伪提升。
5. **多轮 BO 的过拟合与统计有效性**：每轮都看结果再选点会带来选择偏差；必须先固定采集函数、轮次、预算与评估指标，再用历史数据回放仿真验证，最后才进入真实湿实验。报告时同时给出随机/规则/一次性 K-shot 对照。
6. **湿实验通量有限**：采用一对一配对设计、预注册分析、3 个以上重复，把统计效力集中在预设假设上；多轮实验优先用训练细胞内部 holdout 与 HeLa 历史数据做 in-silico 回放（DLD1 不参与），真实实验只做最有把握的 1–2 轮。
7. **竞赛时间与范围**：优先冻结跨细胞主结果与单轮 K-shot 基线，再推进多轮 BO 仿真和湿实验；大片段编辑、体内递送、单 AAV 等路线作为后续扩展而非当前承诺。

---

## 9. 下一步

- [ ] 将本报告与 `PROJECT_CONTEXT.md` 合并，形成正式项目背景章节；
- [ ] 对报告中拟引用的 15–20 个关键数字逐条回原 PDF/补充表核验；
- [ ] 依据 M1–M7 重新审视项目终点：候选生成 + TFM 评分 + 跨细胞/少样本证据 + 多轮 BO + 配对湿实验；
- [ ] 在统一 v1.1 数据包上跑通与 PRIDICT2/ePRIDICT 规则排序的公平对比；
- [ ] 设计并配置多轮 BO 协议：轮次、每轮 K、总预算、acquisition function、停止规则、结果回流 context 的版本记录；
- [ ] 先用训练细胞内部 holdout 与 HeLa 历史数据做 in-silico 回放，验证 BO 相对一次性 K-shot、随机与规则选点的收益，再决定真实湿实验轮次（DLD1 始终不参与）；
- [ ] 把 sensor/SPE 数据列为可选外部验证，不进入主训练。

---

## 附录：46 篇文献清单（按组）

### A. PE 奠基与工程（10）
1. Liu DR 2019, *Nature* — Search-and-replace genome editing（PE1/PE2/PE3 发明）
2. Liu DR 2020, *Nat Biotechnol* — 四类 CRISPR 编辑工具比较
3. Liu DR 2023, *Nat Rev Genet* — PE 权威综述
4. Adamson B & Liu DR 2021, *Cell* — PE4/PE5/PEmax 与 MMR 调控
5. Liu DR 2022, *Nat Biotechnol* — epegRNA
6. Liu DR 2022, *Nat Protoc* — 哺乳动物 PE 实验设计协议
7. Adamson B 2024, *Nature* — La 蛋白与 PE7
8. Cheng Z, Bi C, Zhang X 2023, *Nat Commun* — P65 转录因子招募
9. Loizou JI 2022, *Nat Commun* — MMR 机制验证
10. Chauhan VP, Sharp PA, Langer R 2025, *Nature* — vPE 低错误编辑器

### B. 设计工具（8）
11. Bae S 2021, *NAR* — PE-Designer / PE-Analyzer
12. Joung JK & Pinello L 2021, *Nat Commun* — PrimeDesign / PrimeVar
13. Chen S 2021, *Nat Biomed Eng* — pegFinder
14. Corn JE 2021, *BMC Bioinformatics* — PnB Designer
15. Mikkelsen JG & Anderson MV 2021, *NAR* — pegIT
16. Li J & Gao C 2021, *Nat Biotechnol* — 植物 PBS Tm=30°C 与 dual-pegRNA
17. Gao C 2023, *Nat Protoc* — PlantPegDesigner / ePPE 协议
18. Bhalla V 2026, *Genome Biol* — EditABLE

### C. ML 预测与数据（8）
19. Krauthammer M & Schwank G 2023, *Nat Biotechnol* — PRIDICT
20. Mathis N & Schwank G 2026, *Nat Protoc* — PRIDICT2.0 / ePRIDICT 协议
21. Liu Q & Chuai G 2025, *Brief Bioinform* — PrimeNet
22. Schwank G 2025, *Nat Biotechnol* — PRIDICT2.0 / ePRIDICT 原始研究
23. Song JS 2023, *Front Genet* — 染色质与序列特征统计建模
24. Minary P 2025, *bioRxiv* — crispAIPE 不确定性建模
25. Sanchez-Rivera FJ 2025, *Nat Biotechnol* — TP53 sensor 文库
26. Ivakine EA 2022, *Nat Biotechnol* — 饱和 prime editing（SPE）

### D. 新型系统与大片段编辑（10）
27. Choi J & Shendure J 2022, *Nat Biotechnol* — PRIME-Del
28. Liu DR 2022, *Nat Biotechnol* — twinPE
29. Xue W & Sontheimer EJ 2022, *Nat Biotechnol* — split PE / petRNA
30. Gao C 2024, *Nat Biotechnol* — Cas12a circular PE
31. Yi C 2022, *Nat Chem Biol* — HOPE 双 pegRNA
32. Sontheimer EJ & Xue W 2023, *Nat Commun* — TJ-PE 模板跳跃
33. Yin H 2022, *Nat Methods* — GRAND
34. Abudayyeh OO & Gootenberg JS 2023, *Nat Biotechnol* — PASTE
35. Zhao KT & Gao C 2024, *Nat Biotechnol* — PrimeRoot
36. Liu DR 2025, *Nat Biomed Eng* — evoPASSIGE

### E. 应用、递送、综述与 TFM 方法（10）
37. Liu DR 2016, *Nature* — 碱基编辑器 BE1–BE3
38. Liu DR 2023, *Cell* — PE6a–g 紧凑编辑器
39. Liu DR 2024, *Nat Biotechnol* — 双 AAV 体内 PE
40. Li X & Shendure J 2024, *Cell* — 染色质上下文调控
41. Talas A & Welker E 2022, *eLife* — PEAR 报告子
42. Kleinstiver BP 2025, *Nat Biotechnol* — Click editing
43. Kim Y 2025, *Exp Mol Med* — PE 进展综述
44. Mentani A & Shiriaeva A 2025, *Cells* — PE 修复机制综述
45. Li S 2026, *arXiv* — TL-ANDI 表格基础模型迁移
46. Wang W 2024, *arXiv* — MIXTUREPFN / MICP
