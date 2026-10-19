# 输入与标签权限（S05 正式交付）

- 日期：2026-09-23。Agent C 整合。科学标签权限、`scoring_only`／`forbidden` 落地 **听 A**。`P_m` 四态白名单见 `task_input_whitelist.md`（听 B）。
- 草稿：`_drafts/A/input_and_label_permissions.md`（另名草稿 `input_and_truth_permissions.md` 不采用）。
- decision：**提案 / 未验证**。承接 S01 `预测前信息边界.md` 的默认 `forbidden`／`scoring_only`，用 S04 真实列落地。S08 才冻结划分、暴露、预算和拟合成员。
- 本文件不实现过滤器，不因某模型预测成功而放宽黑名单。
- **磁盘上与标签同表 ≠ 预测前可得。** 效率列写在同一 xlsx／csv 也不变成预测输入。
- 可用性只允许：`pre_prediction` ／ `support_budget` ／ `scoring_only` ／ `forbidden`。同一物理列既用于连接又可能泄漏时，取较严一类。

**C 分工：** 本文件约束科学真值与泄漏。某变体可以把白名单字段标为 `ignored_by_model`，但不能把 `scoring_only` 改成预测输入。忽略 ≠ 缺必需。

可用性只允许：`pre_prediction` ／ `support_budget` ／ `scoring_only` ／ `forbidden`。同一物理列既用于连接又可能泄漏时，取较严一类。连接键可出现在 lineage，不得进入特征白名单。

## 1. 默认黑名单（全任务继承 S01）

目标标签、实验后计数、完整结果表、查询真值、划分索引、文件名捷径、来源 ID 特征。测量对照用于定义真值时为 `scoring_only`，不因此成为预测输入。

Track A 推理只看见 `pre_prediction` 及该次协议写入的 `support_budget`。Track B 训练标签仍不得包含最终 Q。B-data／B-method／B-feature 不改写本黑名单。任务族改变的是预测对象，不自动扩大可见标签。B4 打开预算，不打开整张结果表。

## 2. S04 字段落地

### 2.1 身份（跨任务共享，默认不含标签）

| S04／任务字段 | 可用性 | 落地说明 |
|---|---|---|
| `observation_id` / `request_id` / `design_id` / `candidate_id` / `decision_unit_id` / `construct_id` / `target_edit_id` / `context_id` | `pre_prediction` | 请求对齐与分组；本身不含效率值 |
| `measurement_id` | `scoring_only` | 重复结构需要；入特征会成批次捷径 |
| `source_family_id` / `library_family_id` | `forbidden`（特征） | 分层汇总可持有 |
| `target_locus_id` 为空 | 不得当特征类别 | 不得并成全球未知位点 |

### 2.2 TP53（`p53_design.csv` / D16 unfiltered／backsub）

| 原生列 | 可用性 | 不得看成 |
|---|---|---|
| `protospacer` / `PBS` / `RTT` / `PBS_RTT_5to3` / `WT_sensor` / `CorrectEdit_sensor` / `PAM_strand` | `pre_prediction` | 已核回 5'→3' RNA；禁止故意反转当对照；完整 CorrectEdit ∉ oligo 连续子串 |
| `PEGG_score` | `pre_prediction`（设计启发式） | **禁止**填 B1/B2 真值 |
| `correct_edit` / `WT` / `byproduct_all` / `Reads_aligned_all_amplicons` / `corr_perc` | `scoring_only` | 实验后计数与目标标签；与设计列同文件也不改权限 |
| 质粒计数与 `corr_perc_backsub` | `scoring_only` | 对照定义真值；默认不进 `model_inputs` |
| `chr`/`start` | `pre_prediction` 作为序列来源坐标 | **不是** sensor 整合位置 |
| 启发式 74 mer | 非法产物 | ≠ DeepPrime WT74；该入口 `required_missing`；禁止 hg38 补侧翼 |

零对齐 `peg_0`：文件中的 0 与 `WT_perc_backsub=100` 对评分器是定义未知，**禁止**当 `measured_zero`。

### 2.3 PRIDICT2 Diverse / splits / sheet7 / sheet12

同一 `pridict2_supplement.xlsx` 内同时有 spacer／PBS／RTT 与 `*averageedited`。后者仍是标签。

