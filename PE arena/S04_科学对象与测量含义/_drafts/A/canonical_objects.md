# 规范科学对象（S04 第一层 M02 草案）

- 日期：2026-09-23。Agent A。decision：**提案 / 未验证**。
- 只做 S04。不定稿任务 CO（S05），不写来源×任务资格表（S06），不物化七表，不跑模型，不宣称任务合格或模型可比较。
- 机器可读副本：`canonical_objects.yaml`。样例行与核回账在 `snapshots/`。
- 身份用**关联语义**。禁止把一张扁表当成唯一身份。空值禁止合成同一个全局 ID。
- `construct_id` = 被编辑的靶标构建（含已知侧翼 / 整合信息），**不含** B1 允许变化的 PBS/RTT。
- 可行性审计行数 / 组数是风险约束，不是本步已验收数量。下文「本轮观察」均附缓存路径，可核回。

## 1. 对象类型（S04.1）

| 对象 | 一条记录代表什么 | 本轮四族用法 | 必须避免 |
|---|---|---|---|
| `study_id` / `source_asset_id` | 研究；某一不可变缓存文件 | Mathis 2024、Yu 2023、Gould 2024、Koeppel 2023；资产沿用 S03 `A.CACHE.*` | 新 sheet 不是新研究 |
| `source_family_id` / `library_family_id` | 原生实验来源族 / 文库族 | `SF.PRIDICT2.MATHIS2024` 含 Diverse / TRIP / 内源 / 体内 / 非 PE 对照；ClinVar 文库原生在 `SF.DEEPPRIME.YU2023`，PRIDICT2 侧为 derived R015 | 复用加来源；文库改名当新实验 |
| `sequence_id` / `target_locus_id` | 确定序列；可核实位点 | TP53：`gene=TP53`、`chr17`（装配见坐标文）；Diverse：99 nt 窗口序列 ≠ 基因组位点；MinsePIE：插入序列 ≠ 位点 | 短序列 hash 当位点；空位点并成一个 ID |
| `construct_id` | 实际被测靶标构建 | TP53：`(WT_sensor, CorrectEdit_sensor)`；Diverse 保守规则：完整 `(wide_initial_target, wide_mutated_target)`；TRIP：实际整合未知 → 来源内临时 ID | 把 PBS/RTT 打进 construct；sensor 基因组坐标冒充整合位置 |
| `target_edit_id` | 期望最终等位 | TP53：`HGVSp`+等位；Diverse：`OriginalAllele`/`EditedAllele`+Correction_Type；DeepPrime：由 WT74 与 Edit_* 描述，Edited74 含 `x` 掩码 | 最终变异相同就合并物理设计 |
| `design_id` | 实际 guide / 联合组件 | 角色化子表：spacer、PBS、RTT、ngRNA（本轮四族实测无 ngRNA 列）；barcode 是 Diverse 行主键 | 按字符串排序丢掉角色 |
| `context_id` | 细胞 / 编辑器 / 递送 / 采样 / 选择 | HEK293T vs K562 vs A549 vs HAP1 vs HAP1dMLH1；D16 未加 Nutlin ≠ Nutlin 筛选；MinsePIE `cell_line=rc` **不是**细胞系 | 同名细胞直接等同；HAP1=原代 T |
| `biosample_id` / `replicate_id` | 可追溯培养 / 转染单位 | TP53 D16 R1/R2/R3；MinsePIE percIns_R1/R2/R3 | 用行号或 reads 数制造生物学重复 |
| `measurement_id` | 一次测量事件 | 混池文库一次测序；D16 每重复一份 unfiltered | 重跑分析当新实验 |
| `observation_id` | 某设计 × 终点 × 处理版本 | 同一 D16 测量的 unfiltered 与 backsub 是不同 observation，共享 measurement，`derived_from` | backsub 当新湿实验 |

第三层 `candidate_id` / `decision_unit_id` **本步不生成、不定稿**。仅记录：保守完整窗口下 Diverse 不能按名称组 B1；TP53 同一 sensor 产物上存在多设计，是否批准 B1 留给 S05–S09。

## 2. 四族已取得材料 → 对象覆盖

四族只使用可行性审计缓存中**已取得**的全部文件角色（表头 + 分层样例 + 可机器核对规则），不把 Feat8 28 万行物化进 S04。

### 2.1 `SF.PRIDICT2.MATHIS2024`

