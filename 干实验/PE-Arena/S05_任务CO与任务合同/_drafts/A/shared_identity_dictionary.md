# 共享身份字典（S05 数据侧）

- 日期：2026-09-23。Agent A。
- decision：**提案 / 未验证**。定稿的是科学身份如何被任务引用，不是来源资格、不是 k、不是面板。
- 机器可读：`shared_identity_dictionary.yaml`。样例只在 `_drafts/A/snapshots/`。
- 承接 S04.1 对象；**不改写 S04 文件**。未读 v1.0。

## 1. 本步只固定什么

S04 已经把「一条记录代表什么」写成规范对象。S05 只回答三件事：

1. 任务层如何**引用**这些对象，而不重新发明一套 ID。
2. 同一观测被两个任务使用时，**`observation_id` 不变**；更换任务或计算特征不创建新实验。
3. 空值、未知位点、未知整合**不得**合成同一个全局 ID。

`scientific_task_id` 继续用 `S01.ST.*`。本步增加 `task_spec_id`（`S05.TS.*`）和 `co_type_version`（`CO.*.v1`）。**禁止**把可行性审计 T01–T15 当成 `task_id`。B1–B7／R0 是任务族索引；Track A／B 是执行赛道；B-data／B-method／B-feature 是学习用途。三者与 `task_id` 都不是同一主键。

`benchmark_id`、`panel_id`、实例级 `task_id`、k／δ／质量门槛：**未冻**，留给 S08–S10。

## 2. S04.1 对象 → 任务层引用

| S04 对象 | 一条记录是什么 | 任务如何引用 | 空值政策 |
|---|---|---|---|
| `study_id` / `source_asset_id` | 研究；不可变缓存文件 | lineage；禁止文件名捷径入特征 | 缺文件 → `unknown_missing_files`，不编行 |
| `source_family_id` / `library_family_id` | 原生来源族／文库族 | 分层与兼容合同族；复用不是新来源 | 四个审计族 ≠ 全领域 |
| `sequence_id` / `target_locus_id` | 确定序列；可核位点 | 白名单序列；位置任务才需要位点 | 空位点不得并成 `LOCUS.UNKNOWN` |
| `construct_id` | 实际靶构建，**不含** PBS／RTT | B1 固定项 | 禁止 hg38 补未知侧翼 |
| `target_edit_id` | 期望最终等位 | 设计目标，不是测量 | 同变异名不能并池 |
| `design_id` | 角色化完整设计 | B1 的 `candidate_id` 来源 | 不得丢掉 spacer／PBS／RTT／ngRNA 角色 |
| `context_id` | 细胞／编辑器／递送／采样／选择 | B1／B2 固定背景；B3 把它当情景轴 | HAP1 ≠ 原代 T；`cell_line=rc` 不是细胞 |
| `biosample_id` / `replicate_id` | 培养／转染；嵌套重复 | 重复结构 | 行号 ≠ 生物学重复 |
| `measurement_id` | 一次测量事件 | unfiltered 与 backsub 共享 | 重分析 ≠ 新湿实验 |
| `observation_id` | 设计 × 终点 × 处理版本（必要时含背景列） | **跨任务主键** | 换任务不得新造 ID |
| `candidate_id` | 决策组内独特完整设计 | 第三层语义；本步给样例，不物化七表 | 张量相同不得删候选 |
| `decision_unit_id` | 产物 × 构建 × 背景 × 终点合同 | B1 组键 | 不得按 Name／HGVSp／时间点合成 |

## 3. `observation_id` 跨任务不变

规则：一个已存在的测量，被第二个科学任务引用时，**保持同一个 `observation_id`**。任务视图是关系，不是新实验。

真样例（见 snapshots）：

- `obs.TP53.D16.R1.unfiltered.peg_2`  
  文件：`p53_D16_R1_unfiltered.csv` 键 `peg_id=peg_2`；合同 `EC.TP53.D16.unfiltered_counts.v0`。  
  **B2** 把它当作单设计精准编辑结果；**B1** 把它当作决策组 `du.TP53.CE.(peg_2 的 CorrectEdit_sensor) × ctx.A549.D16.no_nutlin × 同一 EC` 的一名候选。身份不变。
- `obs.TP53.D16.R1.backsub.peg_2` 是同一 `meas.TP53.D16.R1` 的派生观测（`derived_from` 指向 unfiltered），**不是**第二次转染。
- `obs.P2.diverse.HEK.barcode.ACGGGCAG` 与 `obs.P2.diverse.K562.barcode.ACGGGCAG` 共享 `des.P2.barcode.ACGGGCAG` 与 99 nt construct。HEK vs K562 是 **B3 情景轴**，不是新的 `source_family`。**B2** 分别预测各背景列；**B3** 引用这两条已有观测。各条 `observation_id` 在换任务时仍不变。

R1／R2／R3 是三次观测、一个设计，**不是**三个 `candidate_id`。

## 4. 空值不合成全局 ID

- TRIP `barcode=TTGAGGTGTACCGGAG` 的 `target_locus_id` 保持空；sheet12 的 chr／pos 不得当成源基因组 LUT，也不得并入一个全球未知位点。
- Diverse HEK 空（如 `TCTCTCTG`）= 该背景未测，不得填 0 后与有标签行共用「已测」身份。
- TP53 D16 `peg_0` aligned=0：`obs.TP53.D16.R1.unfiltered.peg_0` 存在，标签状态 `undefined_no_coverage`，不是实测零。设计行保留，效率真值阻断（`BLK.TP53.ZERO`）。
- P0 缺文件：不发明 observation。

## 5. TP53 B1 决策组（语义定稿，资格未判）

`decision_unit` = 同一 `CorrectEdit_sensor`（S04 批准的 construct 同时固定配对 `WT_sensor`）× A549 × D16 未加 Nutlin × 同一 `endpoint_contract_id`。可变项只有 pegRNA 的 PBS／RTT／spacer 等合法设计。

反例（同一变异名／时间点不足）：

- `HGVSp=R175H` 在设计表上对应 **7** 个不同 `CorrectEdit_sensor`。`peg_0` 与 `peg_2` 同名变异、不同 construct，**不得**并入一组。
- `p53_sensor_endogenous.csv` 的 `Mutation=R175H` 无 `peg_id`，D3／D7 与 D16 合同不同，名称级配对不能当决策组。
- D3 未重定量（`EC.TP53.D3.format_viewed_not_requantified.v0`）不能与 D16 并池。

正例：`peg_2`／`peg_4`／`peg_5` 共享同一 60 nt WT／CorrectEdit 对，PBS／RTT 不同；S04 已核回 `peg_2` R1 计数与 `peg_4` 恒等式。这只说明**组键可定义**，不是 S06 已批准资格，也不是已验收 N。

Diverse **不得**按 `Name` 并池。`deletion_0` 两个 barcode 两个 99 nt 窗。保守完整窗口下多候选组观察为 **0** → 该窗 B1 **无定义**。

## 6. 刻意未做

不写来源×任务资格表（S06），不物化七表，不冻结 k／划分／panel（S08–S10），不宣称某来源 `task_eligible`、模型可比较或原生已复现。
