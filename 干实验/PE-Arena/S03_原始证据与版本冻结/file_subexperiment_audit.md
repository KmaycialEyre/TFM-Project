# 逐文件 / 子实验审计（S03 正式）

- 获取日期：2026-09-17。integrator：Agent C。
- decision：提案 / 未验证。不定稿任务 CO，不物化七表。
- **数据身份与逐文件事实听 A**（承接 `_drafts/A/file_subexperiment_audit.md`）。C 只加模型变体交叉引用，不改提供物、登录号、sheet 角色。
- 缓存范围保持原样：PRIDICT2.0 正式补表及部分作者表、DeepPrime ClinVar Feat8 + 两个 Small、TP53 设计与 D16 计数（D3 格式已查看未重定量）、MinsePIE sequences/results/modelling。
- 行数、`n_rows`、`max_row` 都不是已验收基准。
- 成功下载、`clean/final/test`、PDF 后缀都不等于任务资格。
- 哈希核验快照路径引用：`_drafts/A/snapshots/hash_verify_2026-09-17.json`（58/58 一致）。未把 Feat8 或草稿 snapshots 整目录复制进正式包。
- 机器可读副本：`file_subexperiment_audit.yaml`、`file_subexperiment_audit.csv`。
- **权重：** A 写「权重不在数据侧完成」。B 在个人克隆做了 keys-only。正式交叉引用 `artifact_manifest.yaml`：`personal_clone_inspected_not_frozen` ≠ PE Arena 冻结仓 ≠ 原生复现。

## 1. 已缓存 58 文件（哈希全部与 `可行性审计/结果/source_manifest.csv` 一致）

原始 snapshot_date 为可行性审计的 2026-09-12/13。本步只复算 SHA-256，未复制 Feat8 或其他大表进 S03。

### 1.1 DeepPrime（P4.2 对照接入，非新领域）

| asset_id | 文件 | provision_kind | 原生 ID / 单位 | 审计 |
| --- | --- | --- | --- | --- |
| A.CACHE.001 | `deepprime_README.md` | metadata | n/a | hkimlab 用法说明。Live HEAD 2026-09-17 = `9927238`，与缓存日期不同。网页动态 ≠ 跨版本承诺。 |
| A.CACHE.002–004 | `deepprime_tree.html` 等 3 个 GitHub HTML | metadata | n/a | 动态入口快照；evidence_grade=`inferred`。 |
| A.CACHE.005 | `dp_README.md` | metadata | n/a | yumin-c 训练仓说明。 |
| A.CACHE.006–008 | `dp_train_base.py` / `dp_train_ft.py` / `dp_utils_data.py` | metadata | n/a | 代码入口，不是测量真值。权重未装载。 |
| A.CACHE.009 | `dp_DeepPrime_dataset_final_Feat8.csv` | measured_design_result（兼 author_feature） | `No.`、`WT74_On`、`Edited74_On`；单位 `Measured_PE_efficiency`；`Fold`∈{0–4,Test}；74 nt 窗口 | 同 34 列 schema。库存约 288793 行**不是基准**。这是 ClinVar 样式处理表，后被 PRIDICT2.0 监督复用。未复制进 S03。缺 raw FASTQ 与 FineTune run 映射。 |
| A.CACHE.010 | `dp_DP_variant_293T_PE2_Conv_220428.csv` | measured_design_result | 同上 34 列 | Small HEK293T 背景，同研究非子来源。库存 n≈4064 不是基准。 |
| A.CACHE.011 | `dp_DP_variant_A549_PE2max_Opti_221114.csv` | measured_design_result | 同上 | Small A549 背景。库存 n≈4107 不是基准。PE2max Opti ≠ 把 OptiPrime 写成同一实验。 |
| A.CACHE.012 | `genet_PrimeEditor.py` | metadata | n/a | 工具脚本。 |

**未取得（同族）：** PRJNA868581 / PRJNA906920 FASTQ；ClinVar vs Small vs FineTune 的 run 级映射；DeepPrime 权重与 mean-std。两个 BioProject 标题已冻结（见 `_drafts/A/snapshots/ena_bioproject_metadata_2026-09-17.json`），**不能把哈希 Feat8 写成 P1.4 完成**。

