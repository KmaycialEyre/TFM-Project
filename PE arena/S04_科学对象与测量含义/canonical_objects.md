# 规范科学对象（S04 正式）

- 日期：2026-09-23。Agent C 收束。科学身份听 A。`candidate_id`／`decision_unit_id` 听 B 第三层。
- decision：**提案 / 未验证**。不定稿任务 CO，不写资格表，不物化七表。
- 机器可读：`canonical_objects.yaml`。样例行与核回账路径引用 `_drafts/A/snapshots/`。
- 身份用**关联语义**。禁止把一张扁表当成唯一身份。空值禁止合成同一个全局 ID。
- `construct_id` = 被编辑的靶标构建（含已知侧翼 / 整合信息），**不含** B1 允许变化的 PBS/RTT（听 A）。
- 可行性审计行数 / 组数是风险约束，不是本步已验收数量。下文「本轮观察」均附缓存路径，可核回，**禁止写成已验收 N**。

## 1. 对象类型（S04.1）

| 对象 | 一条记录代表什么 | 本轮四族用法 | 必须避免 | 权威 |
|---|---|---|---|---|
| `study_id` / `source_asset_id` | 研究；某一不可变缓存文件 | Mathis 2024、Yu 2023、Gould 2024、Koeppel 2023；资产沿用 S03 `A.CACHE.*` | 新 sheet 不是新研究 | A |
| `source_family_id` / `library_family_id` | 原生实验来源族 / 文库族 | `SF.PRIDICT2.MATHIS2024` 含 Diverse / TRIP / 内源 / 体内 / 非 PE 对照；ClinVar 文库原生在 `SF.DEEPPRIME.YU2023`，PRIDICT2 侧为 derived R015 | 复用加来源；文库改名当新实验 | A |
| `sequence_id` / `target_locus_id` | 确定序列；可核实位点 | TP53：`gene=TP53`、`chr17`（装配见坐标文）；Diverse：99 nt 窗口序列 ≠ 基因组位点；MinsePIE：插入序列 ≠ 位点 | 短序列 hash 当位点；空位点并成一个 ID | A |
| `construct_id` | 实际被测靶标构建 | TP53：`(WT_sensor, CorrectEdit_sensor)`；Diverse 保守规则：完整 `(wide_initial_target, wide_mutated_target)`；TRIP：实际整合未知 → 来源内临时 ID | 把 PBS/RTT 打进 construct；sensor 基因组坐标冒充整合位置 | A |
| `target_edit_id` | 期望最终等位 | TP53：`HGVSp`+等位；Diverse：`OriginalAllele`/`EditedAllele`+Correction_Type；DeepPrime：由 WT74 与 Edit_* 描述，Edited74 含 `x` 掩码 | 最终变异相同就合并物理设计 | A |
| `design_id` | 实际 guide / 联合组件 | 角色化子表：spacer、PBS、RTT、ngRNA（本轮四族实测无 ngRNA 列）；barcode 是 Diverse 行主键 | 按字符串排序丢掉角色 | A |
| `context_id` | 细胞 / 编辑器 / 递送 / 采样 / 选择 | HEK293T vs K562 vs A549 vs HAP1 vs HAP1dMLH1；D16 未加 Nutlin ≠ Nutlin 筛选；MinsePIE `cell_line=rc` **不是**细胞系 | 同名细胞直接等同；HAP1=原代 T | A |
| `biosample_id` / `replicate_id` | 可追溯培养 / 转染单位 | TP53 D16 R1/R2/R3；MinsePIE percIns_R1/R2/R3 | 用行号或 reads 数制造生物学重复 | A |
| `measurement_id` | 一次测量事件 | 混池文库一次测序；D16 每重复一份 unfiltered | 重跑分析当新实验 | A |
| `observation_id` | 某设计 × 终点 × 处理版本 | 同一 D16 测量的 unfiltered 与 backsub 是不同 observation，共享 measurement，`derived_from` | backsub 当新湿实验 | A |
| `candidate_id` | 决策组内独特实际设计 | 见 `evaluation_units.md`。Easy-Prime 四组件行 ≠ 四个候选 | 按张量去重删候选 | B 第三层 |
| `decision_unit_id` | 目标产物 × 实际构建 × 完整背景 × 测量合同 | Diverse 保守完整窗口下本轮观察 0 个多候选组 | 按 `Name`／`group` 组池 | B 第三层 |

