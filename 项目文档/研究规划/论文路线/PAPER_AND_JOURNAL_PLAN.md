# 湿实验成功后的论文故事、图表体系与目标期刊规划

> 日期：2026-08-17
> 状态：规划稿
> 依据：现有全部实验结果、46 篇文献横评、三份叙事结构分析报告（ML 论文 / 工具论文 / 机制湿实验论文）与期刊调研。

## 0. 一句话论文定位

在严格防泄漏的统一 pegRNA 数据上，**一个不更新参数、按每条查询动态构造 1,000 行上下文的 TabPFN3-Policy 评分器**，在八个未见细胞上超过全部预训练+64-shot 微调基线、官方权重与外部 OptiPrime；其排序敏感性与 OptiPrime 动力学伪速率对应；随后用**前瞻性配对湿实验**证明它筛出的候选确实更高效，并进一步用**多轮 context 回流 + BO**把静态评分升级为迭代实验设计。

---

## 1. 湿实验“还不错”之后，完整故事需要哪些图

按审稿逻辑，建议 6 张主图 + 6 组补充材料。主图不追求面板多，而要求每张图有唯一证据职能。

### Fig.1 数据-方法总览（schematic-led composite，hero 图）
- a：pegRNA 候选爆炸问题：同一编辑可枚举大量合法候选，规则工具只能粗筛；
- b：统一数据与严格切分：HEK293T 源域、64-shot 目标细胞、`target_locus_id` 分组防泄漏、DLD1 密封；
- c：数据质量：重复测量相关、标签分布、细胞/编辑器/assay 覆盖；
- d：方法工作流：候选生成 → F1 特征 → 逐 query PolicyContext(1,000 行) → TabPFN3 排序 → 可选多轮 context 回流/BO。

职能：让读者先信数据、再信协议、最后理解模型。

### Fig.2 主基准：跨细胞排序（quantitative grid，hero evidence）
- a：八细胞宏平均 Spearman 排序（点+区间，TabPFN3-Policy 突出）；
- b：模型 × 细胞 Spearman 矩阵，标注 Policy 是否在每细胞第一；
- c：预算对比：Policy 1,000 行 vs random 8,023 行，并排展示传统基线；
- d：seen/unseen in HEK293T 子集分析：相同设计跨细胞 vs 全新位点的边界；
- e：shot 梯度（4/8/16/32/64-shot，完成后必放）：回答“多少标注才够”；
- f：HepG2 12-shot 小面板或 Extended Data。

职能：主 claim 的全部证据与边界。

### Fig.3 泄漏审计与外部验证（controls/robustness）
- a：严格 clean 行上的官方权重 vs TabPFN3-Policy dumbbell；
- b：逐权重分布，展示 DeepPrime matched/PRIDICT2 不同输出头的重叠风险；
- c：OptiPrime strict held-out 五细胞对比；
- d：context 构造实验：统一池基线 vs PolicyContext vs TL-ANDI vs HeLa-only；如实报告 TL-ANDI 负结果。

职能：回答“优势是否来自泄漏、是否只因官方模型没调好、context 是否可随便构造”。

### Fig.4 机制/可解释性（asymmetric mixed-modality）
- a：特征组扰动效应（mean Δprediction × Spearman drop）；
- b：逐细胞特征组敏感性热图，证明跨细胞稳定；
- c：TFM 扰动 ↔ OptiPrime 9 个伪速率相关热图（pe_on/rep_e/mmr 等）；
- d：连续单特征剂量响应；
- e：真实序列替换链的 forest plot（raw vs adjusted），明确哪些环节闭合、哪些未闭合。

职能：把“模型排序好”推进到“模型依赖的变量具有生物学对应”，但明确只主张相关性。

