# 冲突与缺件（S03 Agent A）

获取日期：2026-09-17。decision：提案。缺失不得用预测文件填补。硬限制不要写成「下载后消失」。缓存 ≠ 再分发许可。不声称穷尽。

## A. 资产缺件（文件角色已登记）

### A1. 用户点名必须登记的缺件

| 缺件 | 状态 | 交叉引用 | 不得用什么填 |
| --- | --- | --- | --- |
| DeepPE 无自身 SRA/GEO | **仍 unknown**。补充表 3–4 文件也未取得 | 禁止 PRJNA624815 顶替；PrimeNet `DeepPE/` 重训目录不是原测序 | 任何 DeepPrime/PrimeNet 预测或重训标签 |
| TRIP 完整实际整合查找表 | **未取得 / 未认证** | 补表 sheet 12 有 barcode+chr+pos，evidence 至多 reconstructed，**不能当作完整 LUT** | 源基因组坐标、ePRIDICT 轨道均值、模型位置特征 |
| PRJNA1211588 身份 | **已核到原生研究，文件未取** | ENA：In vivo PE rescues AHC in mice；Broad；PUBLIC 2025-07-20；Sousa et al. Cell 2025 ATP1A3。S02 R024 仍是 OptiPrime **derived**。本步不新开 family | 把 OptiPrime 再分析写成新原生 N |
| PE7 GSE 映射 | **身份已冻，矩阵未取** | GSE255003=原代 T；GSE253424=K562 small RNA-seq + PE7 mRNA-seq，related to GSE255003，**≠ pegRNA HT** | 把 GSE253424 当 pegRNA 效率库 |
| 模型权重 | **不在数据侧完成** | S02：weights_announced_not_loaded。DeepPrime/PRIDICT2/OptiPrime/Easy-Prime/PrimeNet/DeepPE 权重与哈希均未装载 | 用「有训练脚本」或 Feat8 冒充权重已冻 |
| 许可 unknown | **大多数数据仍 unknown_redistribution** | 例外线索：PooledPEScreen **代码** MIT；Easy-Prime **代码** MIT；PrimeNet **代码** Apache；OPED **代码** GPL-3.0；BE-dataHIVE **API 文档** Apache 2.0；PrimeDesign 学术 AGPL。ENA/GEO/SRA/Zenodo/NCBI 条目受当时公共库条款约束 | 缓存哈希 ≠ 再分发许可 |

### A2. P0 未取得的提供物

- Herger：Zenodo 14843845 processed（API 超时）；ENA FASTQ（刻意不整库下）；surrogate vs 功能分表。
- PE7：GSE255003 / PRJNA1071146 / GSE253424 处理矩阵；细胞比例 vs 等位基因效率未认证。
- CFTR：PRJNA1055086 counts；功能纠正表。
- UtPE：source XLSX；愈伤 vs T0。
- Ferreira：PRJEB47501 Source Data。
- LargeDel：长读长；PE vs Cas9/BE 拆分。

### A3. P1 未完成项

- Sheet 7 配对键在缓存，**完整性/任务资格未认证**。
- TRIP LUT 见 A1。
- DeepPrime ClinVar vs Small vs FineTune **run 映射未完成**（两个 BioProject 标题已冻 ≠ 映射完成）。
- Easy-Prime GSM 新测 vs Anzalone 复分析未拆；rawX/topX/X/X_p 未取得。

### A4. 已审计四族范围外（缓存有入口、没有原始 reads / 其他子实验）

- PRIDICT2：PRJNA1025026 FASTQ；体内/原代安装专表；ePRIDICT 全轨道文件。
- DeepPrime：SRA；FineTune 全条件表；权重。
- TP53：Nutlin MAGeCK 目录、screen_cell_counts、competition 表；D3 重定量；PRJNA1014453 FASTQ。
- MinsePIE：无 SRA（来源如此，不是下载失败）。

### A5. 其他已登记、本步未取文件

Anzalone；PRIDICT 2023；OptiPrime Lib-MMR/Lib-CV；Cirincione ST1–4；Nelson；PE6/PE8；Prime-del；PE-tag；McDiarmid；PrimeDesign 20 变异；Chen；CRA021006；PE-Db；OPEDVar 稳定导出；NYGenome 批量包；ClinVar 版本化 VCF（identifiers 页超时）；BE-dataHIVE JSON；CHANGE-seq；PrimeNet `dataset.csv`。

### A6. 基础设施未冻快照

分页 API 无一致 JSON 快照。NYGenome/OPEDVar 网页未当文件冻结。ClinVar 无 VCF 日期钉。

## B. 冲突（同名窗口、方向、提供物混淆）

