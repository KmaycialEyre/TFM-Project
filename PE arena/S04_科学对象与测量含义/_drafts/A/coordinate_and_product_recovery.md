# 坐标、方向与产物恢复（S04.2）

- 日期：2026-09-23。Agent A。decision：提案 / 未验证。
- 内部区间一律 **0-based half-open**。原始约定另存。插入用边界位置；空替换序列可表示缺失，不能与未知混淆。
- 可行性审计第 5.2 节（TP53 链方向、74 nt、PRIDICT2 额外 G）只作风险清单。下列为缓存文件**独立核回**。

人工区间运算（只验证区间，不是 PE 全设计）：`ref=ACGTAC`，`[2,2)` 插入 `TT` → `ACTTGTAC`；删除 `[2,4)` → `ACAC`。

## 1. TP53：`PAM_strand` / `PBS_RTT_5to3`（独立核回）

缓存：`可行性审计/原始资料/p53_design.csv`。

**原生列（source_explicit）**

- `chr,start,end`：本轮全部 `chr17`。SNV 行 `start==end`（如 `peg_0` 7578406），按 UCSC 习惯**重建为 1-based closed**；内部转换为 `[start-1, end)`。装配未在表头声明：坐标量级符合 **GRCh37/hg19 TP53**，等级 `reconstructed`，不是 `source_explicit` 装配名。
- `PAM_location`, `PAM_strand` ∈ {`+`,`-`}, `PAM`, `protospacer`, `PBS`, `RTT`, `PBS_RTT_5to3`, `epegRNA_tevopreQ1_full`, `WT_sensor`（恒 60 nt）, `CorrectEdit_sensor`（长度可变）, `distance_to_nick`, `wt_qwc`/`edit_qwc`（常见 `5-55`）。

**方向规则（DEV seed=7 的 24 行选型，再普查）**

在 DEV 上穷尽拼接 / 反向 / 反向互补公式后冻结：

| `PAM_strand` | `PBS_RTT_5to3` | 备注 |
|---|---|---|
| `+` | `rev(RTT)+rev(PBS)` ≡ `rev(PBS+RTT)` | **不是**反向互补 |
| `-` | `RTT+PBS` | 直接 5'→3' 连接 |

独立普查观察（字段级穷尽，不是 CO 总体准确率，不是已验收基准）：

- `+`：14810 / 14810 匹配。
- `-`：13409 / 13409 匹配。
- 正链若按字面 `RTT+PBS` 或 `PBS+RTT`：**0** 匹配。
- `len(PBS)+len(RTT)==len(PBS_RTT_5to3)`：28219 / 28219。
- `PBS_RTT_5to3` 出现在 `epegRNA_tevopreQ1_full` 或其 RC：28219 / 28219。
- `PBS_RTT_5to3` 出现在 `CorrectEdit_sensor` 或其 RC：28219 / 28219。
- `WT_sensor` 出现在 oligo 或其 RC：28219 / 28219。
- **完整 60 nt `CorrectEdit_sensor` 不是 oligo 的连续子串（0 / 28219）**：oligo 含 WT sensor 盒 + pegRNA 延伸（其中已含编辑），不等于整条预期 amplicon 产物。产物身份以 `CorrectEdit_sensor` 列为准（source_explicit），不能从 oligo 直接切出 60 nt 编辑 sensor。

E1 留出概率样本（seed=20260923，16 条，与 DEV `peg_id` 不相交，覆盖 ± × SNV/INS/DEL/ONV）：公式匹配 16 / 16。这只说明该样本通过，**不能**外推「全库所有字段无错」。

**nick 关系（reconstructed，peg_0 人工）**

- `PAM_location=7578396`（+，PAM=`TGG`），`distance_to_nick=13`，变异 7578406。
- SpCas9 nick 约在 PAM 上游 3 bp → 7578393；7578406−7578393=13，与 `distance_to_nick` 一致。支持 1-based 基因组算术，不等于已冻结参考 FASTA。
- spacer 与 PAM 在 + 链上：spacer 占据 PAM 上游 20 nt；PBS 配对 nicked 链；RTT 携带编辑并含同源尾（`homology_overhang`）。

**设计产物 vs 作者预期产物**

