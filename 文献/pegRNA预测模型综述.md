# Prime Editing / pegRNA 预测模型原始文献整理

> 目的：整理 Prime Editing（PE）/ pegRNA 效率预测与打分领域的代表性模型、首次发表年份、原始论文与方法路线，便于后续做 related work、数据集调研和模型对比。

---

## 1. 模型与原始文献总览

| 模型 | 首次发表时间 | 原始论文 | 期刊 | DOI | 核心路线 |
|---|---:|---|---|---|---|
| **DeepPE** | 2020 online / 2021 卷期 | Kim HK, Yu G, Park J, et al. *Predicting the efficiency of prime editing guide RNAs in human cells.* | *Nature Biotechnology* | `10.1038/s41587-020-0677-y` | 早期深度学习；pegRNA 效率预测 |
| **Easy-Prime** | 2021 | Li Y, Chen J, Tsai SQ, Cheng Y. *Easy-Prime: a machine learning–based prime editor design tool.* | *Genome Biology* | `10.1186/s13059-021-02458-0` | 显式表格特征 + XGBoost |
| **PRIDICT** | 2023 | Mathis N, Allam A, Kissling L, et al. *Predicting prime editing efficiency and product purity by deep learning.* | *Nature Biotechnology* | `10.1038/s41587-022-01613-7` | Attention + BiRNN；intended / unintended editing |
| **MinsePIE** | 2023 | Koeppel J, Weller J, Peets EM, et al. *Prediction of prime editing insertion efficiencies using sequence features and DNA repair determinants.* | *Nature Biotechnology* | `10.1038/s41587-023-01678-y` | insertion 专项预测；序列特征 + DNA repair |
| **DeepPrime / DeepPrime-FT / DeepPrime-Off** | 2023 | Yu G, Kim HK, Park J, et al. *Prediction of efficiencies for diverse prime editing systems in multiple cell types.* | *Cell* | `10.1016/j.cell.2023.03.034` | 多细胞、多 PE 系统；transfer learning；off-target |
| **OPED** | 2023 | Liu F, Huang S, Hu J, et al. *Design of prime-editing guide RNAs with deep transfer learning.* | *Nature Machine Intelligence* | `10.1038/s42256-023-00739-w` | Transformer + deep transfer learning |
| **PRIDICT2.0 / ePRIDICT** | 2024 online / 2025 卷期 | Mathis N, Allam A, Tálas A, et al. *Machine learning prediction of prime editing efficiency across diverse chromatin contexts.* | *Nature Biotechnology* | `10.1038/s41587-024-02268-2` | PRIDICT 扩展；多 edit / 多环境；ePRIDICT 加入 chromatin context |
| **DTMP-Prime** | 2024 | Alipanahi R, Safari L, Khanteymoori A. *DTMP-prime: A deep transformer-based model for predicting prime editing efficiency and PegRNA activity.* | *Molecular Therapy – Nucleic Acids* | `10.1016/j.omtn.2024.102370` | DNABERT + Transformer + handcrafted features |
| **OptiPrime** | 2026（预印本） | Hsu A, Chen PJ, Li AH, et al. *Mechanistic machine learning enables interpretable and generalizable prediction of prime editing outcomes.* | *bioRxiv* | `10.64898/2026.02.20.706353` | mechanism-informed ML；强调可解释性与跨场景泛化 |

---

## 2. DeepPE

**标准引用**

Kim HK, Yu G, Park J, et al.  
**Predicting the efficiency of prime editing guide RNAs in human cells.**  
*Nature Biotechnology*. 2021;39:198–206.  
DOI: `10.1038/s41587-020-0677-y`

**时间说明**

- Online publication：2020
- 正式卷期：2021
- 因此文献中可能同时看到 “DeepPE 2020” 和 “DeepPE 2021”

**意义**

DeepPE 是早期大规模 pegRNA 效率预测工作的代表之一，将

\[
\text{pegRNA design} \rightarrow \text{editing efficiency}
\]

系统化为监督学习任务。

---

## 3. Easy-Prime

**标准引用**

