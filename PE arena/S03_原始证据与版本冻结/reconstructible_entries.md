# 可重建入口（S03 正式）

获取日期：2026-09-17。integrator：Agent C。decision：提案 / 未验证。  
数据侧官方入口、登录号、文件角色 **听 A**（承接 `_drafts/A/reconstructible_entries.md`）。模型权重/环境重建入口 **听 B**（见文末「模型侧可重建入口」与 `artifact_manifest.yaml`）。

每条写：官方入口、本步已冻的版本/登录号、如何重建、当前缺件。缓存 ≠ 再分发许可。网页动态内容不构成跨版本承诺。未下载 SRA/FASTQ 全库或百兆级新表。未把 `workspace/wangheyi/external` 的 `.pt/.pkl` 复制进 S03。

小快照用路径引用，不整目录复制：`_drafts/A/snapshots/`、`_drafts/B/snapshots/`。

## 0. 通用重建规则

1. 优先论文 Data availability → GEO/SRA/ENA 元数据页 → 作者 GitHub 默认提交短哈希。
2. 已缓存文件用 `可行性审计/原始资料/` + `结果/source_manifest.csv` 的 SHA-256（本步 58/58 核验通过）；不要把缓存复制成新发布包。
3. 处理表必须写 `derived_from` 原生实验；预测列不得充当缺失测量。
4. 权重、mean-std、轨道文件交叉引用模型侧，不在本步「完成」。

## P0

### SF.HERGER2025（P0.1）