- 作者预期 60 nt sensor 产物 = `CorrectEdit_sensor`（source_explicit）。
- 设计延伸产物 = `PBS_RTT_5to3`，已核其落在 `CorrectEdit_sensor` 内。
- 未做：把 hg19 参考切片 + 等位替换重放到 60 nt，再与 `CorrectEdit_sensor` 全表比对（indel 长度变化会使窗口边界非平凡）。在完成前，产物字段用途限制为「作者 sensor 产物」，不能改称「已核基因组最终等位」。

**74 nt 窗口（刻意降级）**

- 审计风险：可用 oligo + 方向恢复 74 nt。本步**独立**尝试：若 60 nt `WT_sensor` 在 oligo/RC 中，取剩余侧翼补到 74。该启发式对 28219 行都能切出 74 mer。
- **这不是 DeepPrime 原生 WT74 定义**，未与 Feat8 窗口中心 / nick 索引对齐，不得写入「已恢复 DeepPrime 输入」。用途：证明 oligo 含足够侧翼；适配器验收另做。
- 99 nt 完整窗口：本步未声称对 TP53 可恢复条数。缺少 99 nt 不得判 PRIDICT2「不支持」（第一层 S04.3：tensor 按实际长度取值）。

**坐标内部化示例（peg_0 SNV）**

- 原始：`chr17:7578406-7578406`（重建 1-based closed）。
- 内部：`chrom=chr17`, `interval=[7578405,7578406)`, `ref=C`, `alt=T`（表：`ref_allele=C`, `mut_allele=T`）。编码链 / sensor 方向与 `PAM_strand=+` 同时保存。

## 2. PRIDICT2 Diverse：物理 reporter ≠ 训练窗口

缓存：`pridict2_supplement.xlsx` sheet 2；`pridict2_diverse_splits.xlsx`。

**独立核回（barcode 内连接 22956 行）**

| 检查 | 观察 |
|---|---|
| spacer / PBS / RTT 一致 | 22956 / 22956 |
| sheet2 `wide_initial_target` == splits 同名列 | **0 / 22956** |
| sheet2 `wide_initial_train` == splits `wide_initial_target` | **22956 / 22956** |
| sheet2 物理窗口 == `wide_initial_train` | **0 / 29803** |
| 完整 99 nt WT 窗口落在 `finaloligo` 或其 RC | 29767 / 29767 完整行 |
| spacer 长度 | 完整行全为 20 nt 且以 G 起 |

因此：splits 表的 `wide_initial_target` 与正式补表**同名不同语境**——它对应正式表的 `wide_initial_train`。禁止按列名合并。物理 reporter 分析用 `wide_initial_target` / `wide_mutated_target` / `finaloligo`；R0 训练视图用 `wide_initial_train` / `wide_mutated_train`。

**spacer 额外 G（source_explicit + reconstructed 语义）**

- 列值为 20 nt。字面要求 19 nt 会拒绝全部完整记录。
- GenET 缓存 `genet_PrimeEditor.py`：`seq_MFE4 = 'G' + self.spacer[1:]`。保留 20 nt 原生 spacer 与「额外 G + 19 nt 结合」特征规则。不得把 `spacer_len` 改成 19 后直接当输入通过。

**同名窗口 / 不同 reporter（必须拆 construct）**

压力例 `Name=deletion_0`：

| barcode | spacer | RTT | `wide_initial_target` 前 8 nt |
|---|---|---|---|
| ACGCCGCG | GAGTGGGTAATCCTACTTAT | AAAATA | GGCGTTTA |
| CCTCCAAA | 同左 | ATGTGGGAAAATA | GGAGGTTA |

同 `Name`、同 spacer、不同 RTT 与侧翼。保守规则「完整 WT/产物窗口对相同」下，本轮观察 29767 个完整窗口对全部唯一 → 多候选组观察为 0。这是硬限制候选，不是缺下载。放宽 barcode/侧翼前必须另写科学定义。`Name` 或作者 `group` 不能替代固定构建合同。

**位置字段**

- sheet2：`protospacerlocation_only_initial`, `PBSlocation`, `RT_initial_location`, `RT_mutated_location`, `deepeditposition*` —— 相对 wide 窗口的索引，0/1 基准未在表头声明 → `ambiguous`，导出标量前要按来源 notebook 冻结，不能直接当基因组坐标。
- sheet7：`chromosome, position, genome_version=hg38`（样例 chr21:14762784）——内源位点 source_explicit；reporter 仍是报告体系。
- sheet12：`barcode, chromosome, position` + 染色质窗均值。S03：不能认证为相对**源基因组**的完整实际整合 LUT。本步同意暂停 TRIP 位置转换。`position` 的 0/1 基准未声明。

