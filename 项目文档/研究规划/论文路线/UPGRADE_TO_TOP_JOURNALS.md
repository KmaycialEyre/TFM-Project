# 把论文从 Briefings in Bioinformatics 档提升到 PNAS / Nature Biotechnology 档

> 日期：2026-08-17
> 状态：升级路径评估，不是当前投稿计划
> 结论先行：可以升级，但必须把论文从“**领域内更好的评分器**”改写为“**基础模型驱动的新实验范式 + 可泛化设计规则**”，并补足三样东西：新方法、新数据资产、前瞻性闭环湿实验。

---

## 1. 先校准：PNAS / Nat Biotechnol 要的是哪类论文

用我们自己的文献库做参照系：

| 已发表对标 | 期刊 | 它凭什么进顶刊 |
| --- | --- | --- |
| PRIDICT | Nat Biotechnol | 新建 92,423 条 pegRNA 自靶向文库 + 新注意力模型 + 跨细胞/体内验证 |
| PRIDICT2.0/ePRIDICT | Nat Biotechnol | 新建 Library-Diverse + TRIP 染色质报告体系，>40 万条训练规模 |
| TP53 sensor 文库 | Nat Biotechnol | 新 pegRNA-sensor 配对测量范式，解决筛选噪声并发现生物学反转 |
| PASTE | Nat Biotechnol | 新编辑系统 + 10,580 条 atgRNA 筛选 + 36 kb 整合 |
| Li & Shendure 2024 | Cell | 新定位报告子测出 4,273 个染色质位置效应并建立因果调控 |
| PE4/PE5 | Cell | 全基因组筛选发现 MMR 机制 + 患者细胞/原代细胞闭环 |
| PrimeNet | Brief Bioinform | 在既有数据上加表观通道和架构改进——没有新数据、没有前瞻湿实验 |

**结论**：Nature Biotechnology 层级的 pegRNA/ML 论文，几乎每一篇都自带一个“**此前不存在的数据资产或测量范式**”，而不是只把现有模型换个架构。PNAS 则更看重“**跨领域的广泛意义**”：通常是发现一个可泛化的生物/计算原则，而不是纯 benchmark 或 tool。

---

## 2. 当前论文的档位诊断

| 维度 | 当前状态 | Brief Bioinform 是否够 | Nat Biotechnol 是否够 | PNAS 是否够 |
| --- | --- | --- | --- | --- |
| 模型 | TabPFN3 + PolicyContext（冻结权重） | 够 | 不够：是现有方法的应用 | 不够 |
| 数据 | 统一已有 DeepPrime + PRIDICT2 | 够 | 不够：无新数据资产 | 不够 |
| 基准 | 8 细胞、64-shot、严格 clean 审计 | 够 | 可作支撑，但不是主卖点 | 不够 |
| 可解释性 | 特征扰动 + OptiPrime 对应 | 够 | 不够：只到相关性 | 不够 |
| 湿实验 | 尚未完成 | 完成配对验证即够 | 需要前瞻性闭环 + 规模 | 需要因果机制 + 广泛意义 |
| 工具 | 生成器已有，评分器未公开部署 | 可选 | 必须 | 非核心 |
| 创新叙事 | “TFM 能做 pegRNA 排序” | 成立 | 太弱 | 太弱 |

---

## 3. 三条升级路线

### Route A：方法论升级——把 BO/context 做成新方法（最推荐，通往 Nat Biotechnol）

把论文重心从“评分器”变成：

> **“Contextual Bayesian optimization with frozen tabular foundation models for molecular design”**，pegRNA 是第一个真实湿实验验证场景。

必须补的证据：

1. 提出可命名的算法：例如 `CtxBO-PE` / `PegBO`：
   - 冻结 TFM 作为 surrogate；
   - 每轮构造 task-specific context（源域 + 已测标签 + 未测候选）；
   - acquisition = 预测效率 + epistemic uncertainty + 候选多样性；
   - 后验残差校准，防止源-目标负迁移（TL-ANDI 的失败就是 motivation）。
2. 给理论或消融保证：预算误差分解、负迁移边界、校准曲线；至少 2 个非 PE 的 tabular 基准证明通用性。
3. 前瞻性湿实验闭环：至少 3 轮，每轮 32–96 个候选，跨 3–5 个位点、2 个细胞系；预注册终点；比较 BO vs 随机 vs 规则 vs 一次性 K-shot。
4. 主指标用“**固定预算下的 top-k 命中率 / 达到高效候选所需实验数**”，而不是 Spearman。

这一路线对 Nat Biotechnol 最现实，因为它创造了一个“新实验范式”：**让基础模型在没有梯度更新的情况下完成 DBTL（Design-Build-Test-Learn）循环**。

### Route B：数据与规模升级——做一个自己的高通量资产（通往 Nat Biotechnol）

对标 PRIDICT 92k 文库 / Sensor 28k 文库 / TRIP 1,182 位点，做一个新测量资源：

可选方案：
- **多轮 BO 真实数据集**：在 HEK293T/A549/HeLa + 2 个编辑系统上，按预注册协议逐轮合成并测量 1,000–3,000 条 pegRNA，公开每轮 context、acquisition 和结果；
- **跨细胞配对设计集**：同一批 300–500 个设计在 4 个细胞系中同批测量，专门回答“cross-cell transfer”；
- **不确定性校准集**：对 200 条候选做 3 个生物学重复，给出真实 noise model。

