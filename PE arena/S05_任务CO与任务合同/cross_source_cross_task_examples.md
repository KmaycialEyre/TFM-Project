# 跨来源／跨任务真实样例（S05 正式交付）

- 日期：2026-09-23。Agent C 整合。科学键、组键、独立观察计数 **听 A**。评价处置 **听 B**（`evaluation_task_cards.md` 第 14 节；`_drafts/B/snapshots/evaluation_card_examples_2026-09-23.tsv`）。
- 草稿：`_drafts/A/cross_source_cross_task_examples.md`、`.yaml`（另名草稿 `cross_task_cross_source_examples.md` 不采用）。
- 机器摘录：`cross_source_cross_task_examples.yaml`；JSON：`_drafts/A/snapshots/`（路径引用，不整包复制）。
- decision：**提案 / 未验证**。用 S04 已核回、并经 A 独立打开的缓存行验收合同，而不是只画概念框。
- 普查计数不是已验收 N。不宣称 `task_eligible`。合同已定稿 ≠ 来源已任务合格。
- **见到 TP53 多候选组 ≠ B1 基准已成立。**

---

## 例 1｜一个子实验 → 两个任务视图（优先：TP53 D16）

**来源族** `SF.TP53.GOULD2024` ／ `LIB.TP53.SENSOR_D16`。子实验：A549 sensor 文库 D16、未加 Nutlin。

| 项 | 值 |
|---|---|
| 设计文件 | `可行性审计/原始资料/p53_design.csv` |
| 测量文件 | `可行性审计/原始资料/p53_D16_R1_unfiltered.csv` |
| 设计键 | `peg_id=peg_2` |
| `design_id` | `des.SF.TP53.GOULD2024.peg_2` |
| `construct_id` | `(WT_sensor, CorrectEdit_sensor)`；S04 批准 construct **不含** PBS／RTT |
| WT／CE | `GTCACAGCA…AGATAG` 对（WT 60 nt；与 `peg_4`／`peg_5` 相同） |
| `context_id` | `ctx.A549.D16.no_nutlin` |
| `endpoint_contract_id` | `EC.TP53.D16.unfiltered_counts.v0` |
| `measurement_id` | `meas.TP53.D16.R1` |
| **`observation_id`** | **`obs.TP53.D16.R1.unfiltered.peg_2`** |
| 原生计数（本步复核） | aligned=1431，WT=1216，correct=23，byproduct=192，`corr_perc=1.607267645003494`；恒等式成立 |

**B2 如何引用：** 把该观测当作单设计精准编辑结果，预测 `corr_perc`（精确／全部对齐）。不必先组成 B1 组。

**B1 如何引用（同一 ID）：** 该观测是决策组的一名成员。组键 = 同一 `(WT_sensor, CorrectEdit_sensor)` × A549 × D16 未加 Nutlin × 同一 EC。同组另有 `peg_4`（R1 aligned=1698=1560+18+120）与 `peg_5`（R1 aligned=4145，`corr_perc≈5.16`）。二者 PBS／RTT 与 `peg_2` 不同 → 合法候选，不是新实验。该 construct 上 aligned>0 的设计共 9 条（独立观察）。

**本步是否见到 ≥2 候选组：** **是。** 独立观察：construct 键 3850，其中 ≥2 `peg_id` 且出现在 D16 的组 3740；aligned>0 的组 3054。**不是**已验收 N，也不是 S06 资格。

**为何 identity 不变：** 更换任务只增加关系边。不创建第二份 D16 转染。`request_id` 可不同，`observation_id` 相同。

**派生观测：** `obs.TP53.D16.R1.backsub.peg_2` 共享 measurement，合同换成 `EC.TP53.D16.backsub.v0`（`corr_perc_backsub≈1.426`）。B1 整组必须使用同一 EC。

### 不得并池

| 反例 | 文件与键 | 原因 |
|---|---|---|
| 同 `HGVSp=R175H` | `peg_0` 的 CE 以 `CAGCACATG…` 起 | 该变异名对应 7 个不同 `CorrectEdit_sensor` |
| 零对齐 | `peg_0` R1 aligned=0；backsub `WT_perc_backsub=100` | `BLK.TP53.ZERO`，不是实测零 |
| 名称级 sensor／内源 | `p53_sensor_endogenous.csv` `Mutation=R175H` | 无 `peg_id`；D3／D7 ≠ D16 |

---

## 例 2｜一个来源服务多个任务：Diverse 同一 barcode = B2 观测 + B3 轴

**不是**两个终点，也**不是** Diverse B1（该窗无组）。

| 项 | 值 |
|---|---|
| 文件 | `可行性审计/原始资料/pridict2_supplement.xlsx` sheet `2` |
| 行键 | `barcode=ACGGGCAG` |
| `Name` | `2956_NM_000374.5(UROD):c.499G>A (p.Glu167Lys)_editonly` |
| `construct_id` | 完整 99 nt `(wide_initial_target, wide_mutated_target)`；物理≠训练窗 |
| `endpoint_contract_id` | `EC.PRIDICT2.DIVERSE.library_precise_edit.v0` |
| HEK 观测 | `obs.P2.diverse.HEK.barcode.ACGGGCAG`，`HEKaverageedited=77.2001633717504` |
| K562 观测 | `obs.P2.diverse.K562.barcode.ACGGGCAG`，`K562averageedited=38.1319394447974` |