### 1.2 PRIDICT2.0（P4.1 对照 + P1.1/P1.2 配对键）

| asset_id | 文件 | provision_kind | 说明 |
| --- | --- | --- | --- |
| A.CACHE.013–016 | README + `dataset.py` / `predict.py` / `process.py` | metadata | 代码。Live HEAD `c133c35`（2026-09-17）。 |
| A.CACHE.017–020 | article/pmc html+txt | metadata | 论文网页快照；动态内容不构成跨版本承诺。 |
| A.CACHE.021 | `pridict2_analysis.ipynb` | metadata | 作者分析笔记本。 |
| A.CACHE.022–024 | 三个 `*_tree.html` | metadata | 动态 GitHub 树。 |
| A.CACHE.025 | `pridict2_diverse_splits.xlsx` | measured_design_result | sheet `final_df_with_splits`：`Name/spacer/PBS/RTT`；HEK/K562 averageedited。split 元数据**不是**新实验。 |
| A.CACHE.026 | `pridict2_supplement.xlsx` | 见下表分 sheet | 正式补表。 |
| A.CACHE.027–029 | ePRIDICT supp README + tree HTML | metadata | ENCODE 轨道目录入口，不是 PE 测量。 |

**`pridict2_supplement.xlsx` 分 sheet（A.CACHE.026）**

| sheet | provision_kind | 原生 ID | 单位 | 缺什么 / 硬限制 |
| --- | --- | --- | --- | --- |
| Overview | metadata | Tab-Name | n/a | 索引。 |
| 1 | author_feature | Feature name | n/a | 特征词典，不是测量。 |
| 2 | measured_design_result | Name, spacer, PBS, RTT, barcode | HEK/K562/AdV averageedited 类百分比；另有作者特征与窗口 | 同名窗口可出现在不同物理 reporter / 训练上下文。**Diverse 保守全窗口 B1 多候选组 = 0 是硬限制，不是缺下载。** |
| 3–6 | design_only | Oligoname | Sequence (5to3) | 寡核苷酸/引物/TRIP inserts。5–6 不是完整整合查找表。 |
| 7 | measured_design_result（另含 model_prediction 列） | pegRNA_sequence, original_target | K562/HEK293T/HepG2 内源 vs reporter edited_percentage 与比值；另有 PRIDICT1/2 预测列 | **P1.1 配对键在表内。** 预测列不得填补缺失测量。配对完整性/任务资格未认证。 |
| 8 | metadata（native_non_pe_control） | sgRNA_sequence, editor | ABE8e/BE4max 等 edited_percentage | 排除出 PE B2 真值。 |
| 9–11 | metadata | Accession, ID | ENCODE 文件元数据 | ePRIDICT 轨道目录。 |
| 12 | measured_design_result（混合 PE/非 PE + 染色质） | barcode, chromosome, position | PE/ABE/BE/Cas9 editing_efficiency + ENCODE 窗口均值 | **P1.2：有 barcode+坐标，但不能认证为相对源基因组的「完整实际整合查找表」。** |

**未取得：** PRJNA1025026 FASTQ；子库→run 映射；完整 TRIP 实际整合 LUT（独立于 sheet 12 的源基因组坐标误用风险）。

### 1.3 MinsePIE（P2.1；已审计范围不外推）

| asset_id | 文件 | provision_kind | 原生 ID / 单位 |
| --- | --- | --- | --- |
| A.CACHE.030–035 | README、tree HTML、article html/txt | metadata | 入口与论文快照。 |
| A.CACHE.036–037 | `dataprep.py` / `modelling.py` | metadata | 建模脚本。权重/模型侧交叉引用，不完成本步。 |
| A.CACHE.038 | `minsepie_guides.xlsx` | design_only | ST5/ST6：target, name, 序列。四位点。 |
| A.CACHE.039 | `minsepie_sequences.tsv` | design_only | name, set, insert_sequence。 |
| A.CACHE.040 | `minsepie_results.tsv` | measured_design_result | name, experiment, cell_line, target；**percIns 相对丰度**。比 screendata 实验更多，不增加来源族。 |
| A.CACHE.041 | `minsepie_screendata.csv` | measured_design_result | name, experiment；percIns；含 HA/PBS/spacer。 |