第三层 `candidate_id` / `decision_unit_id` **本步不生成实例、不定稿任务**。仅记录：保守完整窗口下 Diverse 不能按名称组 B1；TP53 同一 sensor 产物上存在多设计，是否批准 B1 留给 S05–S09。

## 2. 四族已取得材料 → 对象覆盖

四族只使用可行性审计缓存中**已取得**的全部文件角色（表头 + 分层样例 + 可机器核对规则），不把 Feat8 28 万行物化进 S04。

### 2.1 `SF.PRIDICT2.MATHIS2024`

| 材料 | S02 | 对象层 | 本轮处理 |
|---|---|---|---|
| 补表 sheet 2 Diverse | `LIB.PRIDICT2.DIVERSE` / `SE.DIVERSE_HEK293T_K562_BACKGROUNDS` | 每 barcode 一条 design；物理 reporter 构建 ≠ 训练窗口 | `EC.PRIDICT2.DIVERSE.library_precise_edit.v0` |
| `pridict2_diverse_splits.xlsx` | 同文库 split 元数据 | 与 sheet2 按 barcode 一对一；spacer/PBS/RTT 一致，`wide_initial_target` 列是**另一语境** | 不是新实验。训练视图挂 `wide_initial_train` |
| sheet 7 reporter–内源 | `LIB.PRIDICT2.ENDOGENOUS` / `SE.REPORTER_ENDOGENOUS_PAIRING` | 同 pegRNA × 三细胞 ×（内源, reporter） | 预测列不得填测量 |
| sheet 12 TRIP | `LIB.PRIDICT2.TRIP` / `SE.TRIP_K562_ACTUAL_INTEGRATION` | barcode+chr+pos；PE/ABE/BE/Cas9 效率 + ENCODE 窗均值 | **未认证**完整整合 LUT；位置/染色质转换暂停 |
| sheet 8 | `LIB.PRIDICT2.TABLE8_NONPE` | ABE8e / BE4max / Cas9 | 排除 PE 真值 |
| sheet 1,3–6,9–11 | 特征词典 / oligo / ENCODE 目录 | 设计或元数据 | 不是 PE 观测 |
| 体内/原代专表 | `SE.PRIMARY_OR_IN_VIVO_INSTALL` | 文件未单独缓存 | `endpoint_contract=unknown_missing_files` |
| R015 ClinVar 监督复用 | `LIB.DEEPPRIME.CLINVAR` derived | 不新开 construct | 不能当 PRIDICT2 新监督 / 共同未见 |

独立复算观察（**不是基准**）：sheet2 29803 行、29767 条完整 99 nt 窗口对、窗口对全部唯一 → 保守完整窗口多候选组观察为 0；11262 个 `Name` 对应多于一个 `wide_initial_target`。barcode 22956 与 splits 内连接：spacer/PBS/RTT 全等，物理 `wide_initial_target` 全不等，且 sheet2 `wide_initial_train` 与 splits `wide_initial_target` 全等。

R0 尚未跑官方函数：发布权重拟合物理窗还是 train 窗 = **unknown**。两列分存，不得挑相关更高者。

### 2.2 `SF.DEEPPRIME.YU2023`

| 材料 | S02 | 对象层 |
|---|---|---|
| Feat8 ClinVar 处理表 | `LIB.DEEPPRIME.CLINVAR` / `SE.HT_CLINVAR_LIBRARY` | `No.` 为行主键；WT74 窗口 + PBS/RTT 长度 + 编辑类型标志；`Measured_PE_efficiency` 是处理后终点，无类别计数 |
| Small 293T PE2 Conv | `LIB.DEEPPRIME.SMALL` / `SE.SMALL_HEK293T` | 同研究另一背景，不是新来源族 |
| Small A549 PE2max Opti | `SE.SMALL_A549` | 文件名含 Opti ≠ `SF.OPTIPRIME.HSU2026` |
| FineTune 多条件 | `SE.ADDITIONAL_CELL_EDITOR_CONDITIONS` | run 映射未取得 → 暂停「已覆盖跨细胞/编辑器」 |
| FASTQ | PRJNA868581 / PRJNA906920 | 未下载。不得假装已复现作者定量 |

`construct_id` 提案：在未知整合位置时，用来源内 WT74 窗口（去掩码）作为构建代理，并标明 `integration_locus=unknown`。同一 WT74 上不同 PBS/RTT 是不同 `design_id`、同一 construct 候选。本步不批准 B1 组。Feat8 效率 0 = `AMB.DP.ZERO`，不是 D16 零对齐。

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

