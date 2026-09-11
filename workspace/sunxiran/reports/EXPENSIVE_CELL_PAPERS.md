# 贵细胞 pegRNA 数据论文清单

> 2026-09-08。只收「贵/半贵体系里有 pegRNA 序列 + 数值效率」的论文。  
> 检索口径见 `EXPENSIVE_CELL_DATA_SEARCH.md`。  
> n 是正文/补充表里能数出来的设计数，不是文库名义规模。

等级：

- **A**：同一文库同时在便宜细胞和贵体系，每条都有效率
- **B**：同一 intended edit，贵侧 ≥8 条设计，且能接到便宜细胞数字
- **C**：贵侧 1–几条，但和 HEK/细胞系对照过
- **D**：只有贵细胞，或效率只在图里、表不完整

---

## 先下这 6 篇

| 优先 | 论文 | 为什么先下 | 等级 | 本地 |
|---|---|---|---|---|
| 1 | Mathis 2024 *Nat Biotechnol* PRIDICT2 | 唯一 A。小鼠肝 ≈10738 行，和 HEK/K562 同文库。仓库协议已收 | A | `data/pridict2/raw/` |
| 2 | Sousa 2024 *Nat Biomed Eng* CFTR F508del | HEK 上扫了约 178 条 epegRNA，再下到患者气道上皮。最完整的便宜→贵战役 | B | `data/expensive_cell_pe/raw/sousa_2024_natbme/` |
| 3 | Hsu 2026 *Nat Biotechnol* OptiPrime | 原代 T、RDEB 成纤维、Kif1a MEF/脑；SI Tables 3–5 | B | `data/expensive_cell_pe/raw/hsu_2026_optiprime/` |
| 4 | Bulcaen 2024 *Cell Rep Med* | 约 20 条 pegRNA 先在 HEK/16HBE，再直肠类器官和鼻上皮 | B | `data/expensive_cell_pe/raw/bulcaen_2024_cellrepmed/` |
| 5 | Bonnycastle 2024 *CRISPR J* | iPSC 21 条 unique pegRNA；同一套 RNA 组分在 HEK 对照过 | B | `data/expensive_cell_pe/raw/bonnycastle_2024_crisprj/` |
| 6 | Schene 2020 *Nat Commun* | 肝/肠类器官与 HEK293T、Caco-2 同一批实验 | C | `data/expensive_cell_pe/raw/schene_2020_natcommun/` |

---

## 1. 库级贵代理（A）