| 原生列 | 可用性 | 不得看成 |
|---|---|---|
| `spacer` / `PBS` / `RTT` / 物理 `wide_initial_target` / `wide_mutated_target` | `pre_prediction` | 构建窗是物理 99 nt |
| 正式表 `wide_initial_train`；splits 同名 `wide_initial_target` | 模型视图／R0 路由 | **禁止**与物理窗按列名合并；R0 拟合窗 unknown，不得挑相关更高者 |
| `HEKaverageedited` / `K562averageedited` 等 | `scoring_only` | 空 = 未测，不是 0 |
| `barcode` | lineage／请求对齐 | 技术去复用键默认不得当来源类别特征 |
| `Name` | lineage 文本 | **禁止**当 construct／B1 组键 |
| sheet7 `*_edited_percentage_*` | `scoring_only` | reporter 与内源分列 |
| sheet7 `PRIDICT*` / `ePRIDICT*` 预测列 | `forbidden` 作真值 | 历史重放可对照，不得填缺失测量 |
| sheet12 `PE_editing_efficiency` | 表内 native_label | 位置任务暂停；不得与 ABE/BE/Cas9 列混成 PE 真值 |
| sheet8 非 PE 百分比 | 排除 PE 真值 | 不得进 B2／INS |

### 2.4 DeepPrime Feat8 / Small（本步不复制 Feat8）

| 原生列 | 可用性 | 不得看成 |
|---|---|---|
| `WT74_On`、PBS/RTT 长度、type 独热 | `pre_prediction` | Edited74 掩码不是完整产物 |
| `Measured_PE_efficiency` | `scoring_only` | 处理后终点；0 = `AMB.DP.ZERO`，≠ D16 零对齐 |
| `Fold` / Test | `forbidden` 作特征 | 配方成员，不是生物学重复，也不是序列未见 |
| ClinVar 致病分类 | `forbidden` 填 PE 测量 | 不能当 PRIDICT2 新监督／共同未见（S03 R015） |

Small 文件名含 Opti ≠ OptiPrime Hsu2026。

### 2.5 MinsePIE

| 原生列 | 可用性 | 不得看成 |
|---|---|---|
| `insert_sequence` / `insertion` / spacer / HA / PBS | `pre_prediction` | 插入改变产物 → 不是 B1 固定编辑 |
| `percIns` | `scoring_only` | **不是** B2 绝对效率 |
| `percIns_z` | `support_budget`（若用）或 `scoring_only` | 不得在查询集重算后仍称零样本 |
| `cell_line=rc` | 对照实验名 | 不是细胞系背景特征 |

### 2.6 其他

- OptiPrime：禁止文件名路由解析背景；PBS=13 是设计空间硬限制。
- PrimeNet mutated 表观：未裁定前不得填 0。
- 划分索引、`split_manifest` 角色、内部行号：`forbidden`。
- TFM：若读取表格上下文，按支持／上下文合同冻结，不另开专属通道。

## 3. 本步关闭／仍未知

| S01 未知 | S05 落地 |
|---|---|
| Diverse 同名窗口是物理还是训练 | 分列；B1 组键只用物理完整窗（该窗无组则 B1 无定义） |
| TP53 74 nt | 非法 DeepPrime WT74；`required_missing` |
| TRIP LUT | 位置转换暂停；位置模型 `missing_input` |

仍未知：PrimeNet mutated 表观是否仅为预测前坐标映射；作者原生特征文件是否已含标签统计；OptiPrime 文件名路径的平台包装；PRIDICT2 发布权重实际拟合哪一窗。

## 4. 任务强调

- B1：默认零查询组标签；同目标已测继续优化改挂 B4。
- B2：禁止来源 ID、实验后计数、标签标准化作为默认输入。
- B3：实验前背景可编码；来源分层是评价轴。
- B4：只打开预算内支持集。
- B5：序列来源基因组坐标不得替代实际整合位置。
- B6／INS／FUNC／SCREEN／CELL：各自标签 `scoring_only`，不得与 DNA 精确编辑标签互换。
- R0：公开测试标签若用于核验必须标记暴露，不得再称独立科学测试。
