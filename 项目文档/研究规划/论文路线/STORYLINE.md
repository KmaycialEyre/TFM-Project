# 当前部分的故事线（Storyline）

> 版本：构思稿
> 日期：2026-08-17
> 依据：`hek293t_cross_cell_adaptation/reports/formal_v1/`、`cross_cell_context`、
> `tabpfn_feature_mechanism`、`tfm_optiprime_pseudorate_alignment`、`tfm_intervention_experiment`
> 以及新生成的 Fig.1 / Fig.2 / Fig.S1。

## 一句话故事

**一个不训练目标细胞参数的表格基础模型，只要为每条候选 pegRNA 动态构造一个
1,000 行的上下文，就能在八个未见细胞上比所有预训练后微调的领域模型和官方权重
更准确地排序编辑效率；它的排序优势不是泄漏伪影，而主要来自对设计几何、
spacer/局部序列的敏感，并且这些敏感方向与 OptiPrime 的动力学过程相互对应。**

---

## 1. 开头：问题不是“能不能编辑”，而是“该选哪条 pegRNA”

Prime Editing 已经成熟，候选生成不是瓶颈。对一个目标编辑，PRIDICT2 兼容生成器
可以枚举几十到几百条合法候选；但实验者不可能全部合成。现有设计工具给出的是
启发式排序，PnB 的惩罚分与效率仅弱相关；领域模型在自己的数据上表现好，跨实验
体系后明显下降。

因此，本部分的科学问题是：

> 给定一个新细胞、只允许用 64 个有标签靶点做适配，能否让一个轻量模型从
> 统一数据中自动构造上下文，并可靠排序该细胞的 pegRNA 候选？

---

## 2. 实验设计：公平、可审计、防泄漏的“跨细胞 64-shot”协议

- 所有模型共享同一个 360,809 行 HEK293T 源池；
- 每个目标细胞固定 64-shot 有标签适配（HepG2 为 12-shot），按 `target_locus_id`
  与测试集严格互斥；
- 5 个随机种子 × 8 个主榜细胞，315 个主实验任务全部完成；
- TabPFN3-Policy 是逐 query 检索：64 个目标细胞 shot + 936 个源域样本，总上下文
  只有 **1,000 行**；随机 TabPFN3 上下文使用 8,023 行；
- 传统模型（XGBoost/MLP/DeepPrime-F1/PRIDICT2-74bp/OPED）统一预训练后，用相同的
  64-shot 微调；
- DLD1 始终密封，不进入任何训练、context 或指标计算。

这一步给故事提供了可信度的底座：**不是随手跑一个排行榜，而是每个数字都可以
追溯到固定的 split、seed、context 和代码提交。**

---

## 3. 第一幕：主结果——低上下文 TFM 排序最强

**证据：Fig.1a/b**

- 八细胞宏平均 Spearman：TabPFN3-Policy **0.7565**，XGBoost 0.6983，
  DeepPrime-F1 0.6904，PRIDICT2-74bp 0.6812，MLP 0.6642，TabPFN3-random 0.6481，
  OPED 0.6209。
- TabPFN3-Policy 在 **8/8 个细胞**上都是最高。
- 更关键的是预算对比：Policy 用 1,000 行上下文，随机上下文用 8,023 行。
  因此结论不能只说“TFM 更好”，而要说：

> “不是更大的上下文，而是更会选上下文。逐 query 的 PolicyContext 用 1/8 的预算
> 超过了 8 倍预算的随机上下文，也超过了需要预训练 + 微调的传统领域模型。”

补充证据：早期 5 折 GroupKFold 里 TabICL 已经超过四个重训基线（Fig.S1），说明
这个优势不是只在跨细胞设定中偶然出现。

---

## 4. 第二幕：排除怀疑——不是泄漏，也不是官方模型没调好

**证据：Fig.1c/d**

审稿人会问：官方权重是否被不公平比较？我们的答案分两层。

1. **严格 clean 审计**：只保留作者折号能够证明为 held-out/external 且与公开训练
   语料无精确输入重合的测试行。在这些行上，TabPFN3-Policy 仍然系统高于
   DeepPrime base/matched 与 OPED official；PRIDICT2 的 K562 输出头在共同细胞上
   接近，但仍不占优。
2. **外部模型交叉验证**：用 OptiPrime 的发布权重在 DeepPrime 作者测试行上做
   strict held-out 比较，Policy 在 5 个细胞上全部更高（0.67–0.85 vs 0.56–0.70）。

结论：**主榜优势在更严格的、可能重叠更少的行集合上依然成立。**