| 材料 | S02 | 对象层 | 本轮处理 |
|---|---|---|---|
| 补表 sheet 2 Diverse | `LIB.PRIDICT2.DIVERSE` / `SE.DIVERSE_HEK293T_K562_BACKGROUNDS` | 每 barcode 一条 design；物理 reporter 构建 ≠ 训练窗口 | 测量合同 `EC.PRIDICT2.DIVERSE.library_precise_edit.v0` |
| `pridict2_diverse_splits.xlsx` | 同文库 split 元数据 | 与 sheet2 按 barcode 一对一；spacer/PBS/RTT 一致，`wide_initial_target` 列是**另一语境** | 不是新实验。训练视图挂 `wide_initial_train` |
| sheet 7 reporter–内源 | `LIB.PRIDICT2.ENDOGENOUS` / `SE.REPORTER_ENDOGENOUS_PAIRING` | 同 pegRNA × 三细胞 ×（内源, reporter） | 预测列不得填测量 |
| sheet 12 TRIP | `LIB.PRIDICT2.TRIP` / `SE.TRIP_K562_ACTUAL_INTEGRATION` | barcode+chr+pos；PE/ABE/BE/Cas9 效率 + ENCODE 窗均值 | **未认证**完整整合 LUT；位置/染色质转换暂停 |
| sheet 8 | `LIB.PRIDICT2.TABLE8_NONPE` | ABE8e / BE4max / Cas9 | 排除 PE 真值 |
| sheet 1,3–6,9–11 | 特征词典 / oligo / ENCODE 目录 | 设计或元数据 | 不是 PE 观测 |
| 体内/原代专表 | `SE.PRIMARY_OR_IN_VIVO_INSTALL` | 文件未单独缓存 | `endpoint_contract=unknown_missing_files` |
| R015 ClinVar 监督复用 | `LIB.DEEPPRIME.CLINVAR` derived | 不新开 construct | 不能当 PRIDICT2 新监督 / 共同未见 |

独立复算观察（不是基准）：sheet2 29803 行、29767 条完整 99 nt 窗口对、窗口对全部唯一 → 保守完整窗口多候选组观察为 0；11262 个 `Name` 对应多于一个 `wide_initial_target`。barcode 22956 与 splits 内连接：spacer/PBS/RTT 全等，物理 `wide_initial_target` 全不等，且 sheet2 `wide_initial_train` 与 splits `wide_initial_target` 全等。

### 2.2 `SF.DEEPPRIME.YU2023`

| 材料 | S02 | 对象层 |
|---|---|---|
| Feat8 ClinVar 处理表 | `LIB.DEEPPRIME.CLINVAR` / `SE.HT_CLINVAR_LIBRARY` | `No.` 为行主键；WT74 窗口 + PBS/RTT 长度 + 编辑类型标志；`Measured_PE_efficiency` 是处理后终点，无类别计数 |
| Small 293T PE2 Conv | `LIB.DEEPPRIME.SMALL` / `SE.SMALL_HEK293T` | 同研究另一背景，不是新来源族 |
| Small A549 PE2max Opti | `SE.SMALL_A549` | 文件名含 Opti ≠ `SF.OPTIPRIME.HSU2026` |
| FineTune 多条件 | `SE.ADDITIONAL_CELL_EDITOR_CONDITIONS` | run 映射未取得 → 暂停「已覆盖跨细胞/编辑器」 |
| FASTQ | PRJNA868581 / PRJNA906920 | 未下载。不得假装已复现作者定量 |

`construct_id` 提案：在未知整合位置时，用来源内 WT74 窗口（去掩码）作为构建代理，并标明 `integration_locus=unknown`。同一 WT74 上不同 PBS/RTT 是不同 `design_id`、同一 construct 候选。本步不批准 B1 组。

### 2.3 `SF.TP53.GOULD2024`（单基因）

必须分对象，禁止一篇论文一条规则：

| 层 | 文件 | 对象 | 不是什么 |
|---|---|---|---|
| 设计 | `p53_design.csv` | peg_id 设计；`PEGG_score` 为设计分 | 不是编辑真值 |
| D16 未选择计数 | `p53_D16_R{1,2,3}_unfiltered.csv` | 观测：WT / correct / byproduct 计数 | 不是 Nutlin |
| D16 backsub | `*_backsub.csv` | 同一测量的派生标签 | 不是新实验 |
| 质粒对照 | `p53_plasmid_unfiltered.csv` | 文库组成，不是细胞编辑效率 | 不可当 B2 |
| D3 per-read | `p53_D3_*.csv` | 格式已查看，**未重定量** | 不可当效率表 |
| sensor–内源对照 | `p53_sensor_endogenous.csv` | 8 个变异名，**无 peg_id** | 不能当成 8 条完整设计 |
| Nutlin | 未缓存 | `SE.TP53_NUTLIN3_SELECTION` | `unknown_missing_files`；不得用 PEGG_score 或 D16 `corr_perc` 填 |

