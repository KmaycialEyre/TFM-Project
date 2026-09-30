# 跨任务／跨来源真实样例（S05-A）

- 日期：2026-09-23。decision：**提案 / 未验证**。
- 目的：用 S04 已核回的文件、键和 `EC.*` 验收合同，而不是只画概念框。
- 样例 JSON：`_drafts/A/snapshots/`。普查计数不是已验收 N。不宣称 `task_eligible`。

---

## 例 1｜一个来源服务多个任务：TP53 D16 同一 `observation_id`

**来源族** `SF.TP53.GOULD2024` ／ 文库 `LIB.TP53.SENSOR_D16`。

| 项 | 值 |
|---|---|
| 设计文件 | `可行性审计/原始资料/p53_design.csv` |
| 测量文件 | `可行性审计/原始资料/p53_D16_R1_unfiltered.csv` |
| 设计键 | `peg_id=peg_2` |
| `design_id` | `des.SF.TP53.GOULD2024.peg_2` |
| `construct_id` | `(WT_sensor, CorrectEdit_sensor)` = `GTCACAGCA…AGATAG` 对；S04 批准 construct **不含** PBS／RTT |
| `context_id` | `ctx.A549.D16.no_nutlin` |
| `endpoint_contract_id` | `EC.TP53.D16.unfiltered_counts.v0` |
| `measurement_id` | `meas.TP53.D16.R1` |
| **`observation_id`** | **`obs.TP53.D16.R1.unfiltered.peg_2`** |
| 原生计数（S04 代表行） | aligned=1431，WT=1216，correct=23，byproduct=192，`corr_perc=1.607268`；恒等式成立 |

**B2 如何引用：** 把该观测当作单设计精准编辑结果，预测 `corr_perc`（精确／全部对齐）。不必先组成 B1 组。

**B1 如何引用（同一 ID）：** 该观测是决策组的一名成员。组键：

`decision_unit` = 同一 `CorrectEdit_sensor` × A549 × D16 未加 Nutlin × `EC.TP53.D16.unfiltered_counts.v0`。

同组另有 S04 已见设计 `peg_4`（应力集恒等式 1698=1560+18+120）与 `peg_5`（R1 aligned=4145，`corr_perc≈5.16`）。二者 PBS／RTT 与 `peg_2` 不同，WT／CorrectEdit 相同 → 合法候选，不是新实验。

**为何 identity 不变：** 更换任务只增加「该观测属于哪个视图」的关系边。不创建第二份 D16 转染，不新造 `peg_id`。

**派生观测（仍非新实验）：** `obs.TP53.D16.R1.backsub.peg_2` 共享 `meas.TP53.D16.R1`，`derived_from` 指向 unfiltered，合同换成 `EC.TP53.D16.backsub.v0`（`corr_perc_backsub≈1.426`）。若做 B1，必须整组使用同一 EC，不可把 unfiltered 与 backsub 混组。

**R1／R2／R3：** `obs.TP53.D16.R2.unfiltered.peg_2`（aligned=815）与 R3 是另两次观测、同一个 `candidate_id`，不是三个候选。

### 同一变异名／时间点不足以并池

| 反例 | 文件与键 | 为何不能并入 `peg_2` 组 |
|---|---|---|
| 同 `HGVSp=R175H`、不同 sensor | `p53_design.csv` `peg_0` | 另有 7 个不同 `CorrectEdit_sensor`；`peg_0` 的 CE 以 `CAGCACATG…` 起，与 `peg_2` 的 `GTCACAGCA…` 不同 |
| 零对齐 | `p53_D16_R1_unfiltered.csv` `peg_0` aligned=0；backsub `WT_perc_backsub=100` | `BLK.TP53.ZERO`：定义未知，不是实测零；即便同变异名也不是可评分成员 |
| 名称级 sensor／内源 | `p53_sensor_endogenous.csv` `Mutation=R175H`；Sensor-D3=0.979819 vs Endogenous-D3=0.094687 | **无 `peg_id`**；D3／D7 时间点与 D16 合同不同（`EC.TP53.SENSOR_ENDOGENOUS.pairing_no_peg_id.v0`） |
| D3 未重定量 | `EC.TP53.D3.format_viewed_not_requantified.v0` | 时间点不同不足以并池 |

TP53 只有一个基因：组键可定义 **不等于** 全基因组代表性，也不等于 S06 已批准资格。

---

## 例 2｜一个来源服务多个任务：Diverse 同一 barcode 服务 B2 与 B3

**来源族** `SF.PRIDICT2.MATHIS2024` ／ `LIB.PRIDICT2.DIVERSE`。

| 项 | 值 |
|---|---|
| 文件 | `可行性审计/原始资料/pridict2_supplement.xlsx` sheet `2` |
| 行键 | `barcode=ACGGGCAG` |
| `Name` | `2956_NM_000374.5(UROD):c.499G>A (p.Glu167Lys)_editonly` |
| `design_id` | `des.P2.barcode.ACGGGCAG` |
| `construct_id` | 完整 99 nt `(wide_initial_target, wide_mutated_target)`，**不是** `Name`，也不是 `wide_initial_train` |
| `endpoint_contract_id` | `EC.PRIDICT2.DIVERSE.library_precise_edit.v0` |
| HEK 观测 | `obs.P2.diverse.HEK.barcode.ACGGGCAG`，`HEKaverageedited=77.2001633717504`，`context_id=ctx.HEK293T.diverse_library` |
| K562 观测 | `obs.P2.diverse.K562.barcode.ACGGGCAG`，`K562averageedited=38.1319394447974`，`context_id=ctx.K562.diverse_library` |