DeepPrime 兼容 74 nt 产物本步**未恢复**。模型入口对该来源保持 `required_missing`。禁止 hg38 补侧翼。

### 2.4 `SF.MINSEPIE.KOEPPEL2023`

| 材料 | 对象 | 终点 |
|---|---|---|
| `minsepie_sequences.tsv` | 插入序列设计（name, set, insert_sequence） | 无测量 |
| `minsepie_guides.xlsx` ST5/ST6 | 基因片段 / 四位点 pegRNA（spacer, scaffold, HA, PBS） | 无测量 |
| `minsepie_results.tsv` | name × experiment × cell_line × target 的 `percIns` | 相对插入丰度 ≠ B2 |
| `minsepie_screendata.csv` | 主筛视图（四靶点 + HA/PBS/spacer）；实验更少 | 同终点的另一表，不可与 results 行数相加 |
| `dataprep.py` / `modelling.py` | 方法：`percIns_z` 按 `axis_name` 标签标准化 | 不是测量 |

`construct_id`：基因组靶点（CLYBL/EMX1/FANCF/HEK3 等）上被插入的实际位点构建；插入序列与 PBS 属于 `design_id`。`cell_line=rc` 实为 barnacle 反向互补对照实验名，禁止写成细胞系。相对丰度 ≠ B2 是硬限制，不是缺下载。

## 3. 分层样例

完整字段见 yaml 与 `_drafts/A/snapshots/`。身份要点：

- TP53：`peg_7047`（+ SNV）、`peg_15299`（− SNV）、`peg_23252`（+ DEL）、`peg_26392`（− DEL）、`peg_21668`（+ INS）、`peg_21075`（− INS）、`peg_28396`（+ ONV）、`peg_0`（零对齐 → **定义未知**，不是实测零）、`peg_4`（R1 aligned 1698 = 1560+18+120）。
- PRIDICT2：barcode `ACGGGCAG`（HEK 非空）；`CTGGGTCA`（HEK=0，无 reads 分母，不得判实测零细胞）；`TCTCTCTG`（HEK 空 = **未测**）；`deletion_0` × `ACGCCGCG`／`CCTCCAAA`（同名不同 reporter，必须拆 construct）；sheet7 `503NM`；sheet12 `TTGAGGTGTACCGGAG`（不得当源基因组 LUT）；sheet8 ABE8e 排除 PE 真值。
- DeepPrime：No.1 DEL Fold=Test，Edited74 含 `x`；No.153316 效率 0 = 处理后 0（`AMB.DP.ZERO`）；Small 293T `No.=7`／A549 `No.=4`。
- MinsePIE：`Gly4` × `FANCF_293T_PE2_3`；`FANCF_10nt_seqs` × `FANCF_293T_PE2_6`（percIns≠均值）；`Splice_acceptor_U12` percIns=0 仍不是 B2 零；`cell_line=rc` 不是细胞系。

模型将消费什么、不得看成什么：见 `representative_row_maps.md`（听 B）。

## 4. 三个必须单独实现的解析案例（无 raw 则 unknown）

1. **OPED「BED」**：五列；用 `EndLocation` 表示编辑位置、忽略 `StartLocation`；替换示例 `A(/T)` 不同于 PrimeDesign `(A/T)`。无稳定导出 → `unknown`，暂停转换。绑定 `I.L1.OPED.BED`。
2. **ClinVar Variation vs Allele**：VCF ID = Variation ID，`ALLELEID` 另一命名空间。无版本化 VCF → 实例 `unknown`。Feat8 不能回填 ClinVar 标识。
3. **Easy-Prime 四组件行**：同一 `sample_ID` 的 sgRNA/PBS/RTT/ngRNA 四行 = **一条**候选。rawX 未取得。绑定 `I.L1.EASYPRIME.RAWx`。

## 5. ID 规则

- 能核到稳定字段时：`{object}.{source_family}.{native_key}`，例如 `des.SF.TP53.GOULD2024.peg_7047`。
- 关键字段缺失：`tmp.{source_family}.{file_or_sheet}.{row_native_id}`，`global_id` 留空。
- 所有空 `target_locus_id` **不得**哈希成同一个 `LOCUS.UNKNOWN`。
- 关系边分表保存，不把整图连通分量当作唯一分组。
- `construct_id` 不含 B1 可变 PBS/RTT。`candidate_id`／`decision_unit_id` 由第三层从上述对象生成，本步不物化。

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