`construct_id` 提案：`(WT_sensor, CorrectEdit_sensor)`，不含 PBS/RTT。本轮观察：28219 条设计、3850 个该键、其中 3740 个键对应多个设计。这只说明「同产物多 pegRNA」在表内存在，**不是**已批准 B1。基因只有 TP53，无全基因组代表性。

### 2.4 `SF.MINSEPIE.KOEPPEL2023`

| 材料 | 对象 | 终点 |
|---|---|---|
| `minsepie_sequences.tsv` | 插入序列设计（name, set, insert_sequence） | 无测量 |
| `minsepie_guides.xlsx` ST5/ST6 | 基因片段 / 四位点 pegRNA（spacer, scaffold, HA, PBS） | 无测量 |
| `minsepie_results.tsv` | name × experiment × cell_line × target 的 `percIns` | 相对插入丰度 ≠ B2 |
| `minsepie_screendata.csv` | 主筛视图（四靶点 + HA/PBS/spacer）；实验更少 | 同终点的另一表，不可与 results 行数相加 |
| `dataprep.py` / `modelling.py` | 方法：`percIns_z` 按 `axis_name` 标签标准化 | 不是测量 |

`construct_id`：基因组靶点（CLYBL/EMX1/FANCF/HEK3 等）上被插入的实际位点构建；插入序列与 PBS 属于 `design_id`（插入内容是候选可变项，对应插入专项而非固定精确产物 B1）。`cell_line=rc` 实为 barnacle 反向互补对照实验名，禁止写成细胞系。

相对丰度 ≠ B2 是硬限制，不是缺下载。无 SRA。不得用预测填 `percIns`。四位点（及 results 中少数命名验证位点）不得外推全基因组 / TwinPE / PASTE。

## 3. 分层样例（真实行；每类含方向 / 编辑类型 / 缺失 / 歧义）

完整字段见 yaml。此处只钉身份关系。

### TP53

| peg_id | 类 | 身份要点 |
|---|---|---|
| `peg_7047` | + / SNV / 有深度合同候选 | `PAM_strand=+`；`PBS_RTT_5to3=rev(RTT)+rev(PBS)`；L257R；WT≠产物 |
| `peg_15299` | − / SNV | `PBS_RTT_5to3=RTT+PBS` |
| `peg_23252` | + / DEL | CorrectEdit_sensor 短于 60 nt |
| `peg_26392` | − / DEL | 同上，负链 |
| `peg_21668` | + / INS | 产物长于 WT sensor |
| `peg_21075` | − / INS | |
| `peg_28396` | + / ONV | 同义/其他；仍是设计对象 |
| `peg_0` | 缺失 / 未测 | D16 R1 `aligned=0`，文件 `corr_perc=0` 且 backsub `WT_perc_backsub=100` → **定义未知**，不是实测零编辑 |
| `peg_4` | 正深度恒等式 | R1 aligned 1698 = 1560+18+120 |

### PRIDICT2 Diverse / 内源 / TRIP

| 键 | 类 | 身份要点 |
|---|---|---|
| barcode `ACGGGCAG` | 1bpReplacement，HEK 非空 | spacer 20 nt 且以 G 起；99 nt 窗口在 `finaloligo` 或其 RC 中 |
| barcode `CTGGGTCA` | Insertion，HEK=0 | 0 可能是低活性或未过阈值；无 reads 分母，不得判实测零细胞 |
| barcode `TCTCTCTG` | HEK 字段空 | 该背景下 **未测**，不是 0 |
| Name `deletion_0` × barcode `ACGCCGCG` / `CCTCCAAA` | **同名不同 reporter** | spacer 相同，RTT 与 `wide_initial_target` 不同；必须拆 `construct_id` |
| sheet7 `pegRNA_shortname=503NM` | reporter–内源配对 | 三细胞各有 endogenous 与 reporter 百分比；另有 PRIDICT/ePRIDICT **预测列** |
| sheet12 barcode `TTGAGGTGTACCGGAG` | TRIP 行 | chr3:5775523 + 四编辑器效率 + ATAC 窗均值；**不能**当源基因组 LUT |
| sheet8 `editor=ABE8e` | 非 PE | 排除 B2 |