**B2：** 分别预测 HEK 或 K562 列的文库精确编辑百分比。两条观测各有自己的 `observation_id`，因为背景列不同。

**B3：** 把 HEK vs K562 登记为**情景轴**。引用的仍是上两条观测。不是新的 `study_id`，不是两个独立来源族，也不是四个背景行数相加得到的新 guide。

**splits 表：** `pridict2_diverse_splits.xlsx` 按 barcode 一对一，不是新实验。同名 `wide_initial_target` 在 splits 里是训练窗，与物理窗全不等（S04 独立观察）。R0 拟合哪一窗 = unknown，不得挑相关更高者。

**为何 identity 不变：** 任务从「单背景预测」换成「跨细胞情景」只改变轴字段 `regime`，不改 barcode、construct，也不改已有 `observation_id`。

---

## 例 3｜一个任务容纳多个来源：B2 分层，禁止共同 MAE

`S01.ST.B2` 的科学问题（匹配终点的精准编辑结果预测）可以**分层**挂接多个来源，前提是各用各的 `EC.*`：

| 来源 | 样例键 | EC | 单位提醒 |
|---|---|---|---|
| TP53 D16 | `obs.TP53.D16.R1.unfiltered.peg_2` | `EC.TP53.D16.unfiltered_counts.v0` | 精确／aligned；三类计数可重建其他分母 |
| Diverse HEK | `obs.P2.diverse.HEK.barcode.ACGGGCAG` | `EC.PRIDICT2.DIVERSE.library_precise_edit.v0` | 作者处理后百分比；无类别计数 |
| DeepPrime ClinVar | Feat8 `No.=1` Fold=Test（S04 只读首行，未复制全表） | `EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0` | 处理后效率；对 PRIDICT2 是 derived，不是共同未见 |
| MinsePIE | `Gly4` × `FANCF_293T_PE2_3` percIns=1.875458 | `EC.MINSEPIE.RESULTS.percIns.v0` | **禁止进入 B2**；只挂 INS |

**兼容合同族 vs 禁止合并：** 上表每行是一个合同族。百分比外观相同不能联合 MAE。输出归一化不能解决分母错配。B2「容纳多来源」= 分层报告，不是一个总池。

INS 作为对比：相对插入任务**只**容纳 MinsePIE 相对终点；results 与 screendata 不可相加行数。

---

## 例 4｜合同收缩实例

| 收缩 | S04 阻断／合同 | 真实键 | S05 处置 |
|---|---|---|---|
| Diverse 保守窗 B1 无定义 | `BLK.DIVERSE.B1.FULLWIN` | 29767 条完整 99 nt 窗口对全部唯一；`n_groups_ge2=0` | 该窗 B1 指标无定义；随机闭式同样无定义；**不得放宽侧翼** |
| 不得按 Name 并池 | `BLK.DIVERSE.NAME` | `Name=deletion_0`：barcode `ACGCCGCG` 窗以 `GGCGTTTA…` 起，`CCTCCAAA` 以 `GGAGGTTA…` 起 | 两 construct；不能 top-k |
| MinsePIE 不进 B2 | `BLK.MINSEPIE.B2` | `Gly4` percIns=1.875458（S04 代表行） | 改挂 `S01.ST.INS` |
| HEK 空 ≠ 0 | Diverse 测量限制 | barcode `TCTCTCTG` `HEKaverageedited=null` | 未测，不是实测零 |
| `CTGGGTCA` HEK=0.0 | 无 reads 分母 | S04：不得判实测零细胞 | 保持 native 0，状态不升格为 assayed zero |
| Nutlin／FUNC／SCREEN | `EC.TP53.NUTLIN.unknown_missing_files.v0` `BLK.TP53.NUTLIN` | 目录未缓存 | 收缩为扩展登记；禁止 PEGG_score／D16 填补；**不发明观测** |
| TRIP 位置任务暂停 | `BLK.TRIP.LUT` `EC.PRIDICT2.SHEET12.TRIP_unverified_LUT.v0` | barcode `TTGAGGTGTACCGGAG` chr3:5775523 | `target_locus_id` 留空，不得合成全球未知位点；不能当大量 guide 的 B1 池 |
| P0 功能／细胞比例 | `BLK.P0.MISSING` | Herger／PE7／CFTR／UtPE 登录号已冻、文件未取 | 扩展登记；HAP1 ≠ 原代 T |

---

## 例 5｜sheet7：同设计不同位置是不同观测

文件 sheet `7` 首行（S04 代表行）：K562 reporter=2.230256 vs 内源=13.694565。合同 `EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0`。这是 B5 配对线索，不是已认证尺度统一，也不是六个候选。预测列 `PRIDICT2_0_editing_Score_deep_HEK` 必须隔离，不得填测量。