## 3. DeepPrime 74 nt 与掩码产物

- `WT74_On` 本轮观察 ClinVar/Small 全部长度 74。内部：`[0,74)` 窗口坐标。
- `Edited74_On` 用 `x` 掩码非编辑上下文；这是模型输入约定，**不是**完整作者预期等位序列。产物恢复：保留掩码串为 `author_masked_edited74`；完整产物 `unknown`（无未掩码 edited 列，无 FASTQ）。
- `Edit_pos` / `Edit_len` / `RHA_len`：相对该 74 窗。0/1 基准未在 CSV 声明 → 与 `distance_to_nick` 不得按列名合并。
- `RT-PBS` 列名：`RT-PBS_right4`, `RT-PBSlen`。`PBSlen+RTlen==RT-PBSlen` 在 Feat8 与两个 Small 上本轮观察全表成立。书写方向是 RT 然后 PBS（与 Gould `PBS_RTT_5to3` 不同）。禁止只按名称交换拼接顺序。
- 无原始 reads：不得宣称已复现作者定量窗口。

## 4. MinsePIE

- 插入物：`insert_sequence` / `insertion`，5'→3' 源列（source_explicit）。
- 靶点：`target` 为位点短名，不是基因组区间。ST6 提供 spacer / HA / PBS / scaffold。
- 产物：目标位点上的插入等位；分母是混池相对丰度，不是扩增子精确编辑窗口。
- `cell_line=rc`：实验名含 `rc_293T_barnacle`，解释为对照方向而非细胞系（`ambiguous` 若只看列名；结合 experiment 后 `reconstructed`）。

## 5. 未取得 raw 的三个解析器（只写规则，不编行）

### OPED BED

官方帮助：五列；`EndLocation` = 编辑位置，忽略 `StartLocation`；不能交给通用 BED 区间解析器（通用 BED 会把 start/end 当区间并可能 0/1 转换）。替换语法 `A(/T)` ≠ PrimeDesign `(A/T)`。帮助文字与示例有表述差异 → 先用作者可运行示例钉版本。本步无 raw 文件：`parse_status=unknown_missing_files`。

内部化（待有行时）：保存完整来源行与装配；编辑点：若 `EndLocation` 为 1-based closed point，内部 `[EndLocation-1, EndLocation)`；**禁止**对 `StartLocation` 做 BED 减法「补丁」。

### ClinVar Variation vs Allele

- VCF `ID` = Variation ID；`INFO/ALLELEID` 另一命名空间。禁止数值乱连。
- 安装 REF→ALT vs 修复 ALT→REF：起始基因型不同，分别建 `input_allele` 与 `product_allele`。
- 多等位拆分保留原关系。indel 去 VCF 锚定碱基只作用于变异表示，不删除实际 target 序列。
- 无版本化 VCF：实例 `unknown`。Feat8 不回填 Variation ID。

### Easy-Prime 四组件行

S03 `_drafts/A/snapshots/easyprime_rawX_four_component_rows_2026-09-17.md`（官方 README）：前五列 sample_ID/chr/pos/ref/alt；随后 type, seq, chr, start, end, strand，type ∈ {sgRNA, PBS, RTT, ngRNA}。同一 `sample_ID` 四行 = 一条候选。存在重复染色体字段，按位置与原生 schema 解析，不能让 CSV 自动改名后的第二个 `chr` 覆盖变异坐标。文件未取：无真实行。

## 6. 仍不能恢复 / 刻意降级

| 主张 | 处置 |
|---|---|
| 已复现作者 FASTQ 定量 | 否。未下载 SRA |
| TP53 74 nt = DeepPrime WT74 | 否。仅 oligo 侧翼启发式 |
| Diverse 按 Name 组 B1 | 否。同名可不同 reporter |
| TRIP chr/pos = 完整整合 LUT | 否。暂停 |
| Edited74 掩码 = 完整产物 | 否 |
| MinsePIE 插入坐标已基因组定位 | 否。仅位点短名 |
| OPED/ClinVar/Easy-Prime 实例行 | unknown，不编行 |