### DeepPrime

| No. | 类 | 身份要点 |
|---|---|---|
| 1 | DEL，Fold=Test | Edited74 含 `x` 掩码；`Measured_PE_efficiency=9.89...` 无类别计数 |
| 153316 | INS，效率 0 | 处理后表的 0；无深度，不能当实测零编辑 |
| Small 293T `No.=7` / A549 `No.=4` | 同研究跨细胞 | schema 同 Feat8；A549 文件名 Opti ≠ OptiPrime 研究 |

### MinsePIE

| name × experiment | 类 | 身份要点 |
|---|---|---|
| `Gly4` × `FANCF_293T_PE2_3` | percIns≈重复均值 | HEK293T / FANCF |
| `FANCF_10nt_seqs` × `FANCF_293T_PE2_6` | percIns≠均值 | 本轮观察该实验固定乘数 ≈0.8584499 |
| `Splice_acceptor_U12` × `HEK3_293T_PE2_TREX1` | percIns=0 | 相对丰度 0，仍不是 B2 绝对效率 0 |
| `cell_line=rc` | 歧义名 | 实验 `*rc_293T_barnacle`，不是细胞系 RC |

## 4. 三个必须单独实现的解析案例（无 raw 则 unknown）

规则来自第一层 S04.2 与 S03 快照，**本步没有对应原始行**，禁止编造。

1. **OPED「BED」**：五列；用 `EndLocation` 表示编辑位置、忽略 `StartLocation`；替换示例 `A(/T)` 不同于 PrimeDesign `(A/T)`。无稳定导出 / 无作者可运行示例文件 → 对象行 `unknown`，暂停转换。
2. **ClinVar Variation vs Allele**：VCF ID = Variation ID，`ALLELEID` 另一命名空间；安装 REF→ALT 与修复 ALT→REF 起始基因型不同。无版本化 VCF 冻结 → 实例行 `unknown`。Feat8 是处理后 74 nt 表，不能回填 ClinVar 标识。
3. **Easy-Prime 四组件行**：S03 快照（官方 README，commit e9b9c33）：同一 `sample_ID` 的 sgRNA/PBS/RTT/ngRNA 四行 = **一条**候选。rawX/topX 文件未取得 → 无真实行；四行不得当成四条候选。

## 5. ID 规则（空值与作用域）

- 能核到稳定字段时：`{object}.{source_family}.{native_key}`，例如 `des.SF.TP53.GOULD2024.peg_7047`。
- 关键字段缺失：`tmp.{source_family}.{file_or_sheet}.{row_native_id}`，`global_id` 留空。
- 所有空 `target_locus_id` **不得**哈希成同一个 `LOCUS.UNKNOWN`。
- 关系边（`same_design` / `same_locus` / `same_final_allele` / `remeasurement` / `derived_from` / `same_library` / `near_sequence`）分表保存，不把整图连通分量当作唯一分组。

## 6. 挂接 S01.ST.*（仅提案，不改定稿任务）

| 对象 / 合同 | 可挂提案 | 明确不挂 |
|---|---|---|
| Diverse library 合同 | `S01.ST.B2`、`S01.ST.B3`、`S01.ST.R0` | 保守完整窗口下不挂「已有 B1 多候选组」 |
| sheet7 | `S01.ST.B5`、`S01.ST.B2` | 配对完整性未认证 |
| sheet12 | `S01.ST.B5` 仅作「有 barcode+坐标」线索 | 位置/染色质真值暂停 |
| ClinVar Feat8 | `S01.ST.B2`、`S01.ST.R0` | 不得挂「PRIDICT2 共同未见」 |
| Small 293T/A549 | `S01.ST.B3`、`S01.ST.B2` | FineTune 未映射，不写已覆盖 |
| TP53 设计 + D16 | `S01.ST.B1`（仅「同产物多设计存在」线索）、`S01.ST.B2` | 单基因；Nutlin 不挂到 B2 |
| Nutlin / P0 功能 | `S01.ST.FUNC` / `SCREEN` | 文件缺失则合同 unknown |
| MinsePIE percIns | `S01.ST.INS.relative_insertion_abundance` | **不挂 B2** |

## 7. 证据等级

对象字段分别标记 `source_explicit` / `reconstructed` / `inferred` / `unknown` / `ambiguous`。猜测不得算新信息。不能恢复则保留原生语义并限制用途。