**B2：** 分别预测各背景列。  
**B3：** HEK vs K562 登记为 `regime`。引用仍是上两条观测。不是新研究，不是四个独立来源。

**B1 失败出口（该来源路径）：** 本步独立复算完整 99 nt 窗口对 29767 条全部唯一，`n_groups_ge2=0`。`Name=deletion_0` 的 `ACGCCGCG` 与 `CCTCCAAA` 窗口不同（`GGCGTTTA…` vs `GGAGGTTA…`）。不得按 Name 并池，不得放宽侧翼。

---

## 例 3｜一个任务容纳多个来源：B2 分层，禁止共同 MAE

| 来源 | 样例键 | `endpoint_contract_id` | 单位提醒 |
|---|---|---|---|
| TP53 D16 | `obs.TP53.D16.R1.unfiltered.peg_2` | `EC.TP53.D16.unfiltered_counts.v0` | 精确／aligned；三类计数可重建其他分母 |
| Diverse HEK | `obs.P2.diverse.HEK.barcode.ACGGGCAG` | `EC.PRIDICT2.DIVERSE.library_precise_edit.v0` | 作者处理后百分比；无类别计数 |
| DeepPrime ClinVar | Feat8 `No.=1` Fold=Test（S04 只读首行，**未复制全表**） | `EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0` | 处理后效率 9.89010989；对 PRIDICT2 是 S03 R015 derived，不是共同未见 |
| MinsePIE | `Gly4` × `FANCF_293T_PE2_3` percIns=1.875458 | `EC.MINSEPIE.RESULTS.percIns.v0` | **禁止进入 B2**；只挂 INS |

B2「容纳多来源」= 分层报告，不是一个总池。输出归一化不能解决分母错配。

---

## 例 4｜候选池：MinsePIE 插入改产物

文件 `minsepie_results.tsv`。`FANCF_293T_PE2_3` 独立观察 **2529** 种插入序列。同名 `Gly4` 在该实验下既有 `insertion=GGG`（percIns=1.875…）也有 `insertion=CCC`（percIns=0.831…）。不能全部进入固定精确编辑 B1。改走 `S01.ST.INS`；仅当任务明确允许不同编码／产物时才审查 B7。

`cell_line=rc` 不是细胞系。percIns=0（如 `Splice_acceptor_U12` 的一条）仍不是 B2 实测零。

---

## 例 5｜sheet7：同设计不同位置是不同观测

sheet `7` 首行 `pegRNA_shortname=503NM`：K562 reporter=2.230256 vs 内源=13.694565。合同 `EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0`。B5 配对线索，不是已认证尺度统一。预测列 `PRIDICT2_0_editing_Score_deep_HEK=45.911586` 必须隔离。

---

## 例 6｜合同收缩（不是缺下载）

| 收缩 | S04 阻断／合同 | 真实键 | S05 处置 |
|---|---|---|---|
| Diverse 保守窗 B1 无定义 | `BLK.DIVERSE.B1.FULLWIN` | `n_groups_ge2=0` | 该窗 B1 指标无定义；**不得放宽侧翼** |
| MinsePIE 不进 B2 | `BLK.MINSEPIE.B2` | Gly4 percIns=1.875… | 改挂 INS |
| HEK 空 ≠ 0 | Diverse 测量限制 | `TCTCTCTG` HEK=null | 未测 |
| `CTGGGTCA` HEK=0.0 | 无 reads 分母 | 不得判实测零细胞 | 保持 native 0 |
| Nutlin／FUNC／SCREEN | `BLK.TP53.NUTLIN` | 目录未缓存 | 扩展登记；禁止 PEGG_score／D16 填补 |
| TRIP 位置暂停 | `BLK.TRIP.LUT` | `TTGAGGTGTACCGGAG` chr3:5775523 | `target_locus_id` 留空 |
| ClinVar→PRIDICT2 | S03 R015／`BLK.CLINVAR.JOINT_UNSEEN` | Feat8 全表被 Model B 使用 | 不能当新监督／共同未见 |

---

## C 绑定｜评价侧如何读这些样例

| 样例 | A 科学身份 | B 评价处置 |
|---|---|---|
| `obs.TP53.D16.R1.unfiltered.peg_2` | 同一 observation 被 B1 组成员与 B2 单设计引用；组键 = `(WT_sensor, CorrectEdit_sensor)` × A549 × D16 × 同一 EC | 共享观测禁止当两份独立支持；DeepPrime 74 nt = `required_missing` |
| 独立观察 3740／3054 | 该定义下见到 ≥2 peg 组 | **不是**资格，**不是**已验收 N，**不是** B1 已成立 |
| Diverse `ACGGGCAG` | B2 + B3 双视图；不是两个终点 | 该窗 B1 无定义；随机闭式同样无定义 |
| 29767 对全部唯一、`n_groups_ge2=0` | 硬限制，不是缺下载 | 不得放宽侧翼凑组 |
| MinsePIE Gly4 | 只挂 INS；插入改产物 | 禁止与 D16／Feat8／averageedited 共同 MAE |
| Feat8 `No.=1` | S04 只读首行，未复制全表 | R0 工程身份；≠ PRIDICT2 新监督 |
