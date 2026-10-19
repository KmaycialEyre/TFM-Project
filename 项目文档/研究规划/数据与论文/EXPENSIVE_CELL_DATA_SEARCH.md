# 贵细胞 PE 数据：先找什么、去哪找、现在有什么

> 状态：检索稿，2026-09-08  
> 对应立意：`THESIS_PIVOT.md` 第三条（便宜细胞先验 → 贵细胞少实验成功）  
> 目的：把「原代 / iPSC / 类器官」从口号落成可下载、可配对的表。

---

## 先接受的现实

公开文献里**没有**一张像 DeepPrime / PRIDICT2 那样、在人原代 T、iPSC 或类器官上测过上万条 pegRNA 的库。这些体系太贵，做不了 sensor / 自靶向文库。

因此不要按「再找一个贵细胞 DeepPrime」去搜。要按用途分层：

| 等级 | 要什么 | 现在有没有 | 能支撑的 claim |
|---|---|---|---|
| **A** | 同一文库同时出现在便宜细胞和贵体系，每条都有效率 | **有**：PRIDICT2 Library-Diverse 的小鼠肝 in vivo | 计算上的便宜→贵、同设计迁移 |
| **B** | 同一个 intended edit，贵侧 ≥8 条不同 pegRNA，且便宜细胞有数 | **有一批**：OptiPrime 治疗战役、部分 HSPC 优化 | in-silico BO / 「少实验成功」回放 |
| **C** | 同一个 edit，贵侧只有 1–3 条，但和 HEK 对照过 | **有**：类器官、iPSC、部分原代 T | 只能说「方向能过去」，不能做 BO |
| **D** | 只有贵细胞、没有便宜对照 | 很多治疗论文 | 不能支撑便宜→贵 |

人原代 T / iPSC / 患者类器官目前几乎全是 **B 或 C**。库级贵细胞目前只有小鼠肝。

---

## 仓库里已经有的：先用这条 A

PRIDICT2 Library-Diverse 把同一套 pegRNA–target 对测在：

- HEK293T（便宜）
- K562 / K562-MLH1dn（中间）
- **小鼠肝细胞 in vivo**（贵代理）

正式实验覆盖里，`mouse_hepatocyte_in_vivo` 约 **10,738** 行，和 HEK/K562 是同一张文库，不是另一套位点。下载口就是已登记的 PRIDICT2 补充表：

- 论文：Mathis et al., *Nat Biotechnol* 2024, doi:10.1038/s41587-024-02268-2
- 表：Supplementary Table 1（编辑效率）
- 脚本：https://github.com/uzh-dqbm-cmi/PRIDICT2  
- 补充文件镜像：https://github.com/Schwank-Lab/epridict/tree/supplementary_files

必须写进局限、不能藏：

- 是小鼠肝，不是人原代肝；
- AAV / Sleeping Beauty 投递，作者自己写了：定量可能包含未整合的 AAV 附加体；
- OptiPrime 对齐时已标 `out_of_spec`，机制句不要拿它当主证据。

它能做的是：**同设计、跨「易培养细胞 → 体内肝」的 Q_accel 回放。** 这是现在唯一不需要再下载就能开工的 A 级表。统一大表协议已收这条；本地 `data/pridict2/raw/` 若是空的，按 `workspace/xudongran/scripts/download_datasets.py` 拉补充表即可。

---

## 真正的人贵细胞：按类型列可下载入口

下面只收「补充表 / GEO / SRA / EGA 能拿到序列+效率」的来源。WGS 克隆测序若没有 pegRNA 效率表，标为不可建模。

### 1. 原代人 T 细胞

