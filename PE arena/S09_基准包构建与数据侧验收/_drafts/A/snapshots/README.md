# snapshots（只读路径，不拷贝大文件）

本目录不复制指南、S01–S08 正式包、可行性审计大表、Feat8、FASTQ、xlsx、`.pt/.pkl/.sav`。

只读核回路径（均在 PE arena 工作区内）：

- `可行性审计/原始资料/p53_D16_R{1,2,3}_unfiltered.csv` 与 `*_backsub.csv`
- `可行性审计/原始资料/p53_design.csv`（恢复方向／组键时读；不整表拷贝进包）
- `可行性审计/原始资料/p53_plasmid_unfiltered.csv`（减数核对）
- `可行性审计/原始资料/minsepie_results.tsv`、`minsepie_screendata.csv`
- Feat8 与 pridict2 xlsx：只登记哈希，见各包 `audits/source_asset_hashes.parquet` 与 Diverse lineage
- S04 E1 冻结名单：`S04_科学对象与测量含义/_drafts/A/snapshots/e1_probability_rows_2026-09-23.json`、`dev_tp53_rows_2026-09-23.json`、`e1_stress_rows_2026-09-23.json`（路径引用）

未打开目录名含「v1.0」的旧版存档。