### Fig.5 前瞻性湿实验验证（新 hero 图，成功后的核心）
- a：预注册设计示意：位点选择、高分组 vs 特征匹配对照 vs 常规设计、盲法编号、重复数；
- b：预测分数 vs 实测编辑效率散点（Spearman/Pearson/MAE）；
- c：配对高分组-对照组差异（paired dot + 汇总效应量 + 95% CI + Wilcoxon/Permutation）；
- d：top-k 富集与“命中率”：达到预设效率阈值的比例、需要测试多少条才出一个高效候选；
- e：纯度与安全性：edit:indel、bystander、脱靶位点，证明提升不是以副产物为代价；
- f：跨位点一致性与第二细胞/第二批次稳健性。

职能：把计算优势翻译为实验可操作性。

### Fig.6 多轮主动学习/BO（optional 或 Extended Data）
- a：多轮协议：预测 → 选批 → 湿实验 → context 追加 → BO acquisition → 下一轮；
- b：等预算累积收益：BO vs 随机 vs 规则 vs 一次性 K-shot；
- c：每轮 context 组成与排序变化轨迹；
- d：uncertainty/多样性对 acquisition 的贡献分解。

职能：支撑“不只是一个评分器，而是可滚动的实验设计工具”这一更高定位。

### Supplementary / Extended Data
1. 统一数据包审计、特征注册表与版本；
2. 基线超参、预训练曲线、每折指标；
3. 官方权重污染审计的完整逐权重表；
4. shot 梯度、unseen-locus、TL-ANDI 负结果、失败模式；
5. 特征扰动逐细胞/编辑类型、pair interactions；
6. 湿实验协议、候选序列表、引物、统计方法、source data。

---

## 2. 我们调研的文献是如何讲故事的

### 2.1 ML/数据论文的模板（PRIDICT、PRIDICT2、PrimeNet、crispAIPE 等）
1. 数据资产先行：先展示“为训练而设计的筛选系统 + 数据质量”，再谈模型；
2. 基准—机制—验证三段式：交叉验证/多模型对比 → SHAP/attention/系数 → 独立数据或前瞻实验；
3. 独立验证分层：内源位点 → 第二细胞系 → 外部实验室数据 → 体内；
4. 连续相关不好看时转用“高分 vs 低分箱线图 + 倍数提升 + P 值”；
5. 负结果放进 Supplementary 并转化为适用范围或下一版动机。

### 2.2 工具论文的模板（PrimeDesign、PnB、EditABLE、PlantPegDesigner）
1. Fig.1 几乎固定为“机制示意图 + UI/流程图”；
2. 中段用 ClinVar 级批量覆盖率把工具升格为群体规模价值；
3. 最有说服力的是“新湿实验”或“文献回溯”，纯 UI/算法描述最弱；
4. 用功能对比表、手工 vs 自动设计、PAM 破坏等低成本对比补可信度；
5. 多数工具缺前瞻盲测、跨细胞验证和主动学习闭环——这正是我们的差异化。

### 2.3 机制/湿实验论文的模板（PE1–PE3、PE4/PE5、epegRNA、vPE、PASTE、Sensor）
1. 先量化问题大小（ClinVar 变异谱、位置效应、DSB 毒性）；
2. 用一张分子机制卡通图定义中间体与失败分支；
3. 在 1 个锚定位点做剂量/长度/时间梯度，mean±sd、n=3；
4. 再横铺多位点/多细胞/多编辑类型，给出分布和全局汇总图；
5. 至少 2 条正交证据排除竞争假说；
6. 最后落到疾病位点/患者细胞/动物表型，形成“技术 → 功能”闭环；
7. 效率必须同时配 indel/脱靶/纯度，否则会被审稿人质疑。

### 2.4 对我们的直接启示
- 我们已经有 Fig.1/2/4 的雏形（benchmark + mechanism）；
- 湿实验成功后，最该补的不是更多基准面板，而是 **Fig.5 的前瞻性配对验证**；
- 要把“随机 context vs Policy context”写成预算分层，而不是笼统说方法更好；
- 要把 TL-ANDI 负结果写成“context 需要正确构造”的证据；
- 要保留 seen/unseen、HepG2、官方权重重叠风险作为边界。