硬限制：**相对插入丰度 ≠ B2**。无 SRA/ENA（Data availability 指向补充 Data 与 GitHub）。不得用预测填相对丰度缺口。四位点不得外推成长片段/TwinPE/PASTE。

### 1.4 TP53（P3.1；设计 / 样本计数 / 功能筛选必须分开）

| 层 | asset_id | 文件 | provision_kind | 原生 ID / 单位 | 说明 |
| --- | --- | --- | --- | --- | --- |
| **设计表** | A.CACHE.049 | `p53_design.csv` | design_only | peg_id, variant_index, HGVSp；`PBS_RTT_5to3`；`PEGG_score` | **PEGG_score 是设计分，不是编辑真值。** |
| **样本计数 D16** | A.CACHE.045–047 | `p53_D16_R{1,2,3}_unfiltered.csv` | measured_design_result | peg_id；reads / percents | 未选择编辑计数。 |
| **重定量副本** | A.CACHE.042–044 | `p53_D16_R{1,2,3}_backsub.csv` | requant_copy | peg_id；backsub 可为负 | 同一测量的背景减，不是新实验。 |
| **质粒库对照** | A.CACHE.048 | `p53_plasmid_unfiltered.csv` | measured_design_result | peg_id | 文库组成对照，不是细胞编辑效率。 |
| **D3 per-read** | A.CACHE.050–051 | `p53_D3_A549_sensor.csv`、`p53_D3_endogenous.csv` | measured_design_result | read_id | **格式已查看，未重定量。** 大文件未复制进 S03。 |
| **sensor–内源对照表** | A.CACHE.052 | `p53_sensor_endogenous.csv` | measured_design_result | 需与 design.peg_id 连接 | 配对表，不是 Nutlin 筛选。 |
| 入口/笔记本 | A.CACHE.053–057 | tree HTML + ipynb | metadata | n/a | GitHub HEAD `3516f34`。 |
| **误挂入口** | A.CACHE.058 | `pe_screening_tree.html` | metadata | n/a | **josephjinpark 仓库树，不是 Gould Nutlin 目录。** |

**功能筛选目录（未在 58 文件缓存内）：** GitHub `analysis/` 下 `D16_NUT_*`、`D25_NUT_*`、`D34_NUT_*`、`d16nut_d4/`、`screen_cell_counts/`、`competition_asay_data_FULL/`。这是同文库另一终点（挂 `S01.ST.FUNC` / `S01.ST.SCREEN`），不得用 PEGG_score 或 D16 `corr_perc` 填补。SRA PRJNA1014453 FASTQ 未下载。硬限制：单基因，不支持全基因组代表性。

### 1.5 缓存中明确不是测量真值的文件类

- 全部 `*_tree.html`、article/pmc 快照：动态网页，evidence_grade 多为 `inferred`。
- 全部 `*.py` / `*.ipynb`：方法入口；权重不在数据侧完成。
- A.CACHE.058：错误研究族入口，保留哈希但不计入 Gould 功能筛选已取得。

## 2. 未取得资产（按优先级；文件角色已冻，内容未取）

详见 `missing_and_conflicts.md`。此处只写「缺什么」，不用预测文件填。

### P0 独立背景