| 来源 | 规模（约） | 便宜对照 | 下载 |
|---|---|---|---|
| Hsu / Liu, OptiPrime, *Nat Biotechnol* 2026 | IL2RB 等，约 6 条设计（3 条 silent + 3 条对照）；正文写了 HEK 上先筛 24 条再下 T | **有**，正是便宜→贵叙事 | 论文页 Supplementary Tables 3–5（xlsx）；processed 表在 SI；原始文库测序 SRA **PRJNA1314411**；代码 https://github.com/alvin-hsu/optiprime-src |
| Yan / Liu, PE7, *Nature* 2024 | 原代 CD3+ T，约 8 个位点；比的是编辑器/pegRNA 末端，不是 PBS/RTT 扫描 | 部分位点在 K562/U2OS 有对照，不是完整 HEK 文库 | 论文 Extended Data / Source Data；doi:10.1038/s41586-024-07259-6 |
| L-epegRNA, *Nat Biotechnol*（图 5） | T 和 CD34+ 各少数位点，RNP / mRNA | 通常无同设计 HEK 全表 | 论文图源数据 |
| Petri / Wolfe 等，短 PBS / cold shock | FANCF、CCR5Δ32 等，每位点 1–几条 | 成纤维有平行，HEK 不一定全 | 论文补充图/表 |

T 细胞现在只够讲 **B/C 级个案**，不够训模型。OptiPrime 的 IL2RB 最值钱：作者已经在 HEK 里手工筛过，再把少数条电转到原代 T。

### 2. 原代 HSPC / 患者 CD34+

| 来源 | 规模（约） | 便宜对照 | 下载 |
|---|---|---|---|
| Everette et al., *Nat Biomed Eng* 2023 | 健康供体 + SCD 患者 HSPC；HBB 及 DNMT1/HEK3/RUNX1/RNF2；多条 nicking / 投递条件 | 位点是常见 HEK 位点，但表不是「同一条 pegRNA 的 HEK 文库配对」 | doi:10.1038/s41551-023-01026-0；Supplementary Tables 1–7 |
| Yan / Liu PE7 | HBB、ATP1A1，供体 n≈3 | 弱 | 同上 PE7 论文 |
| 其他 Blood / Nat BME 治疗文 | 常常 1 个 edit、1 条 lead pegRNA | 无 | 只作叙事，不作表 |

HSPC 适合当「贵细胞成功」的湿实验对标，不适合当训练集。

### 3. 患者成纤维 / MEF（比 T/iPSC 便宜，但仍比 HEK 贵）

| 来源 | 规模（约） | 便宜对照 | 下载 |
|---|---|---|---|
| OptiPrime COL7A1 p.R185X，RDEB 患者成纤维 | 正文：3 条 OptiPrime 设计到 37%；6 条其他预测器 <5% | HEK / 预测器对照有 | SI Table 3 |
| OptiPrime Kif1a，小鼠胚胎成纤维 + 脑内 AAV | 两轮共约 15 条 pegRNA，再体内验证 | 成纤维轮次本身就是少实验优化 | SI Table 3；体内是终点，不是文库 |
| Wolfe / Petri 等 Rett 成纤维 MECP2 T158M | 每位点 1–几条 | 有 FANCF 平行 | 论文补充 |

这一档对「少实验成功」最像：本来就是在贵/半贵细胞里试十几条。

### 4. 类器官 / 原代干细胞

| 来源 | 规模（约） | 便宜对照 | 下载 |
|---|---|---|---|
| Schene et al., *Nat Commun* 2020 | 肝、肠类器官；HEK3、CTNNB1 等少数位点；**同一实验里有 HEK293T / Caco-2** | **有，C 级里最好的一对** | 论文 Supplementary Data 1（xlsx）；WGS 在 EGA **EGAS00001004611**（受控，且是克隆 WGS，不是效率表） |
| Geurts et al., *Life Sci Alliance* 2021 | 肠类器官 CFTR；约 8 组 pegRNA/PE3 | 弱 | Table S1；预印本 doi:10.1101/2020.10.05.325837 |

类器官没有库。Schene 的价值是：**同一批实验、同一位点、类器官 vs HEK**。EGA 的 WGS 不要下，对排序/BO 没用。

### 5. iPSC / hPSC

公开的几乎全是「做出等基因系」的方法文，每篇 1–3 个位点、1–几条 pegRNA：