Li Y, Chen J, Tsai SQ, Cheng Y.  
**Easy-Prime: a machine learning–based prime editor design tool.**  
*Genome Biology*. 2021;22:235.  
DOI: `10.1186/s13059-021-02458-0`

**方法特点**

Easy-Prime 采用：

\[
\text{显式 PE 设计特征} + \text{XGBoost}
\]

其特征包含 PBS、RTT、编辑位置、编辑类型、sgRNA 活性、RNA folding 等。

**与 TFM 项目的关系**

这是当前 “表格特征 → 通用机器学习模型” 路线最直接的前驱之一。

后续 TFM 项目不能声称“首次把 pegRNA 转成表格特征进行预测”，更合理的创新点应放在：

- 多数据集整合
- 跨 cell / editor 迁移
- In-context learning
- Few-shot adaptation
- 低成本定制

---

## 4. PRIDICT

**标准引用**

Mathis N, Allam A, Kissling L, et al.  
**Predicting prime editing efficiency and product purity by deep learning.**  
*Nature Biotechnology*. 2023;41:1151–1159.  
DOI: `10.1038/s41587-022-01613-7`

**核心方法**

- Attention-based bidirectional RNN
- 输入 pegRNA / target 的序列与设计信息
- 同时预测：
  - intended editing
  - unintended editing

**数据规模**

约：

\[
92,423 \text{ pegRNAs}
\]

覆盖约：

\[
13,349 \text{ human pathogenic variants}
\]

**与当前项目的关系**

可以考虑：

\[
\text{PRIDICT generator}
\rightarrow
\text{自建 TFM scorer}
\]

即仅复用候选 pegRNA 的设计/枚举部分，不复用其 BiRNN scorer。

---

## 5. MinsePIE

**标准引用**

Koeppel J, Weller J, Peets EM, et al.  
**Prediction of prime editing insertion efficiencies using sequence features and DNA repair determinants.**  
*Nature Biotechnology*. 2023;41:1446–1456.  
DOI: `10.1038/s41587-023-01678-y`

**核心定位**

MinsePIE 主要研究：

\[
\text{insertion sequence} \rightarrow \text{prime editing insertion efficiency}
\]

重点考虑：

- insertion sequence
- DNA repair determinants
- cell context
- genomic locus
- PE condition

**项目用途**

更适合做：

- insertion-specific benchmark
- OOD benchmark
- few-shot transfer benchmark

而不是主训练数据的唯一来源。

---

## 6. DeepPrime / DeepPrime-FT / DeepPrime-Off

**标准引用**

Yu G, Kim HK, Park J, et al.  
**Prediction of efficiencies for diverse prime editing systems in multiple cell types.**  
*Cell*. 2023;186:2256–2272.e23.  
DOI: `10.1016/j.cell.2023.03.034`

**数据规模**

约：

\[
338,996 \text{ pegRNA-target pairs}
\]

其中包含约：

\[
3,979 \text{ epegRNAs}
\]

覆盖：

\[
8 \text{ PE systems}
\]

和：

\[
7 \text{ cell types}
\]

**模型家族**

### DeepPrime

预测主要 PE 条件下的 editing efficiency。

### DeepPrime-FT

利用 transfer learning / fine-tuning 迁移到：

- 新细胞
- 新 PE variant
- epegRNA 环境

### DeepPrime-Off

预测 mismatch / off-target editing efficiency。

**与当前 TFM 项目的关系**

DeepPrime-FT 是最重要的迁移学习 baseline 之一。

TFM 项目的关键比较可以改成：

\[
\text{Traditional fine-tuning}
\quad vs \quad
\text{TFM in-context adaptation}
\]

重点比较：

- 需要多少新环境样本
- 是否需要重新训练
- 适配时间
- 算力需求
- 跨 cell / editor 的性能恢复速度

---

## 7. OPED

**标准引用**

Liu F, Huang S, Hu J, et al.  
**Design of prime-editing guide RNAs with deep transfer learning.**  
*Nature Machine Intelligence*. 2023;5:1261–1274.  
DOI: `10.1038/s42256-023-00739-w`

**核心路线**