| 来源 | 已冻结的登录号 / 许可角色 | 缺的实际提供物 |
| --- | --- | --- |
| Herger HAP1 | ENA PRJEB85691 PUBLIC 2025-02-11；代码 MIT（Crick）；Zenodo 10.5281/zenodo.14843845 入口 | Zenodo processed 表（API 超时未取）；ENA FASTQ（刻意不整库下载）；surrogate vs 功能分数分表。**HAP1 ≠ 原代 T。** |
| PE7 | GSE255003 / PRJNA1073019 原代 T；PRJNA1071146 HSPC；GSE253424 / PRJNA1065772 = K562 small RNA-seq + PE7 mRNA-seq，**不是 pegRNA HT** | 处理矩阵、细胞比例 vs 等位基因效率分表。 |
| CFTR | PRJNA1055086 | counts；DNA 编辑 vs 功能纠正必须分列。OptiPrime 再分析是派生。 |
| UtPE | PRJNA1308257 | 作者 source XLSX；愈伤 vs T0 分母。 |
| Ferreira MMR | PRJEB47501 | Source Data / processed。不得与 Chen 合并成一个 MMR 文库。 |
| LargeDel | PRJNA1055687（Cas9/BE/PE 混合） | 长读长表；**PE 条件尚未抽出。** |

### P1 配对键

- reporter–内源：sheet 7 已在缓存，**完整性未认证**。
- TRIP 完整实际整合 LUT：**缺**（sheet 12 ≠ 已验收 LUT）。
- DeepPrime FineTune 条件→run：**缺**。
- Easy-Prime GSE175955 GSM 新测 vs Anzalone 复分析拆分：**缺**。rawX/topX/X_p 文件未取得。**四组件行 ≠ 四条候选。**

### 其余已登记、文件未取（摘）

DeepPE 自身 SRA/GEO + Supplementary Tables 3–4；PRIDICT 2023 HT；OptiPrime Lib-MMR/Lib-CV processed（PBS=13 是设计约束）；Cirincione ST1–4；Nelson；PE6/PE8；Prime-del；PE-tag PRJNA811252；McDiarmid；PrimeDesign 20 变异实测 PRJNA688137；Anzalone PRJNA565979；Chen PRJNA735408；CRA021006（不得并入 2023）；PE-Db；OPEDVar 稳定导出；NYGenome 批量设计；ClinVar 版本化 VCF；BE-dataHIVE JSON 分页快照；CHANGE-seq；PrimeNet `dataset.csv`（requant_copy，不增实验）。

## 3. 挂到 S01.ST.*（不改任务定义）

| 任务卡 | 本步可挂的资产角色 |
| --- | --- |
| `S01.ST.R0.native_replay_access_check` | 全部官方入口、缓存哈希、基础设施行 |
| `S01.ST.B1.exact_edit_candidate_selection` | TP53 设计表（仅设计）；Diverse **不得**在保守全窗口声称多候选组 |
| `S01.ST.B2.matched_endpoint_precise_edit_prediction` | Diverse/DeepPrime/D16 未选择计数；**MinsePIE 不挂 B2** |
| `S01.ST.B3.cross_cell_editor_source_regime` | Small 293T/A549；FineTune 映射未完成故不得写成已覆盖 |
| `S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime` | PRIDICT2 sheet 7；TP53 D3/sensor 表（未重定量）；TRIP LUT 仍缺 |
| `S01.ST.B6.offtarget_risk` / `product_purity` | LargeDel PE 子集未抽出；PE-tag 未取 |
| `S01.ST.INS.relative_insertion_abundance` | MinsePIE percIns |
| `S01.ST.FUNC.functional_recovery` / `S01.ST.SCREEN.enrichment_or_dropout` | Herger、TP53 Nutlin（未缓存）、CFTR 功能列（未取）、Cirincione dropout（未取） |
| `S01.ST.CELL.edited_cell_fraction` | UtPE 愈伤/T0（未取） |

## 4. Easy-Prime 与 PrimeNet（S03.1 粒度，文件未取得）

见 `_drafts/A/snapshots/easyprime_rawX_four_component_rows_2026-09-17.md`、`_drafts/A/snapshots/primenet_processed_table_schema_2026-09-17.md`。

- rawX：同一 `sample_ID` 四行 `sgRNA/PBS/RTT/ngRNA` = **一条**候选。
- topX：已选择子集。
- X / X_p：数值特征 ± 预测效率 → `author_feature` / `model_prediction`。
- PrimeNet `dataset.csv` 8:1:1 分割与 `DeepPE/` `PRIDICT/` `deepprime/` 重训目录是 **requant_copy**，不增加独立实验。二值表观 Y/N 不能用任意连续轨道替换。