| ID | 冲突 | 证据等级 | 处置（提案） |
| --- | --- | --- | --- |
| C.WINDOW.DIVERSE | 同名 target 窗口可出现在不同物理 reporter / 训练上下文 | conflict / reconstructed | 不按名字合并 B1 组。保守全窗口多候选组 = 0 是硬限制 |
| C.DIRECTION.CLINVAR | Variation ID vs Allele ID；安装 REF→ALT vs 修复 ALT→REF | source_explicit 规则，实例未逐条核 | 禁止数值乱连 ID；方向未核则暂停该行转换 |
| C.DIRECTION.OPED_RT | OPEDVar `RT` 方向与边界；网页 vs DB 字段 | inferred | 未验证前不作效率真值 |
| C.DIRECTION.TP53 | `PBS_RTT_5to3` 标签 vs 实际 5'–3' 约定 | 可行性审计已定向看过，正式 CO 留给 S04 | 本步不恢复 CO；设计分 ≠ 编辑 |
| C.PROV.FEAT8 | Feat8 同时含测量效率与 Tm/MFE/DeepSpCas9 等作者特征 | source_explicit schema | 特征列标 author_feature；不得当第二套实验 |
| C.PROV.SHEET7 | 同一 sheet 含内源/reporter 测量 **和** PRIDICT 预测列 | source_explicit | 预测列移出真值 |
| C.PROV.SHEET12 | TRIP 表混合 PE/ABE/BE/Cas9 + 染色质均值 | source_explicit | 非 PE 编辑器排除；染色质不是整合 LUT |
| C.PROV.TP53 | 设计 / D16 / D3 / Nutlin / PEGG_score 易被当成同一「结果」 | conflict if merged | 四套提供物必须分目录 |
| C.PROV.MINSEPIE | percIns 看起来像插入效率 | source_explicit 终点是相对丰度 | 不得改名为 B2 |
| C.PROV.EASYPRIME | 四行组件 vs 四条候选；topX vs rawX | source_explicit README | 按 sample_ID 分组 |
| C.PROV.SCREENING_HTML | `pe_screening_tree.html` 文件名像 Gould 筛选 | conflict | 实为 josephjinpark 树；Nutlin 仍缺 |
| C.REUSE.CLINVAR | DeepPrime ClinVar 被写成 PRIDICT2 新数据/共同未见 | conflict with S02 R015 | 永久 derived；要独立测试须另找原生 |
| C.REUSE.GSE175955 | Easy-Prime GEO 同时含新测与 Anzalone 复分析 | conflict until GSM split | 派生不增加独立来源 |
| C.REUSE.PRJNA1211588 | S02 写 unverified native；ENA 现指向 Sousa 2025 | reconstructed 身份，derived 角色不变 | 不新开 S03 family |
| C.REUSE.LARGEDEL | 同一 BioProject 名「large deletions」含 Cas9/BE/PE | conflict until split | PE 子集未抽出 = 缺件 |
| C.REUSE.PRIMENET | 处理表/重训目录像新实验 | source_explicit | requant_copy |
| C.NAME.OPTI | Small A549 文件名含 Opti；OptiPrime 是另一研究 | inferred 易混 | 保持 SF.DEEPPRIME vs SF.OPTIPRIME |
| C.CELL.HERGER_PE7 | HAP1 pooled screen vs 原代 T | source_explicit | 禁止写成同一应用覆盖 |
| C.CACHE.LIVE | GitHub HTML 缓存 vs 2026-09-17 HEAD | inferred | 动态页不算提交冻结；Feat8 仍钉在 b97a1b7 |
| C.LICENSE | 代码 MIT/Apache vs 数据 unknown | conflict if equated | 分开写 |

## C. 硬限制（不是缺件）

1. Diverse 保守全窗口 **0** 个多候选组。改窗口必须另写科学定义。
2. MinsePIE 相对丰度 ≠ B2。四位点。
3. DeepPrime ClinVar 不能当 PRIDICT2.0 新监督 / 共同未见。
4. TP53 单基因，无全基因组代表性。
5. OptiPrime PBS=13。
6. Herger = HAP1，不是原代 T。
7. NYGenome 批量入口 PBS 13 / RTT 16 / NGG 是特定设计空间。
8. BE-dataHIVE 旁观比例不能还原共现等位基因；对象是 BE。
9. TwinPE / PASTE / 水稻小麦 / 临床 iPSC：目录缺口，不是「缓存里有可外推文件」。

## D. 证据链中断 → 暂停转换（给创新审计）

- 无完整 TRIP LUT → 暂停 TRIP 位置/染色质真值转换。
- 无 FineTune run 映射 → 暂停「跨细胞/编辑器已覆盖」声明。
- 无 GSM 拆分 → 暂停把 GSE175955 整包当独立原生测量。
- 无 LargeDel PE 拆分 → 暂停 B6 大缺失真值。
- 无 DeepPE SRA 且无 ST3–4 文件 → 最早 HT 面保持 processed-only / unknown 测序包。
- 无 Nutlin 文件 → 暂停 TP53 FUNC/SCREEN 标签。
- 无 Zenodo/ENA processed → 暂停 Herger 分数。
- 权重未装 → 不在数据侧宣布模型可重放完成。