\[
\text{raw sequence}
\rightarrow
\text{Transformer}
\rightarrow
\text{transfer learning}
\]

先利用较大数据预训练，再迁移到更广泛的 PE 任务。

**与 TFM 路线的对照**

OPED：

\[
\text{让模型直接从 raw sequence 学 representation}
\]

TFM 路线：

\[
\text{domain knowledge}
\rightarrow
\text{explicit tabular descriptors}
\rightarrow
\text{TFM}
\]

因此 OPED 是很适合作为“序列深度学习路线”的对照模型。

---

## 8. PRIDICT2.0 / ePRIDICT

**标准引用**

Mathis N, Allam A, Tálas A, et al.  
**Machine learning prediction of prime editing efficiency across diverse chromatin contexts.**  
*Nature Biotechnology*. 2025;43:712–719.  
DOI: `10.1038/s41587-024-02268-2`

**时间说明**

- Online publication：2024
- 正式卷期：2025

因此技术时间线上通常可以记作：

\[
\text{PRIDICT2.0 — 2024}
\]

但正式参考文献年份一般写 2025。

### PRIDICT2.0

继续扩展 PRIDICT 的 pegRNA 效率预测能力，覆盖更广泛的：

- replacement
- insertion
- deletion
- MMR context
- cellular context

### ePRIDICT

重点建模：

\[
\text{chromatin / genomic context}
\rightarrow
\text{PE efficiency}
\]

使用包括 chromatin accessibility、histone marks 等信息。

**对 TFM 项目的意义**

ePRIDICT 很重要，因为它表明实验环境与染色质信息天然适合作为结构化 context features。

---

## 9. DTMP-Prime

**标准引用**

Alipanahi R, Safari L, Khanteymoori A.  
**DTMP-prime: A deep transformer-based model for predicting prime editing efficiency and PegRNA activity.**  
*Molecular Therapy – Nucleic Acids*. 2024;35:102370.  
DOI: `10.1016/j.omtn.2024.102370`

**主要架构**

\[
\text{DNABERT}
+
\text{Transformer}
+
\text{multi-head attention}
+
\text{handcrafted features}
\]

因此属于：

\[
\text{sequence foundation representation}
+
\text{explicit features}
\]

的混合路线。

**项目意义**

它提醒我们：多来源数据整合时必须特别注意：

- 数据集重复
- 同一原始实验被不同模型重复收录
- train/test leakage
- 来源追踪

---

## 10. OptiPrime

**标准引用**

Hsu A, Chen PJ, Li AH, et al.  
**Mechanistic machine learning enables interpretable and generalizable prediction of prime editing outcomes.**  
*bioRxiv*. 2026.  
DOI: `10.64898/2026.02.20.706353`

**注意**

截至 2026 年，该工作仍属于预印本，因此在 related work 中需要明确注明：

> preprint

**核心路线**

强调：

\[
\text{mechanistic knowledge}
+
\text{machine learning}
\]

而不是纯粹的数据驱动黑盒模型。

关注的任务还包括：

- PE efficiency
- PE3 nicking guide
- twinPE
- MMR
- silent edit selection
- primary cells
- in vivo context

**对当前项目的意义**

OptiPrime 说明该领域正在从单纯追求 IID prediction accuracy，逐渐转向：

\[
\boxed{
\text{interpretability}
+
\text{generalization}
+
\text{mechanistic knowledge}
}
\]

这与 context-adaptive TFM 的研究方向存在明显交集。

---

# DOI 快速列表

```text
DeepPE
10.1038/s41587-020-0677-y

Easy-Prime
10.1186/s13059-021-02458-0

PRIDICT
10.1038/s41587-022-01613-7

MinsePIE
10.1038/s41587-023-01678-y

DeepPrime / DeepPrime-FT / DeepPrime-Off
10.1016/j.cell.2023.03.034

OPED
10.1038/s42256-023-00739-w

PRIDICT2.0 / ePRIDICT
10.1038/s41587-024-02268-2

DTMP-Prime
10.1016/j.omtn.2024.102370

OptiPrime
10.64898/2026.02.20.706353
```