- 论文：Herger et al., Cell Genomics 2025。
- 测序：ENA [PRJEB85691](https://www.ebi.ac.uk/ena/browser/view/PRJEB85691)（ERP169064）。本步 XML：PUBLIC，first_public 2025-02-11，标题 HAP1_PE_PoC_Screens。
- processed：Zenodo `10.5281/zenodo.14843845`（本步 API 超时，**文件未取**）。
- 代码：`FrancisCrickInstitute/PooledPEScreen` HEAD `ba3d23d`（2026-09-17）；软件许可 MIT。数据条款仍是 ENA/Zenodo，不是 MIT 再分发。
- 重建：从 ENA 拉 run 表（不要整库 FASTQ）+ Zenodo processed + 仓库 README 把 surrogate / 功能分数拆开。
- 硬限制：HAP1 ≠ 原代 T。筛选 ≠ B2。

### SF.PE7.YAN2024（P0.2 + P1.3）

- 原代 T：GEO GSE255003 = BioProject PRJNA1073019。ENA：Primary human T cells PE7 or PEmax mRNA + synthetic pegRNAs；Related to GSE253424。
- HSPC：PRJNA1071146，Boston Children's，PE7 RNA delivery in CD34+ HSPCs。
- 其他 HTS（**已映射身份**）：GSE253424 = PRJNA1065772。K562 La KO vs parental **small RNA-seq** + PE7 vs PEmax vs mutant **mRNA-seq**。**不是 pegRNA HT 效率库。**
- 重建：GEO Series matrix / supplementary（本步未下载）+ 分清三个子实验。DeepPrime7 仓库不是本数据。

### SF.CFTR.SOUSA2024（P0.3）

- SRA PRJNA1055086。ENA 标题：Systematic optimization of prime editing for efficient functional correction of CFTR F508del in human airway epithelial cells（Broad）。
- 重建：论文 Source Data 把 DNA 编辑与功能纠正分列；OptiPrime 对同一登录号的再分析走 derived（R023），不另开 family。

### SF.UTPE.VU2026（P0.4）

- SRA PRJNA1308257。ENA：ultra-efficient prime editing (UtPE) in tomato。
- 重建：作者 source XLSX（未取）+ 愈伤 vs T0 植株分母分开。不能外推水稻/小麦。

### SF.FERREIRA2022.MMR（P0.5）

- ENA PRJEB47501 / ERP131776。标题：Prime editing efficiency and fidelity are enhanced in the absence of mismatch repair。
- 重建：ENA processed / 论文 Source Data。与 Chen 2021 对照，禁止合并成一个 MMR 文库。

### SF.LARGEDEL.2024（P0.6）

- SRA PRJNA1055687。ENA 摘要含 CRISPR large deletions including **BE and PE**；primary T 与 H9 hESC。
- 重建：先按方法/样本元数据抽出 **PE 条件**，Cas9/BE 排除出 PE 真值。长读长表未取。效率头不得补造大缺失。

## P1

### PRIDICT2.0 reporter–内源（P1.1）

- 缓存：`pridict2_supplement.xlsx` sheet 7（A.CACHE.026，哈希已核）。
- 测序：PRJNA1025026（HEK293T, K562, HepG2, mouse hepatocytes；子库→run **未映射**）。
- 代码仓：`uzh-dqbm-cmi/PRIDICT2` HEAD `c133c35`。
- 重建：以 sheet 7 的 `pegRNA_sequence` / `original_target` 为配对键，对照 PRJNA1025026；预测列移出真值。完整性未认证。

### PRIDICT2.0 TRIP LUT（P1.2）

- 缓存 sheet 12 有 `barcode, chromosome, position`，**不是**已认证的完整实际整合查找表。
- 重建路径（提案）：作者 TRIP 表 + 整合实验原始坐标，区分「源基因组坐标」与「实际整合位置」。缺完整 LUT 时暂停位置/染色质转换。

### PE7 GSE253424（P1.3）

见上。身份已冻，文件未取。

### DeepPrime 双 BioProject（P1.4）

- PRJNA868581：integrated sequence HT library screening（标题级）。
- PRJNA906920：paper-level 335017 pairs / DeepPrime and DeepPrime-FT（标题级）。
- 处理表：yumin-c/DeepPrime `b97a1b7` 的 Feat8 + 两个 Small（缓存已核，**未复制 Feat8**）。
- hkimlab/DeepPrime live HEAD `9927238` ≠ 缓存 HTML 日期。
- 重建：STAR Methods 与 Data availability 对照后再标 ClinVar vs Small vs FineTune；**未完成前不得声称 FineTune 已覆盖。**

### Easy-Prime GSM 拆分（P1.5）

- GEO GSE175955 = PRJNA734350：Easy-Prime vs PrimeDesign，**四个靶突变**。
- 论文还用了 Anzalone PRJNA565979（derived R003）。
- 设计粒度：`YichaoOU/easy_prime` `e9b9c33` README — rawX 四组件行。快照路径引用：`_drafts/A/snapshots/easyprime_rawX_four_component_rows_2026-09-17.md`。
- 重建：按 GSM 与方法拆「新测 / 复分析」；rawX 按 `sample_ID` 分组。文件本身未取得。

## 四族已审计缓存（范围不外推）

### SF.PRIDICT2.MATHIS2024

- 缓存入口：supplement + diverse_splits + README/代码/网页快照（A.CACHE.013–029）。
- 官方补表重建：Nature 补充 xlsx 同源 URL（以 source_manifest 的 url 为准）。
- 缺：FASTQ、体内子实验专表、完整 TRIP LUT。

### SF.DEEPPRIME.YU2023

- Feat8 / Small 由 `https://github.com/yumin-c/DeepPrime/blob/b97a1b7...` 重建。
- 缺：SRA 映射、权重。ClinVar 不能当 PRIDICT2 新监督。

### SF.TP53.GOULD2024

- 设计/D16/D3：`samgould2/p53-prime-editing-sensor` `3516f34` raw 文件（与 source_manifest URL 一致者）。
- Nutlin：同仓 `analysis/` MAGeCK 与 `screen_cell_counts/`（**未缓存**）。
- SRA：PRJNA1014453 / SRP459303。
- 三者关系：设计 — 样本计数 — 功能筛选目录。PEGG_score 不进编辑真值。

### SF.MINSEPIE.KOEPPEL2023

- `JulianeWeller/MinsePIE` `e09ae0d`。
- 补充 Data_2 insertion frequencies。无 SRA。
- percIns 只走 `S01.ST.INS`。

## 其余 S02 来源族（官方入口冻结；文件大多 missing）

| source_family | 重建入口 | 本步文件 |
| --- | --- | --- |
| SF.ANZALONE2019 | PRJNA565979；论文 Source Data；小鼠神经元同 BioProject（run 映射 unverified） | 未取 |
| SF.DEEPPE.KIM2021 | 补充表 3–4 + `hkimlab-PE/PE_SupplementaryCode`。**自身 SRA/GEO unknown。禁止用 PRJNA624815 顶替。** PrimeNet 重训不是原版 | 未取 ST3–4 |
| SF.PRIDICT.MATHIS2023 | PRJNA825584 + `uzh-dqbm-cmi/PRIDICT` supplementary_files | 未取（PRIDICT2 缓存不是本族完整包） |
| SF.OPTIPRIME.HSU2026 | 原生 PRJNA1314411；复用 PRJNA735408 / PRJNA1055086 / PRJNA1211588 | 未取 processed。PBS=13 是约束 |
| SF.CIRINCIONE2024 | PRJNA1159206 + ST1–4。预印本「将上传 GEO」不覆盖正式论文。dropout 另表 | 未取 |
| SF.CHEN2021.DETERMINANTS | PRJNA735408 | 未取 |
| SF.NELSON2021.EPEGRNA | PRJNA707486 | 未取 |
| SF.PE6.DOMAN2023 | PRJNA916060；Addgene PE6a–g | 未取 |
| SF.PE8.TAO2026 | PRJNA1369105；supp 1–5；Addgene 257698 | 未取 |
| SF.PRIMEDEL.CHOI2021 | PRJNA692623；`shendurelab/Prime-del` | 未取 |
| SF.PETAG.LIANG2023 | PRJNA811252；**CRA021006 不得合并** | 未取 |
| SF.MCDIARMID2025.PARTS | PRJNA1161643；保留 barcode-normalized 终点 | 未取 |
| SF.PRIMEDESIGN.HSU2021 | 目录=设计；实测 20 变异 PRJNA688137 | 未取 |
| SF.DESIGN.OPEDVAR.LIU2023 | https://bicdb.ncpsb.org.cn/OPED/help/ ；`wenjiegroup/OPED` models.py；GPL-3.0 代码 | 稳定导出 unknown |
| SF.DESIGN.NYGENOME | https://primeedit.nygenome.org/ 冻结下载日、ClinVar 版本、PAM/PBS/RTT | 动态网页，无文件 |
| SF.DESIGN.CLINVAR.CATALOG | NCBI ClinVar VCF + identifiers 文档。PRIDICT 曾用 2019-12 快照 | 本步 identifiers 页超时，无 VCF |
| SF.PE_DB.UNVERIFIED | unknown | 待核实 |
| SF.ADJACENT.BEDATAHIVE | https://be-datahive.com/documentation.html ；Apache 2.0 **文档**；GET `/studies` `/efficiency` `/bystander` | JSON 未拉；分页未核 |
| SF.ADJACENT.CHANGESEQ | 论文 Data availability（本轮未抄录全部登录号） | 未取 |

## Git 短哈希钉（2026-09-17，非缓存承诺）

见 `_drafts/A/snapshots/github_head_commits_2026-09-17.json`：

| 仓库 | short |
| --- | --- |
| hkimlab/DeepPrime | 9927238 |
| yumin-c/DeepPrime | b97a1b7（与 Feat8 缓存 URL 一致） |
| uzh-dqbm-cmi/PRIDICT2 | c133c35 |
| JulianeWeller/MinsePIE | e09ae0d |
| samgould2/p53-prime-editing-sensor | 3516f34 |
| YichaoOU/easy_prime | e9b9c33 |
| bm2-lab/PrimeNet | 820e0db |
| FrancisCrickInstitute/PooledPEScreen | ba3d23d |

## PrimeNet 处理表

`_drafts/A/snapshots/primenet_processed_table_schema_2026-09-17.md`。从 `bm2-lab/PrimeNet` `data/` 取 `dataset.csv` 与 8:1:1 分割；列含 Validly_Edited / Unedited / Erroneously_Edited 与二值表观。lineage 必须回到 DeepPE/PRIDICT/DeepPrime。本步未复制该表。

## 哈希核验快照

`_drafts/A/snapshots/hash_verify_2026-09-17.json`：n_manifest=58，n_hash_ok=58，n_missing=0，n_mismatch=0。Feat8 未复制进 S03。

## 模型侧可重建入口（听 B；本步未拉大包）

个人克隆路径只作只读探查记录，**不是**冻结仓。完整方法缺口见 `_drafts/B/model_missing_items.md` 与正式 `artifact_manifest.yaml`。

| 变体 | 重建入口（宣布，未在本步下载） | 正式 acquisition_status |
|---|---|---|
| DeepPrime.GuideRNA_existing | hkimlab/DeepPrime release v.1.1.0；genet-models DeepPrime_base；缓存 `genet_PrimeEditor.py`（哈希已复算） | 个人克隆 keys-only = `personal_clone_inspected_not_frozen`；PE Arena 脚本 = `pe_arena_feasibility_cache` |
| DeepPrime FT / Off | 同个人克隆 `DP_variant_*` / `DeepPrime_off` | `personal_clone_inspected_not_frozen`；未逐成员装载 |
| PRIDICT.v1 | `uzh-dqbm-cmi/PRIDICT`；本地 statedict 在个人克隆 | 个人克隆 inspected_not_frozen；PE Arena 无 v1 推理 py 缓存 |
| PRIDICT2 | A 钉 `uzh-dqbm-cmi/PRIDICT2` `c133c35`；B 另记 `pinellolab/pridict2` 同一 SHA（并置，见 README 未决项） | 缓存脚本 pe_arena_feasibility_cache；pkl 个人克隆 inspected_not_frozen |
| DeepPE 三子模型 | `https://github.com/hyungbumkim/DeepPE`；禁止 PrimeNet 重训目录冒充 | `reconstructible_not_fetched` / `missing` |
| OptiPrime | 官方 `weights/*`、`graphs/pe_model.rx` | `reconstructible_not_fetched` |
| MinsePIE | v3.0.1 xgboost；ViennaRNA 2.4.18 | 源码 pe_arena_feasibility_cache；权重 reconstructible_not_fetched |
| Easy-Prime / OPED / PrimeDesign | 官方仓宣布文件 | reconstructible_not_fetched / unknown |
| PrimeNet 有/无表观 | GitHub 官方 `.pth`；本地个人克隆 with_epi zip 损坏 | 损坏副本不得冒充已装载 |
| ePRIDICT light/full | `uzh-dqbm-cmi/ePRIDICT` json + 轨道；**禁止为探查下载 624GB** | 轨道 missing；位置模型暂停（A：sheet 12 ≠ LUT） |
| DeepPrime6.candidate | SKKUGE/deepprime6 weights.zip 宣布 sha256 `ad16d3f2…`；Zenodo 10.5281/zenodo.22719979 | reconstructible_not_fetched。live README ≠ 资产已取得 ≠ 原版 DeepPrime |
| DeepPrime7.candidate | yumin-c/DeepPrime7 `deepprime7.pth`+scaler | reconstructible_not_fetched。≠ PE7 数据 |
| TFM | 无公开包 | public_unavailable；研究内 unknown |
| SimpleFixed | S01 规则 | s01_rule_definition |

ViennaRNA / DeepSpCas9 / DeepCas9_Final 分列，哈希证明相同前不得混用。