- Li / Soldner, *eLife* 2022（hESC/hiPSC，LRRK2、SNCA）：Supplementary file 2 有序列
- Wu / Zhou, *STAR Protocols* 2023：操作流程，不是数据集
- 2024–2025 若干 iPSC 疾病模型文：同样是单 edit

**目前没有可用的 iPSC PE 文库。** 不要把 iPSC 写进计算主实验，除非自己做或和湿实验组合作。

---

## 怎么继续找（固定检索式，避免再漫游）

只要同时满足四列，才记进清单：

1. `cell` 是原代 / iPSC / 类器官 / 体内，不是又一个癌细胞系；
2. 有 pegRNA 序列（spacer + PBS + RTT，或完整 oligo）；
3. 有数值效率（%，或 reads 可算出 %）；
4. 能不能接到一条便宜细胞测量（同文、同 editseq、或能映射到已有 HEK 表）。

检索入口按这个顺序：

```text
# 论文（Europe PMC / PubMed）
"prime editing" AND (iPSC OR "induced pluripotent" OR organoid
  OR "primary T" OR "primary human T" OR HSPC OR CD34
  OR fibroblast OR hepatocyte OR "in vivo")
AND (pegRNA OR epegRNA)
AND (efficiency OR "editing rate" OR supplementary)

# 原始测序
GEO / SRA / ENA：同样关键词
已知 BioProject：
  PRJNA1314411   OptiPrime 文库（HEK/HeLa，不是贵细胞）
  PRIDICT2 论文 Data availability 里的 SRA（Library-Diverse 含小鼠肝）

# 补充表
Nature / Nat Biotechnol / Nat Commun 文章页的
  Supplementary Data / Source Data / Supplementary Tables xlsx
不要先下 FASTQ。
```

实验室优先：

- Schwank（苏黎世）：PRIDICT、PRIDICT2、肝 in vivo、类器官修复
- Liu / Merkin（Broad）：PE4/PE5、PE6、PE7、OptiPrime、HSPC SCD、原代 T
- Kim（DeepPrime）：主数据是细胞系；贵细胞通常只有验证点
- Clevers / Hubrecht：类器官 PE（Schene / Geurts）

每找到一篇就填一行，缺任何一列就标 `incomplete`，不要进统一大表。

建议登记列：

`paper, doi, cell, n_designs, n_edits, cheap_pair, file_url, license, grade(A/B/C/D), usable_for`

---

## 不要去找的东西

- 只给 WGS / 脱靶、没有 pegRNA 效率的 EGA/SRA（Schene WGS、多数治疗文的克隆测序）
- 植物 PE 大表（Gao 组）：细胞经济学对不上
- 又一篇 HEK/HeLa/K562 文库：那是便宜细胞，不是缺口
- 「作者可应要求提供」且没有 SI 表：当没有

---

## 建议的工作顺序

1. **本周只做 A。** 确认统一大表里 HEK293T ↔ `mouse_hepatocyte_in_vivo` 的同 `design_id` / 同 `editseq` 重叠，按 intended edit 数一下每个编辑在肝侧有多少条 pegRNA。这是唯一能立刻跑 Q_accel 回放的表。
2. **下一周收 B。** 下载 OptiPrime SI Tables 3–5，抽出原代 T、RDEB 成纤维、Kif1a MEF/体内的逐设计效率；能接到 HEK 预筛的标 `paired`。
3. **并行收 C，当补充。** Schene Supplementary Data 1、Everette Supp Tables、PE7 source data。用来写「人贵细胞上也有同位点对照」，不进主回放。
4. **iPSC 先空着。** 除非合作组能提供 ≥8 条/编辑的表，否则计算故事不要写 iPSC。

对外可以讲「我们要做贵细胞」；对内当前唯一库级贵体系仍是 **PRIDICT2 小鼠肝**，人原代/类器官只能当少样本战役。

论文级清单（DOI、大约条数、补充表位置）见 `EXPENSIVE_CELL_PAPERS.md`。
