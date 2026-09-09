# 贵细胞 PE 补充表（探索下载）

> 2026-09-08。对应 `workspace/sunxiran/reports/EXPENSIVE_CELL_PAPERS.md`。  
> **未并入统一大表。** 原始文件在 `raw/<paper_slug>/`，被根目录 `.gitignore` 忽略。

用途：同编辑便宜→贵、少实验成功（Q_accel）的配对审计。不是新的训练文库。

哈希与状态见 [`manifest.json`](manifest.json)。PRIDICT2 官方副本在 `data/pridict2/raw/`，这里只放符号链接。

## 已下载

| 目录 | 等级 | 关键表 |
|---|---|---|
| `raw/mathis_2024_pridict2/` | A | PRIDICT2 Supp Table 1（61 MB；含小鼠肝） |
| `raw/sousa_2024_natbme/` | B | ST2 gRNA + 图源数据 |
| `raw/hsu_2026_optiprime/` | B | SI Tables 3–5（内源 + Lib-MMR + Lib-CV） |
| `raw/bulcaen_2024_cellrepmed/` | B | mmc2 guideRNAs；mmc3–5 脱靶/CRISPResso |
| `raw/everette_2023_natbme/` | B | ST2 pegRNA/nick；图源数据 |
| `raw/schene_2020_natcommun/` | C | SI PDF + 脱靶/图源 xlsx |
| `raw/geurts_2021_lsa/` | C | Table S1–S2 |
| `raw/nelson_2022_epegrna/` | C | ST1 pegRNA 序列 |
| `raw/petri_2021_natbiotech/` | C | SI tables 1–16 |
| `raw/yan_2024_pe7/` | C | SI Tables 1–10（32 MB） |
| `raw/lei_2024_lepegrna/` | C | 序列/引物表 |
| `raw/li_2022_elife/` | C | Zenodo `Tabular_final_v2.xlsx` |

## 未下 / 跳过

- **Bonnycastle 2024**：Sage/Liebert Cloudflare 403，PMC recaptcha。需浏览器手动下 Supplementary Tables S1–S4。
- 体内肝/视网膜/脑 1–几条 lead（D 级）。
- SRA / FASTQ、OptiPrime 合成预训练、Li 2022 的 593 MB NGS zip。

下一步先做配对审计，不要直接拼进 `prime_editing_unified`。