---

## 5. 第三幕：为什么有效？——context 不是随便给的

**证据：Fig.2a**

在分组 HeLa 留出 query 上，统一候选池的 TabPFN3 基线为 0.711；PolicyContext 回归
适配版提升到 0.726；完整 TL-ANDI 只有 0.485，HeLa-only 只有 0.521。历史原版
8,023 行上下文为 0.734，但它是历史复现参考，不进入统一池公平排序。

这一段的故事张力在于：

> 检索式迁移不是“加更多源域数据就更好”。TL-ANDI 的失败和 PolicyContext 的
> 小幅增益说明，必须同时处理查询覆盖与标签后验；否则多源数据反而负迁移。

这也为后续多轮 BO 埋下伏笔：**每一轮新实验结果都可以作为“带标签的锚点”追加进
context，这正是 PolicyContext 的原生能力。**

---

## 6. 第四幕：模型不是黑箱——它最在意设计几何与 spacer

**证据：Fig.2b/c/d**

特征组扰动显示，模型对三个组最敏感：

- **design geometry**：平均预测位移 10.1 个百分点，Spearman drop 0.189；
- **spacer & local sequence**：平均位移 5.2 个百分点，drop 0.160；
- **extension composition**：平均位移 5.1 个百分点，drop 0.073。

跨四个细胞排名稳定，说明不是单个细胞偶然。进一步把扰动信号与 OptiPrime 的
9 个伪速率对齐：

- spacer/local sequence ↔ **pe_on**（结合过程）Spearman 0.436；
- extension composition ↔ **pe_on** 0.239；
- design geometry ↔ **rep_e** 0.235、**muts_off** −0.231、**mmr** −0.191。

连续干预给出方向：edit geometry 的正向扰动稳定压低预测；PBS 热稳定性的斜率
为正；RTT 结构链在真实序列替换下为正，但受控校正后仍未闭合。

这一部分的措辞要克制：

> 这些是“模型敏感性 + 跨模型对应”，不是因果证明。它们的作用是提出可检验的
> 湿实验假设，而不是宣布机制。

---

## 7. 第五幕：故事如何收口

当前部分最自然的收口不是“我们又赢了几个点”，而是：

1. **冻结主榜**：在固定 split、seed、context 协议下，TFM-Policy 的跨细胞排序优势
   已经可复现；
2. **补上 shot 梯度与未见位点边界**：目前优势主要支持“相同设计换细胞后的迁移”；
   对训练源中完全未见的位点仍要单独声明局限；
3. **把解释变成实验**：用高分组 vs 特征匹配对照的配对湿实验验证“模型筛出的
   候选是否真的更高效”；
4. **升级为多轮 BO**：第一轮实验结果回流 context → 重新排序剩余候选 → 用
   uncertainty + diversity 选下一轮。这会把“静态评分器”的故事变成
   “少样本 + 迭代实验设计”的故事。

最终一句话可以写成：

> 我们不需要为每个新细胞重新训练一个模型；我们只需要一个懂得如何为每条查询
> 挑选上下文的 TFM，以及一个允许每轮实验结果即时回流的 context 协议。

---

## 8. 边界与审稿风险（必须在正文中写清）

- 八细胞主实验是 **64-shot 跨细胞迁移**，不等价于零样本，也不等价于全新位点泛化；
- TabPFN3-Policy 与 random 的上下文预算不同（1,000 vs 8,023），应表述为
  “低预算检索 vs 高预算随机”，不能宣称纯方法收益；
- 官方权重模型与主榜模型的训练条件不同，官方组独立标记；
- TL-ANDI 在当前实例化中并未超过统一池基线，应如实报告为负结果；
- 特征扰动与 OptiPrime 对应是相关性证据，因果链需要配对湿实验；
- DLD1 仍在密封中，当前故事不包含任何 DLD1 指标。

---

## 9. 建议的段落顺序（写正文时）

1. Abstract / 一句话图注
2. Introduction：候选爆炸 → 跨细胞预测缺口 → TFM in-context 机会
3. Results 1：严格协议与主榜（Fig.1a/b, Fig.S1）
4. Results 2：官方权重与外部 OptiPrime 审计（Fig.1c/d）
5. Results 3：context 构造不是免费的（Fig.2a）
6. Results 4：模型敏感性与 OptiPrime 动力学对应（Fig.2b/c/d）
7. Discussion：从“静态评分器”到“多轮 BO + 湿实验”的下一步
8. Methods：统一数据、split、context 参数、指标和防泄漏检查