| 论文 | DOI | 贵体系 | 约多少条 | 便宜对照 | 数据在哪 |
|---|---|---|---|---|---|
| Mathis et al. Predicting prime editing efficiency across diverse edit types and chromatin contexts. *Nat Biotechnol* 2024 | [10.1038/s41587-024-02268-2](https://doi.org/10.1038/s41587-024-02268-2) | 小鼠肝 in vivo（AAV+SB 文库 + AdV PE） | Library-Diverse 约 3 万设计；肝侧覆盖约 10738 行 | HEK293T、K562、K562-MLH1dn 同文库 | Supp Table 1；[PRIDICT2](https://github.com/uzh-dqbm-cmi/PRIDICT2)；[ePRIDICT SI](https://github.com/Schwank-Lab/epridict/tree/supplementary_files) |

局限：小鼠、可能含 AAV 附加体。机制句不要当主证据。计算上的 Q_accel 只能先靠这篇。

---

## 2. 同编辑多设计战役（B，最像新立意）

| 论文 | DOI | 贵体系 | 约多少条 | 便宜对照 | 数据在哪 |
|---|---|---|---|---|---|
| Sousa, Hemez, Liu et al. Systematic optimization of prime editing for CFTR F508del. *Nat Biomed Eng* 2024 | [10.1038/s41551-024-01233-3](https://doi.org/10.1038/s41551-024-01233-3) | 患者原代气道上皮；16HBE 支气管系 | HEK 上 24 条 PE2 + 约 178 条 epegRNA PBS/RTT 扫描，再下到原代 | **有，同一 edit** | Supp Tables 1–2；PMC11754097 |
| Hsu, Chen, Li, Liu et al. OptiPrime. *Nat Biotechnol* 2026 | [10.1038/s41587-026-03261-7](https://doi.org/10.1038/s41587-026-03261-7) | 原代人 T（IL2RB）；RDEB 成纤维（COL7A1）；Kif1a MEF + 小鼠脑 | T：约 6 条（HEK 先筛 24）；成纤维约 9；Kif1a 两轮约 15 | HEK/HeLa 文库是训练，战役本身有 HEK 预筛 | SI Tables 3–5；SRA PRJNA1314411（文库，不是 T） |
| Bulcaen, Carlon et al. CFTR L227R / N1303K in organoids and airway cells. *Cell Rep Med* 2024 | [10.1016/j.xcrm.2024.101544](https://doi.org/10.1016/j.xcrm.2024.101544) | 患者直肠类器官、人鼻上皮基底细胞 | 约 20 条 pegRNA（多 PAM × PBS/RTT） | HEK293T、16HBE 先测再下原代 | Table S1；论文 supplemental |
| Everette, Newby, Liu et al. SCD HSPC. *Nat Biomed Eng* 2023 | [10.1038/s41551-023-01026-0](https://doi.org/10.1038/s41551-023-01026-0) | 健康供体 + SCD 患者 CD34+ | HBB 多条 nicking/投递；另有 DNMT1、HEK3、RUNX1、RNF2 | 位点常见于 HEK，但是条件优化不是完整 HEK 文库配对 | Supp Tables 1–7 |
| Bonnycastle, Swift, Collins et al. Isogenic iPSC by PE. *CRISPR J* 2024 | [10.1089/crispr.2023.0066](https://doi.org/10.1089/crispr.2023.0066) | 人 iPSC，6 个 T2D 位点 | 优化系统下 21 条 unique pegRNA、56 次转染 | **同一套 RNA 在 HEK293T 对照**（ABCC8、GCK、HNF4A） | Supp Table S2；PMC10880268 |
| Geurts et al. PE in intestinal organoids. *Life Sci Alliance* 2021 | [10.26508/lsa.202000940](https://doi.org/10.26508/lsa.202000940) | 肠类器官 CFTR-F508del | 8 组 pegRNA/PE3（PBS 14/15 × RT 17/37 × nick 距离） | 弱 | Table S1 |

Sousa 是目前最接近「便宜细胞把设计空间探完，再让贵细胞少测」的公开战役。OptiPrime 把这件事写成了方法论文的验证段。

---

## 3. 类器官 / 原代上皮（多为 C，Schene 和 Bulcaen 除外）

| 论文 | DOI | 体系 | 约多少条 | 便宜对照 | 数据在哪 |
|---|---|---|---|---|---|
| Schene et al. PE for functional repair in patient-derived models. *Nat Commun* 2020 | [10.1038/s41467-020-19136-7](https://doi.org/10.1038/s41467-020-19136-7) | 肝、肠类器官；HEK3、CTNNB1、ABCB11 | 每个位点多条 PBS/RTT；正文写效率可差 50 倍 | **同一实验 HEK293T / Caco-2** | Supplementary Data 1（xlsx）。EGA EGAS00001004611 是 WGS，不要下 |
| Bulcaen 2024 | 见上 | 直肠类器官 + 鼻上皮 | 约 20 | HEK/16HBE | Table S1 |
| Geurts 2021 | 见上 | 肠类器官 | 8 | 弱 | Table S1 |
| 一篇 2025 CF LNP / pPEAR_CFTR（PMC12710416） | 见该 PMC | 先在 CFBE / HEK 报系统上比 pegRNA | 约 11 条 reporter | HEK 有，类器官/肺投递是后半段 | Supp Fig S2 |

---

## 4. 原代 T / HSPC / 成纤维 / 神经元（C 为主）

| 论文 | DOI | 体系 | 约多少条 | 便宜对照 | 数据在哪 |
|---|---|---|---|---|---|
| Anzalone, Liu et al. 原文. *Nature* 2019 | [10.1038/s41586-019-1711-4](https://doi.org/10.1038/s41586-019-1711-4) | 小鼠原代皮层神经元 DNMT1 | 1 个位点 | HEK 大量位点，不是同设计文库 | Supp Tables 2–3 |
| Petri, Joung, Yeh et al. PE RNP. *Nat Biotechnol* 2021 | [10.1038/s41587-021-00901-y](https://doi.org/10.1038/s41587-021-00901-y) | 原代人 T | 3 组 pegRNA/ngRNA；T 上 1.5–7.5% | **同一 3 组在 HEK293T 到 21%** | Supp Table 6 |
| Nelson, Liu et al. epegRNA. *Nat Biotechnol* 2022 | [10.1038/s41587-021-01039-7](https://doi.org/10.1038/s41587-021-01039-7) | 原代人成纤维；Tay-Sachs 患者成纤维 HEXA | 疾病位点少量设计 | HEK 有平行（PRNP、HEXA） | Supp Tables；Fig. 4 |
| Chen, Liu et al. PE4/PE5. *Cell* 2021 | [10.1016/j.cell.2021.09.018](https://doi.org/10.1016/j.cell.2021.09.018) | 患者细胞、iPSC、原代 T（验证段） | 全文 191 edits / 7 种细胞，贵侧是子集 | 主数据仍是细胞系 | Zenodo 处理后的 CRISPRi；贵细胞看 SI / source data |
| Everette 2023 | 见上 | CD34+ / 患者 HSPC | 条件多、设计少 | 弱 | Supp 1–7 |
| Yan, Liu et al. PE7 / La. *Nature* 2024 | [10.1038/s41586-024-07259-6](https://doi.org/10.1038/s41586-024-07259-6) | 原代 CD3+ T（约 8 位点）；CD34+ HBB、ATP1A1 | 比编辑器/3′ 末端，不是 PBS/RTT 扫描 | K562/U2OS 有 | Extended Data Fig. 11；source data |
| Lei, Yin et al. L-epegRNA. *Nat Biotechnol* 2024 | [10.1038/s41587-024-02394-x](https://doi.org/10.1038/s41587-024-02394-x) | 原代 T、CD34+ | 少数位点，RNP / mRNA | 细胞系对照为主 | Fig. 5 source data |
| Hsu 2026 OptiPrime | 见上 | 原代 T、成纤维 | 见 B | 有 | SI 3–5 |
| Fiumara, Naldini et al. Genotoxic effects in HSC. *Nat Biotechnol* 2023 | [10.1038/s41587-023-01915-4](https://doi.org/10.1038/s41587-023-01915-4) | CD34+ HSPC、原代 T | 位点少，主终点是基因毒性 | 不宜当效率训练集 | 论文 SI |

Petri 2021 虽然只有 3 条，但是 **同一试剂、HEK vs 原代 T** 的干净对照，适合放进 C 级配对图。

---

## 5. iPSC / hPSC / hESC

| 论文 | DOI | 体系 | 约多少条 | 便宜对照 | 数据在哪 |
|---|---|---|---|---|---|
| Bonnycastle 2024 | 见上 | iPSC 6 个 T2D 位点 | **21 unique** | HEK 同试剂 | S2 |
| Li, Soldner et al. Isogenic hPSC. *eLife* 2022 | [10.7554/eLife.79208](https://doi.org/10.7554/eLife.79208) | hESC / hiPSC；HEK3、LRRK2、SNCA | 每位点 1–几条；比的是投递 | 弱 | Supp file 2；Zenodo 10.5281/zenodo.6941502 |
| Li, Zhou et al. p53 抑制增强 PE. *Nat Commun* 2022 | [10.1038/s41467-022-34045-7](https://doi.org/10.1038/s41467-022-34045-7) | WT / 患者 iPSC；LMNA、GBA、LRRK2 | 每位点 1–几条 | 弱 | 论文表 / SI |
| Habib et al. PE outcomes in hESC. *Nucleic Acids Res* 2022 | [10.1093/nar/gkab1295](https://doi.org/10.1093/nar/gkab1295) | 人胚胎干细胞 | 多位点结局分析 | 细胞系对照有限 | 论文 SI |
| Sürün et al. mRNA PE in iPSC. *Genes* 2020 | [10.3390/genes11050511](https://doi.org/10.3390/genes11050511) | iPSC | 很少 | 弱 | 论文 |
| Wu / Zhou. Protocol in hPSC. *STAR Protocols* 2023 | 10.1016/j.xpro.2023.102583 | 操作流程 | 不是数据集 | — | 跳过建模 |
| MDPI 2025 NMNAT1 / PRPF iPSC | [10.3390/ijms26010114](https://doi.org/10.3390/ijms26010114) | iPSC | NMNAT1 设计了 10 条、用了 2 条 | 弱 | Tables 2–5、S2 |

iPSC 里真正能数出「多设计 + HEK 对照」的，目前就是 **Bonnycastle 2024**。

---

## 6. 体内（肝 / 视网膜 / 脑）— 多数 D，Böck 系列可作叙事

这些论文几乎都是 1 个疾病等位基因、1–几条 lead pegRNA。不能训模型，只能当「贵体系终点」。

| 论文 | DOI | 体系 | 备注 |
|---|---|---|---|
| Böck, Schwank et al. *Sci Transl Med* 2022 | [10.1126/scitranslmed.abl9238](https://doi.org/10.1126/scitranslmed.abl9238) | 小鼠肝 Dnmt1、Pah enu2 | 和 PRIDICT2 肝文库同一实验室 |
| Schwank 组后续 LNP/PE7 肝 *Nat Biomed Eng* 2025 | [10.1038/s41551-025-01399-4](https://doi.org/10.1038/s41551-025-01399-4) | 小鼠肝 PKU | 比过 PRIDICT2 设计的 silent pegRNA |
| Jang et al. *Nat Biomed Eng* 2021 | 10.1038/s41551-021-00788-9 | 小鼠肝、眼 | 少设计 |
| Liu P. et al. 肝 SERPINA1 2021；Gao / Zheng Pcsk9；Bin Liu Fah | 见综述 [10.3389/fgeed.2023.1148650](https://doi.org/10.3389/fgeed.2023.1148650) | 小鼠肝 | 各 1 个位点 |
| 视网膜 rd12 / rd1 分裂 AAV | 10.1038/s41392-022-01234-1；10.1038/s41467-025-57628-6 | 小鼠视网膜 | 少设计 |
| OptiPrime Kif1a 脑 | 见 Hsu 2026 | 小鼠皮层 >40% | 成纤维 15 条预筛后再体内 |

---

## 7. 明确不收进贵细胞表的

- DeepPrime / PRIDICT / PrimeNet / OptiPrime **训练文库**：HEK、HeLa、K562，不是缺口。
- Gould / Ren 等 sensor、HAP1 MAVE：细胞系功能筛选。
- 植物 PE 大表。
- 只给 WGS / 脱靶的 EGA、SRA。
- PASSIGE / PASTE / QuadPE：大片段整合，不是 pegRNA 效率排序任务。

---

## 建议阅读顺序（论文本身）

1. Mathis 2024 — 确认肝表和 HEK 的 `design_id` 怎么对齐。  
2. Sousa 2024 — 看他们如何在 HEK 扫 PBS/RTT，再只把少数条送进患者气道。这就是要模仿的实验叙事。  
3. Hsu 2026 验证段 + SI 3–5 — 原代 T / 成纤维 / 体内的逐设计数。  
4. Bulcaen 2024、Bonnycastle 2024、Schene 2020 — 补类器官和 iPSC。  
5. Petri 2021、Nelson 2022、Yan 2024 — 补「同一试剂跨 HEK→原代」的小配对。

补充表已拉到 `data/expensive_cell_pe/raw/<paper_slug>/`（2026-09-10 补完 Bonnycastle、Chen、Frontiers CF LNP）。哈希与状态见 `data/expensive_cell_pe/manifest.json`。PRIDICT2 官方文件在 `data/pridict2/raw/`。Bonnycastle 的 Table S2 是 docx，不是 xlsx。先不要并进统一大表。