搭配：公开原始测序、逐轮 log、source data、预注册协议。数据资产本身就能支撑顶刊的“资源型”叙事。

### Route C：机制/生物学升级——从“模型敏感”到“实验证明的设计规则”（通往 PNAS / Cell 系）

把可解释性线索推进成因果发现：

1. 从 Fig.4 中选 1–2 个最强信号（当前候选：edit geometry、spacer/local sequence、PBS thermal stability）；
2. 做**同一位点内的一对一真实序列配对**（已有 02/03 号实验计划），控制其余特征；
3. 用时间序列测量中间产物（pegRNA 丰度、逆转录产物、终末编辑）区分结合/合成/修复阶段；
4. 正交扰动：MMR 状态（MLH1dn）、La/epegRNA、染色质（CRISPRa/off）来验证通路；
5. 若能发现一条可推广的新设计规则（例如“RTT 结构轴决定逆转录产物利用，而非仅 PBS Tm”），故事就从工具升级为机制。

PNAS 的写法：**“A foundation model distills a generalizable design principle of prime editing, validated by paired causal experiments”**。这比 benchmark 更有广泛意义，但风险最高：需要机制真正成立。

---

## 4. 如果目标是 Nat Biotechnol，主图应该变成什么

| 图 | 当前版本 | 升级版本 |
| --- | --- | --- |
| Fig.1 | 数据/方法总览 | DBTL 闭环总览：TFM 评分 → acquisition → 湿实验 → context 回流 |
| Fig.2 | 8 细胞 benchmark | 方法学主体：CtxBO 算法、理论分解、负迁移控制、合成基准 |
| Fig.3 | 官方权重/外部审计 | 大型前瞻性验证：多轮 BO 的真实实验与固定预算对比 |
| Fig.4 | 特征扰动 + OptiPrime | 模型提取的设计规则 + 配对因果湿实验 + 中间产物时间序列 |
| Fig.5 | 配对湿实验 | 跨细胞/跨编辑器泛化矩阵 + 疾病相关位点 |
| Fig.6 | 多轮 BO | 新数据资产规模 + 工具/资源可用性 |

Supplementary：完整 split 审计、shot 梯度、unseen-locus、负结果、理论证明、全部候选序列与原始测序信息。

---

## 5. 如果目标是 PNAS，应该怎么写

PNAS 不是“大一点的 Briefings”。它要求 broad significance，且正文很短。建议只走 Route C：

- **核心 claim**：不是“我们模型准”，而是“基础模型从异质实验中蒸馏出一条此前未识别的 pegRNA 设计规则，并被配对实验证明”；
- **Figures 压缩到 4–5 张**：
  1) 问题与发现总览；
  2) 模型蒸馏出的规则与跨数据一致性；
  3) 一对一配对湿实验的因果验证；
  4) 机制中间体/时间序列；
  5) 跨细胞、跨编辑系统的可推广性；
- 工具、benchmark、审计全部移入 SI；
- 若机制只到相关性，不建议投 PNAS，编辑会 desk reject。

---

## 6. 现实建议：分两步走

### 第一步：先保住一个高质量方法学期刊，再冲顶刊

1. 完成 Fig.5 的配对湿实验，投 **Briefings in Bioinformatics** 或 **NAR**（可先占位，作为领域证据）。
2. 同时启动 Route A 的多轮 BO 计算协议，在历史数据上做 in-silico 回放。
3. 若 BO 仿真在等预算下显著超过随机/规则/一次性 K-shot，再设计真实 2–3 轮小规模实验。
4. 用真实闭环结果写第二篇：**“Frozen foundation models enable closed-loop design of genome editing reagents”**，投 Nat Biotechnol / Nat Commun。

### 第二步：触发升级条件

只有满足以下至少 3 条，才真正够 Nat Biotechnol：
- [ ] 有一个可命名的新方法/新测量范式；
- [ ] 有 1,000+ 条候选的前瞻性实验，且预算固定、预注册；
- [ ] 多轮 BO 比最强基线节省 ≥30–50% 实验量或命中率显著更高；
- [ ] 有跨细胞/跨编辑器/跨物种中的至少两类泛化证据；
- [ ] 有一个被正交实验支持的机制/设计规则；
- [ ] 工具、数据、source data 全部公开。

只有满足以下条件，才考虑 PNAS：
- [ ] 找到一条真正可推广的生物学设计原则，且能被配对因果实验证明；
- [ ] 该原则对 PE 以外的编辑系统或更广领域有意义；
- [ ] 故事能压缩成 5 图以内且非同行也能理解其意义。

---

## 7. 一句话总结

> 顶刊不买“更好的 benchmark”，只买“新的实验范式、新的数据资产、或新的因果机制”。把当前 TabPFN-Policy 评分器升级为**冻结基础模型驱动的闭环 BO 方法**，并用大规模前瞻性湿实验和一条被证明的设计规则支撑它，是从 Briefings in Bioinformatics 升到 Nature Biotechnology 的最现实路径；若只做强机制发现和广泛生物学意义，才是 PNAS 路径。
