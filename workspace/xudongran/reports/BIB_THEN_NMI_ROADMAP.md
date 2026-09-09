# BIB 先行，再冲 NMI 的路线图

> 日期：2026-08-17
> 核心结论：先认真做一篇 BIB 是当前最优解；NMI 不能靠同一篇论文“升级”上去，而应该作为第二篇**方法学论文**来规划。

---

## 1. 为什么 BIB 先行是最优解

1. **风险隔离**：BIB 保住领域内方法与前瞻湿实验证据；NMI 即使失败，BIB 不损失。
2. **证据复用**：BIB 的 8 细胞 benchmark、严格 clean 审计、特征扰动、配对湿实验，都会成为 NMI 方法论文的 real-world case。
3. **叙事升级**：BIB 回答“这个方法在 prime editing 里有没有用”；NMI 回答“这个算法本身是不是一个通用机器学习贡献”。两者不是同一篇文章的放大版。
4. **10 万预算合适**：BIB 只需要小而统计强的湿实验；NMI 对湿实验规模要求反而更低，它更看重算法、理论、跨域 benchmark 与可复现性。

---

## 2. NMI 到底要什么

Nature Machine Intelligence 不是“高影响因子的生物信息学期刊”，而是 AI 方法学主刊。它接受生物学应用，但前提是**应用反过来推动了 ML 方法**。

NMI 常见卖点：
- 新算法 / 新学习范式；
- 理论分析或清晰的失败模式刻画；
- 跨域 benchmark，而不是单一领域；
- 对负迁移、校准、预算、主动学习等核心 ML 问题的实质贡献；
- 可复现代码与 source data。

当前“TabPFN3 + PolicyContext 做 pegRNA 排序”对 NMI 而言：
- 算法新颖性：不足；
- 理论：无；
- 跨域证据：无；
- 结论：“一个已有模型在生物数据上好用”，这是 application paper，会被 desk reject。

---

## 3. 从当前工作到 NMI 的方法学升级

把 BIB 里的“经验做法”提炼成一个可命名方法。候选方向：

### 方向 A：`Contextual Bayesian Optimization with Frozen Foundation Models`（推荐）

形式化：
- 冻结 TFM 作为 surrogate；
- 每轮构造 task-specific context：源域锚点 + 目标域已测标签 + 查询；
- acquisition 同时使用预测均值、不确定性和候选多样性；
- 后验残差校准，防止源域负迁移；
- 提供 regret/budget 的分解或经验上界。

需要的组件：
1. 负迁移检测与校准模块；
2. 标签感知检索（把 y 的信息安全地用于选 context）；
3. 每轮 context 增长、旧观察不回忘的增量协议；
4. 与 random、one-shot K-shot、Gaussian process BO、TabPFN-kNN、TL-ANDI 的系统对比。

### 方向 B：`Budgeted in-context distillation for cross-domain experimental design`

把“如何从异构源域蒸馏一个固定预算 context”作为核心问题：
- 目标域只有 16–64 个标签；
- 源域大规模但分布偏移；
- 模型参数冻结；
- 输出：排序 + 下一轮实验选择。

### 方向 C：`Uncertainty-aware acquisition with pre-registered real-world validation`

如果湿实验做出漂亮的闭环，可主打：
- 第一次在真实基因编辑实验中验证 foundation-model BO 的预算节省；
- 但 NMI 仍会要求方法有通用性，不能只靠一个领域。

---

## 4. NMI 论文应有的图表体系

| 图 | 内容 | 证据职能 |
| --- | --- | --- |
| Fig.1 | 方法框架：frozen TFM + context distillation + calibrated acquisition | 方法总览 |
| Fig.2 | 合成数据/受控分布偏移实验：预算-性能曲线、负迁移处理 | 理论/机制 |
| Fig.3 | 多域 tabular benchmark：TABZILLA/OpenML 等，与 GP-BO、TabPFN-kNN、TL-ANDI 对比 | 通用性 |
| Fig.4 | Prime editing 应用：8 细胞 cross-cell benchmark + strict-clean audit | real-world case |
| Fig.5 | 真实前瞻性闭环：预注册 BO 轮次、等预算累积命中率 | 实验验证 |
| Fig.6 | 消融：acquisition 成分、校准、context 预算、敏感性与局限 | 稳健性 |

Supplementary：完整理论、伪代码、超参数、全部运行表、负结果。

---

## 5. BIB 与 NMI 两篇论文的分工

| | BIB 论文 | NMI 论文 |
| --- | --- | --- |
| 标题风格 | “TFM-based cross-cell pegRNA efficiency scorer with prospective paired validation” | “Contextual Bayesian optimization with frozen tabular foundation models for small-budget experimental design” |
| 核心问题 | pegRNA 排序与跨细胞迁移 | 冻结基础模型下的预算受限主动实验设计 |
| 方法贡献 | 统一数据契约 + PolicyContext 应用 + 审计 | 可命名算法 + 校准 + acquisition + 理论/消融 |
| 实验 | 8 细胞 benchmark + 3 位点配对湿实验 | 合成 + 多域 tabular benchmark + PE 闭环作为 case |
| 证据复用 | 全部 prime editing 证据 | 引用 BIB，不重复全部领域分析 |
| 目标期刊 | BIB | NMI / 退而求其次 TMLR、ICML 类会议 |

---

## 6. 执行顺序

1. **现在–第 1 篇 BIB**
   - 冻结计算 benchmark、审计、特征机制；
   - 用 10 万做 3 位点 × 8 候选 × 3 重复的前瞻配对湿实验；
   - 同时跑历史数据 in-silico BO 回放，作为 BIB 的 Fig.6；
   - 公开 CLI/Docker + source data + 预注册协议；
   - 投稿 BIB。

2. **投稿等待期–第 2 篇 NMI 方法开发**
   - 把 BIB 的 context 构造 + BO 回放形式化为可命名算法；
   - 实现负迁移检测与残差校准；
   - 在合成数据 + TABZILLA/OpenML 多域基准上做系统消融；
   - 用 prime editing 作为 real-world validation；
   - 若湿实验预算允许，补一轮真实 16–32 条闭环，作为 NMI 的前瞻证据。

3. **决策点**
   - 如果跨域 benchmark 显著优于 GP-BO / TabPFN-kNN / TL-ANDI，且消融清晰：投 NMI；
   - 如果只在 prime editing 上更好：NMI 不合适，改为 Nature Communications / Genome Biology 或 NeurIPS/ICML workshop；
   - 如果算法创新不足：不要硬投 NMI，避免浪费 1 年审稿周期。

---

## 7. 现实概率评估

- BIB：**高概率**。证据、预算和期刊定位匹配。
- NMI：**条件概率**。前提是第 2 篇真的有算法贡献，而不仅是换了一个应用域。
- 对 10 万预算：NMI 论文本身几乎不需要额外湿实验预算；它主要消耗计算时间和方法学工作。真正稀缺的不是钱，而是“一个清晰的算法贡献 + 一套跨域 benchmark + 一个干净的理论或消融故事”。

---

## 8. 一句话

> BIB 是“把领域证据做扎实”；NMI 是“把经验做法提炼成通用算法”。先发 BIB，再利用 BIB 的 real-world 证据和失败模式反推 NMI 的方法学问题，才是成本最低、概率最高的路径。