---

## 3. 目标期刊选择

IF 为近期公开信息整理，投稿前请以期刊官网/JCR 最新值为准。

### 第一梯队：冲高（需要湿实验 + 工具 + 完整闭环才成立）

| 期刊 | 大致 IF | 适配点 | 主要门槛 |
| --- | ---: | --- | --- |
| **Nature Communications** | ~14.7 | 跨学科、接受计算方法+前瞻湿验证；故事通用性强 | 要求 novelty 足够；审稿慢、竞争大；需 4–6 张主图讲清楚 |
| **Genome Biology** | ~10.1 | 基因组方法+benchmark+开放数据；EditABLE 即发表于此 | 方法学原创性要求高；需 source data/code 完整 |
| **Nature Biomedical Engineering** | ~26.6 | 若湿实验/主动学习展示临床候选设计的实用价值 | 对转化和工程完整性要求极高，当前阶段偏早 |

### 第二梯队：主力（最匹配当前证据量级）

| 期刊 | 大致 IF | 适配点 | 说明 |
| --- | ---: | --- | --- |
| **Briefings in Bioinformatics** | ~6.8–7.3 | 最适合“领域 benchmark + ML 方法 + 可解释性 + 湿实验”组合；对纯算法创新要求低 | 首选主力；可以承载 6 张主图和较大 supplementary |
| **Nucleic Acids Research** | ~14.9–15.0 | 如果同时交付公开 web/CLI 评分工具，可投 Web Server/Methods；pegRNA 工具传统主场 | 需完成工具部署、文档和可访问性；若只投 benchmark 竞争较大 |
| **Cell Systems** | ~7.5 | 故事强调“模型-机制-验证”闭环时非常合适 | 篇幅/风格要求高，图需要更精炼 |

### 第三梯队：保底/方法学出口

| 期刊 | 大致 IF | 适配点 |
| --- | ---: | --- |
| **Bioinformatics (Oxford)** | ~5.8 | 工具/benchmark 标准出口，接受负结果和详细基准 |
| **BMC Bioinformatics** | ~3.0 | 方法+web tool 稳妥保底 |
| **Frontiers in Genetics** | ~3.5 | 与文献中 Song 2023 同生态，接受染色质/特征分析型工作 |
| **CRISPR Journal / Molecular Therapy-Nucleic Acids** | 视最新 JCR | 基因编辑工具/治疗方向，如果故事偏向候选设计与实验验证 |

### 建议策略

1. **主力投 Briefings in Bioinformatics**：证据形态（8 细胞 benchmark + 64-shot + 官方权重审计 + OptiPrime 外部验证 + 特征机制 + 前瞻湿实验）与它最匹配，且不需要一个全新的深度学习算法。
2. **若湿实验和 BO 闭环非常漂亮**：升级投 **Genome Biology** 或 **Nature Communications**；卖点应写成“first leakage-audited, cross-cell TFM scorer with prospective paired wet validation and iterative BO”。
3. **若决定以工具为主**：把 scorer 打包成公开 web/CLI 后投 **Nucleic Acids Research** 的 Web Server 或 Methods 通道。
4. **投稿前必须补齐**：
   - 公共 web/CLI 或至少 Docker/conda 可复现；
   - source data + 逐 panel CSV；
   - 预注册湿实验方案与统计计划；
   - DLD1 密封解封流程与最终测试；
   - 与 PRIDICT2/DeepPrime/PrimeNet 的公平协议表述。

### 期刊信息来源（示例）
- Briefings in Bioinformatics 作者指南：<https://academic.oup.com/bib/pages/msprep_submission>
- Genome Biology 投稿指南：<https://link.springer.com/journal/13059/submission-guidelines>
- NAR Web Server 提交说明：<https://academic.oup.com/nar/pages/submission_webserver>
- Nature Communications 期刊页：<https://www.nature.com/ncomms/>
- Nature Biomedical Engineering metrics：<https://www.nature.com/natbiomedeng/journal-impact>
