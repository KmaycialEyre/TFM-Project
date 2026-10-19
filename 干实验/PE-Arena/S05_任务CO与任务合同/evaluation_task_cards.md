# 第三层评价任务卡（S05 正式交付）

- 日期：2026-09-23。Agent C 整合。评价合同、六个轴、失败分列、合法输出适用 **听 B**。科学语义、`S05.TS.*`、`CO.*.v1`、组键 **听 A**（后挂接）。
- 草稿：`_drafts/B/evaluation_task_cards.md`、`.yaml`。机器索引：`evaluation_task_cards.yaml`。行级样例：`_drafts/B/snapshots/evaluation_card_examples_2026-09-23.tsv`。
- decision：**提案 / 未验证。不得写成支持。**
- `benchmark_id=BM.S05.draft`（占位）；`panel_id=unassigned`。k／δ／划分／母集未冻。
- 未实现 adapter。未跑正式查询当科学测试。未宣称原生已复现。未写 S06 资格表。工程试跑 ≠ 正式母集。普查计数不是已验收 N。

**C 绑定：** B 评价卡用 `peg_2` 共享 B1+B2。正式组键听 A：`construct=(WT_sensor, CorrectEdit_sensor)` × A549 × D16 × 同一 EC。A 独立观察见到 ≥2 peg 组（3740／3054）**不是**资格，也**不是**「B1 基准已成立」。Diverse `n_groups_ge2=0`（29767 对唯一）→ 该窗 B1 与随机闭式无定义。

本文件是第三层 S05 的评价合同：一次正式结果必须同时定位六个轴，而不是只写 B1–B7／R0 索引。科学语义听第一层 Agent A（`S05.TS.*`、`CO.*.v1`、`observation_id`／`construct_id`）。模型投影、请求身份与合法输出头听同目录正式文件 `投影合同.md`、`request_identity.md`、`legal_output_targets.md`（听 B）。终点合同、评价单位与状态码听 S04：`evaluation_units.md`、`status_dictionary.md`、`representative_row_maps.md`。

样例键只引用 S04 已公开代表行与 Agent A 快照路径，不复制权重／Feat8／FASTQ。机器索引：同目录 `evaluation_task_cards.yaml`。行级样例路径引用：`_drafts/B/snapshots/evaluation_card_examples_2026-09-23.tsv`。

---

## 0. 评价侧如何读一次结果

### 0.1 六个轴（必须分列，不得压成任务族字母）

| 轴 | 字段 | 本步状态 | 评价侧含义 | 不是什么 |
|---|---|---|---|---|
| 科学任务 | `scientific_task_id` = `S01.ST.*`；合同稿 `task_spec_id` = `S05.TS.*` | 语义定稿（听 A） | 问什么问题、何为成功 | 不是 `task_id`；不是 T01–T15 |
| 具体基准 | `benchmark_id/version` | **占位 `BM.S05.draft`**（freeze=S08） | 哪一份来源视图＋测量合同＋协议快照 | 不是工程试跑名单；占位 ≠ 已冻 |
| 分布情景 | `regime` | 草案，实例未冻 | 来源内／跨细胞／新位点／sensor→内源等 | 不是新终点 |
| 信息预算 | `information_budget` | 草案，成员未冻 | 零查询标签 vs 定量支持 | 不是第三条赛道 |
| 执行赛道 | `track` | 规则已写；`panel_id=unassigned` | Track A 冻结原生；Track B 受控学习 | 不是 B1–B7；不是 B-data／B-method／B-feature |
| 共同面板 | `panel_id` | **`unassigned`**（freeze=S10） | 有科学资格的共同对象集合 | 不得按成功预测求交；占位 ≠ 已冻 |

`task_id`（实例）= 六轴同时钉住后的入口。本步只给**草案键写法**，不物化实例清单：

```text
TASK.draft.{scientific_task_id}.{benchmark_unfrozen}.{regime}.{budget}.{track}.{panel_unfrozen}
```

一次 `request_id` 钉住合法信息配置下的一次模型调用（见 `request_identity.md`）。同一 `observation_id` 可被多个 `task_id` 引用；统计上不得当成两份独立实验支持。

### 0.2 与第一层 CO、现有 `P_m` 的挂接

| 科学任务 | `task_spec_id`（A） | CO 视图（A） | 评价卡 |
|---|---|---|---|
| `S01.ST.B1.exact_edit_candidate_selection` | `S05.TS.B1.exact_edit_candidate_selection` | `CO.fixed_edit_candidate_group.v1` 成员引用 `CO.precise_edit_result.v1` | 第 1 节 |
| `S01.ST.B2.matched_endpoint_precise_edit_prediction` | `S05.TS.B2.matched_endpoint_precise_edit_prediction` | `CO.precise_edit_result.v1` | 第 2 节 |
| `S01.ST.B3.cross_cell_editor_source_regime` | `S05.TS.B3.cross_cell_editor_source_regime` | 底层 CO；不新建实验 | 第 3 节 |
| `S01.ST.B4.fixed_support_information_budget` | `S05.TS.B4.fixed_support_information_budget` | 底层 CO + 授权 support 视图 | 第 4 节 |
| `S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime` | `S05.TS.B5.sensor_to_endogenous_or_in_vivo_regime` | `CO.precise_edit_result.v1` + 位置关系 | 第 5 节 |
| `S01.ST.B6.product_purity` | `S05.TS.B6.product_purity` | `CO.product_purity.v1` | 第 6 节 |
| `S01.ST.B6.offtarget_risk` | `S05.TS.B6.offtarget_risk` | `CO.offtarget.v1` | 第 7 节 |
| `S01.ST.B7.scheme_or_ngRNA_selection` | `S05.TS.B7.scheme_or_ngRNA_selection` | `CO.scheme_selection.v1` | 第 8 节 |
| `S01.ST.INS.relative_insertion_abundance` | `S05.TS.INS.relative_insertion_abundance` | `CO.relative_insertion.v1` | 第 9 节 |
| `S01.ST.FUNC` / `SCREEN` / `CELL` | 对应 `S05.TS.*` | 各专项 CO | 第 10–12 节；收缩为扩展登记 |
| `S01.ST.R0.native_replay_access_check` | `S05.TS.R0.native_replay_access_check` | `CO.r0_native_replay.v1` | 第 13 节 |

投影字段四态（`encoded` / `routing_only` / `ignored_by_model` / `required_missing`）以 `projection_contracts.yaml` 为准。忽略 ≠ 平台删除该科学事实。缺必需字段返回 `missing_input`，不填默认值。输出归一化不能修分母错配。接口匹配 ≠ 科学兼容。

### 0.3 评分器硬规则（承接 S04，本步不改写）

1. 先读状态码，再读数值。`not_measured` / `failed_*` / `definition_unknown` / `undefined_no_coverage` 不进该任务主分母误差。
2. `peg_0` 类 D16 零对齐听 `BLK.TP53.ZERO`：不是 `measured_zero`。Feat8 处理后 0 听 `AMB.DP.ZERO`。两种「零」分列。
3. 运行六状态 `ok / unsupported_input / missing_input / runtime_error / timeout / abstain` 全部保留。运行失败不填成零效率。主分析默认必需预测完整；不得用成功行重写候选池。
4. 输入等价类只解释分辨力，**禁止按张量去重删候选**。
5. 生成器另出一条能实现同一编辑的设计 ≠ 原请求成功。
6. PE3、联合 guide、B7 分开。两条 guide 分数相乘 ≠ 联合效率。
7. 单头效率不得造 B6 纯度。相对插入只挂 INS。PRIDICT2 三维不继承 v1 头名。

### 0.4 三种「评不了」必须分列

| 类别 | 含义 | 例子 | 不得改写成 |
|---|---|---|---|
| **指标无定义** | 任务对象不存在，闭式／主指标没有定义域 | Diverse 保守完整 99 nt 窗 0 多候选组 → 该窗 B1 与随机闭式无定义 | 缺下载；序列 `required_missing` |
| **`missing_input` / `required_missing`** | 此入口必需事实缺失 | TP53 DeepPrime 兼容 74 nt；ePRIDICT 缺实际整合位置 | 忽略；用 hg38／填 0 补齐 |
| **工程未接通** | 源事实充足但 adapter／权重未接通 | Feat8 已有 `WT74_On` 但未写 adapter；官方函数 blocked | S06 数据不合格；能力外 |

---

## 1. `S01.ST.B1.exact_edit_candidate_selection`

**状态：** 主候选。语义听 A。本卡写评价合同。

**预测对象：** 在固定同一精确产物、实际构建、背景和终点合同的**已测**候选池中，按同终点分数选出最多 k 条不同 pegRNA。成功是「固定预算下选到更好的已测精确编辑结果」，不是全设计空间最优，也不是组内相关。

**固定项：** `target_edit_id` 与允许产物集合；`construct_id`（TP53 = `(WT_sensor, CorrectEdit_sensor)`，**不含** PBS／RTT）；`context_id`（本卡 TP53：A549 × D16 × 未加 Nutlin）；`endpoint_contract_id`（组内不得混用 unfiltered 与 backsub）；PE2／PE3 仅背景。

**可变项：** 合法 pegRNA 设计（spacer／PBS／RTT／scaffold／稳定结构）。不得改最终等位、构建、细胞、编辑器或测量合同。ngRNA 若可变 → 改走 B7。

**允许信息：** `task_input_whitelist.md` 的 `pre_prediction`。默认零查询标签。效率列（`F.TP53.corr_perc`、`F.P2.HEKaverageedited`、`F.DP.Measured_PE_efficiency`、`F.MP.percIns`、`F.TP53.PEGG_score`、sheet7 预测列）= `scoring_only`／forbidden。`P_m` 必须保留 spacer、PBS、RTT、scaffold、共编辑及任务规定的 ngRNA。

**CO 视图：** 组 = `CO.fixed_edit_candidate_group.v1`；成员观测 = `CO.precise_edit_result.v1`，**共享**原 `observation_id`（与 B2 相同，不复制实验）。

**终点与重复聚合：** 组内同一 `EC.*`。TP53 允许分别成组：`EC.TP53.D16.unfiltered_counts.v0` 或 `EC.TP53.D16.backsub.v0`。R1／R2／R3 是同一 `candidate_id` 的三次观测，不增加候选数。重复等权规则 S08 才冻；本步只禁止把重复行当三个候选。

**候选池／统计单位：** `decision_unit_id` = 同一批准 construct × 完整背景 × 同一 EC。`candidate_id` = 组内独特完整设计。池 = 已测完整设计 `C_g`。未测保持未知。禁止事后按隐藏效率删低活性再宣称前瞻选择。

**主指标科学含义：** 固定 k 下所选不同设计的实测最佳精确编辑结果，及相对等概率、同成本、无额外组合约束的随机抽 k 期望最佳结果的收益；后悔值 = 离已测池最优的距离。组内相关仅为补充。k∈{1,3,5} 仍是提案。

**适用输出（提案，非正式资格）：** 同终点 `ranking_score` 或同方向 `expected_fraction`。合法头见 `legal_output_targets.md`：DeepPrime／FT 单头、PRIDICT2 细胞相对分（**保守全窗本组无定义**）、PRIDICT v1 的 intended 分量（窗口仍 `required_missing`，且未批准为纯度代理）、OptiPrime `100*c6(t)`、EasyPrime PE2、EasyPrime PE3 **组合整体**、PrimeNet valid（权重损坏）、DeepPE_score、OPED 排序分、SimpleFixed 三条。单头效率、ePRIDICT、MinsePIE percIns、纯度头默认**不得**冒充本卡。生成器头不得当原请求成功。

**资格／失败政策：** 本步**不定** `task_eligible=true`。无合格多候选组 → 不开放 B1 主分析，保留 B2。`N_g < k` 标不适用，禁止改 `min(k,N_g)`。`k=N_g` 时任何完整评分都达观测最优，不得当方法有效。点预测缺失则该组对该模型未完成。零对齐不得填实测零。**Diverse 保守完整窗口：指标无定义**（见第 15 节）。TP53 即使组键可定义，也只支持单基因。

**分布与暴露：** 默认来源内。跨细胞须叠加 B3 且底层组仍成立。Feat8 `Fold=Test` ≠ 独立科学测试。ClinVar 不得当 PRIDICT2 共同未见。历史权重成员不能靠随机重划消除（S08 才冻划分）。

**拟支持 claim（提案，未验证）：** 「在固定已测池和预算 k 下，该方法是否优于无信息随机／简单几何规则。」失败后留下负结果与覆盖账目；不得用故意错方向制造弱对照。

### 六个轴分列（B1）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | `S01.ST.B1`／`S05.TS.B1`：固定产物选 guide |
| 基准 | `BM.S05.draft`（占位）。候选材料：`SF.TP53.GOULD2024` D16。Diverse 保守窗**不能**作为本卡基准材料 |
| 分布 | 默认来源内；单基因不外推全基因组 |
| 信息预算 | 默认零查询标签；同目标继续优化改挂 B4 |
| 赛道 | Track A／B 可作用于本科学任务，不是主键 |
| 面板 | `unassigned` |

---

## 2. `S01.ST.B2.matched_endpoint_precise_edit_prediction`

**状态：** 主候选。

**预测对象：** 对一条确定设计，预测匹配终点合同下的精准编辑结果。新位点是分布情景，不是新终点。相对插入、纯度、功能、筛选、细胞比例都不是本终点。

**固定项：** `endpoint_contract_id`（分子、分母、窗口、背景扣除、时间点、聚合）；任务白名单与标签隔离；查询相对训练的独立性规则（默认优先来源内按位点留出，**本步不冻划分**）。

**可变项：** 查询对象的设计与位点；任务明确允许作为输入的背景字段；分布轴叠加。

**允许信息：** 与 B1 相同的预测前白名单。测量对照只用于定义真值 = `scoring_only`。禁止来源 ID、实验后计数、标签标准化、查询真值、Train/Test 列作为默认输入。

**CO 视图：** `CO.precise_edit_result.v1`。不必组成 B1 组。可与 B1 共享同一 `observation_id`。

**终点与重复聚合：** 仅在同一兼容合同族内报告原生单位误差。禁止共同 MAE 的合同族（听 A）：

- `EC.TP53.D16.unfiltered_counts.v0`（`F.TP53.corr_perc` = `100*correct/aligned`）
- `EC.TP53.D16.backsub.v0`
- `EC.PRIDICT2.DIVERSE.library_precise_edit.v0`（`F.P2.HEKaverageedited`／K562 列）
- `EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0`（reporter 与内源**分列**）
- `EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0`（`F.DP.Measured_PE_efficiency`；Feat8 无类别计数）
- DeepPrime Small 两套 EC

**禁止进入 B2：** `EC.MINSEPIE.*.percIns.v0`（`BLK.MINSEPIE.B2`）；质粒组成；Nutlin；sheet8 非 PE；TRIP 未认证 LUT。HEK 空 = 未测，不是 0。`peg_0` = 定义未知。Feat8 0 = 未知分母处理后 0。

**候选池／统计单位：** 有合格标签的单设计观测。统计单位 = `observation_id`。技术重复不增加独立单位。同一原生文库跨论文复用不增加独立来源。评价限定已测池。

**主指标科学含义：** 原生单位绝对误差。草案 `MAE_g=100×mean|p−y|`（百分点）**仅在合同族内**。RMSE／残差／相关为补充。零效率附近不用 MAPE。跨不相容合同不得混算 MAE。输出归一化不能修分母错配。δ 仍是提案。

**适用输出：** 匹配终点的 `expected_fraction` 或合同认可的原生连续单位。排序头可服务 B1，**不能**无校准地当作 B2 绝对率。PRIDICT2 相对分仅当终点识别为文库精确编辑百分比时分层挂本卡。MinsePIE 头永久不挂。PRIDICT2 三维不得写成 v1 三类后再当 B2。

**资格／失败政策：** 终点分母不匹配则改专项或分层，不联合回归。必需输出缺失保留失败，不填零。越界预测承担真实误差。共同未见不足则收缩为来源内或按模型分别解释。ClinVar 对 PRIDICT2 永久 derived（`BLK.CLINVAR.JOINT_UNSEEN`）。TP53 对该入口 74 nt = `required_missing`，不为套进 DeepPrime 而改产物定义。

**分布与暴露：** 默认可从来源内按位点留出（划分未冻）。跨细胞／来源叠加 B3。Feat8 Test 只可 `engineering_identity_only`。S03：PRIDICT2 默认 `run_ids=[0]` ≠ 五折；DeepPrime 集成 ≠ 逐行 OOF。

**拟支持 claim（提案）：** 「匹配终点上的原生单位误差是否小到改变实验取舍。」高相关的异终点分数 ≠ 已学会绝对率。

### 六个轴分列（B2）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | `S01.ST.B2`／`S05.TS.B2`：匹配终点精准编辑预测 |
| 基准 | `BM.S05.draft`（占位）。可分层挂 TP53 D16、Diverse、ClinVar／Small、sheet7；**禁止**一个总池 |
| 分布 | 来源内位点留出为默认草案；新位点是可叠加条件 |
| 信息预算 | 默认零查询标签 |
| 赛道 | A-native／A-calibrated 低自由度同终点映射单列；新头归 Track B |
| 面板 | `unassigned`；不得按成功预测求交 |

---

## 3. `S01.ST.B3.cross_cell_editor_source_regime`

**状态：** 轴情景，不升主候选。

**预测对象：** 在已经合格的 B1 或 B2（或未来合格专项）上，评价跨细胞／编辑器／来源时的预测或选择。HEK vs K562 是情景，不是新实验。

**固定项：** 底层科学任务的固定项与终点合同；已知位点迁移 vs 新位点＋新条件必须显式二选一。

**可变项：** 细胞、编辑器、研究来源或其声明组合。不得把混杂的联合分布变化改名为单一细胞净效应。HAP1 ≠ 原代 T。FineTune 缺 run 映射 → 暂停「已覆盖」（`BLK.FINETUNE.RUNMAP`）。

**允许信息：** 底层白名单。细胞／编辑器作 `routing_only` 必须是合法元数据，不得按测试表现挑头，不得用文件名替代（OptiPrime `I.L1.OPTIPRIME.CTX`）。

**CO 视图：** 底层 CO；不新建 `observation_id`。Diverse barcode `ACGGGCAG` 的 HEK／K562 是两条观测、同一 construct。

**终点与重复聚合：** 底层已允许的 EC。Diverse HEK／K562 列同属 `EC.PRIDICT2.DIVERSE.library_precise_edit.v0`，但是不同 `context_id` 的 observation。四背景行数不可相加当作新 guide 或四个独立来源。

**候选池／统计单位：** 底层单位 + 背景配对。有共同设计配对时按配对单位；否则按自然分布分层。

**主指标科学含义：** 底层主指标在源条件与目标条件上的配对差异或分层表现；同时报告覆盖损失。

**适用输出：** 沿用底层头，另记 `domain_status`（`in_domain / unseen_context / unknown`）与背景路由。无对应 decoder 头 = 未条件化外推，不是能力外自动退出。

**资格／失败政策：** 本轴不创造新终点。缺配对或背景身份则本轴不适用，底层任务仍可按其自身范围开放。未见细胞留在能力分母中。

**分布与暴露：** 本卡自身就是 `regime` 轴。S03：FT 检查点不得与 base 五成员混记。

**拟支持 claim（提案）：** 「HEK 文库上发布的方法，能否直接用于另一细胞的排序或活性估计。」这是使用边界，不是自动的能力外清单。

### 六个轴分列（B3）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | 沿用底层 `scientific_task_id` |
| 基准 | `BM.S05.draft`（占位） |
| 分布 | **本卡自身**（已知位点迁移 vs 新位点＋新条件） |
| 信息预算 | 沿用底层 |
| 赛道 | 源模型对新背景的预测不继承未经验证的跨域保证 |
| 面板 | `unassigned` |

---

## 4. `S01.ST.B4.fixed_support_information_budget`

**状态：** 轴情景。不是第三条赛道。当前无冻结支持成员。

**预测对象：** 在合格任务与固定查询上，评价给定支持信息预算是否改善预测或选择。跨位点支持 vs 同目标继续优化必须分列。

**固定项：** 查询集合 Q；支持用途类型；支持与查询隔离规则。

**可变项：** 支持集容量与采样规则；适配或校准方法。开发网格 0／4／8／16／32 **不是**公认充分样本量，S08 才冻。

**允许信息：** 仅揭示预算内支持标签，写入 `support_digest`。一次获得的标签不按复用次数增加实验数。支持标签不得进入最终查询。不得把作者论文内部微调事后改称为本项目 B4。

**CO 视图：** 底层 CO + 授权 support 标签视图。无支持时摘要为空。

**终点与重复聚合：** 沿用底层 EC。单调校准通常保留组内顺序，故尺度改善与选优改善分别报告。

**候选池／统计单位：** 查询单位沿用底层；支持成本以真实实验／独立单位计。容量不足的来源单设预算面板，不把小来源从分母删去。

**主指标科学含义：** 相对零支持的决策收益或误差下降，并报告单位实验预算成本。

**适用输出：** 底层头不变。A-calibrated 仅限预登记低自由度同终点映射；输入 adapter／新头／内部参数拟合属 Track B。SimpleFixed 随机可叠本轴（有多候选组时）。

**资格／失败政策：** 无隔离证据则本轴不开放正式主张。同目标继续优化不得称为新位点泛化。

**分布与暴露：** `information_budget` 轴。划分未冻。

**拟支持 claim（提案）：** 「再测若干个支持位点值不值得。」无增益时保留负结果。

### 六个轴分列（B4）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | 沿用底层 |
| 基准 | `BM.S05.draft`（占位） |
| 分布 | 沿用底层 |
| 信息预算 | **本卡自身** |
| 赛道 | 校准 ≠ 新头学习 |
| 面板 | `unassigned`；小来源可单设预算面板 |

---

## 5. `S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime`

**状态：** 轴情景。材料收缩：TRIP 位置暂停；体内专表缺文件；TP53 名称级 8 行无 `peg_id`。

**预测对象：** 评价从 sensor／reporter 到内源、原代或体内时，匹配终点的预测或选择是否仍然有用。同设计配对 vs 新对象必须分开。功能恢复不得并入。

**固定项：** 可追溯的设计或配对关系；各自测量位置与协议；底层 DNA 精确编辑终点。

**可变项：** 实际物理位置、细胞／组织、递送、体内／原代条件。

**允许信息：** 实际受编辑位置与合格背景。禁止用另一位置染色质补齐。sensor 来源基因组坐标（如 TP53 `chr17:7578406`）不得代替整合位置。ePRIDICT／PrimeNet 缺位置 → `required_missing`／`unsupported_input`。

**CO 视图：** `CO.precise_edit_result.v1` 附加实际测量位置关系。R175H sensor vs 内源是不同观测（见第 14.3 节）。

**终点与重复聚合：** 允许分层引用 `EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0`、`EC.TP53.SENSOR_ENDOGENOUS.pairing_no_peg_id.v0`。暂停：`EC.PRIDICT2.SHEET12.TRIP_unverified_LUT.v0`、体内缺文件、D3 未重定量。内源与 reporter 分母／窗口不同则不同合同。预测列 `F.P2` sheet7 `PRIDICT2_0_editing_Score_deep_HEK` 隔离，不得填测量。

**候选池／统计单位：** 配对单位 = 完整 guide，不是 `Mutation` 名。sheet7 同行多细胞／reporter／内源是背景不同的观测，不是六个候选。

**主指标科学含义：** 配对迁移误差、排序保留或底层选择收益在目标环境中的保持程度。局部配对不外推跨实验室。不声称绝对尺度已统一。

**适用输出：** 底层 DNA 编辑头（须匹配迁移后合同）；ePRIDICT light／full 只挂位置／染色质轴，**不是** pegRNA 效率 MAE；PrimeNet 含表观变体在位置匹配时提案。不得与 PRIDICT2 分数相乘称原生。

**资格／失败政策：** 不预承诺原代／体内全开。名称级 TP53 线索不能认证精确设计配对。TRIP 位置任务暂停。缺实际位置则位置模型返回缺输入；序列任务仍可能适用。

**分布与暴露：** 本卡自身为 `regime`。ePRIDICT 轨道版本会改变输入（S03）。

**拟支持 claim（提案）：** 「文库高分候选推进到更昂贵原位验证是否仍有用。」有配对但尺度不一致时保留分层误差。

### 六个轴分列（B5）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | 沿用底层 DNA 精确编辑任务 |
| 基准 | `BM.S05.draft`（占位）；sheet7 与名称级 TP53 分列 |
| 分布 | **本卡自身** |
| 信息预算 | 沿用底层 |
| 赛道 | 位置模型缺轨道 → `unsupported_input` |
| 面板 | `unassigned` |

---

## 6. `S01.ST.B6.product_purity`

**状态：** 扩展登记。当前不建主任务。

**预测对象：** 预测指定产物类别比例、产物分布，或精确编辑纯度。

**固定项：** 产物定义、窗口、共同分母、类别完备性、检测范围。

**可变项：** 设计或任务允许的背景。物种仅作背景／迁移轴。

**允许信息：** 产物定义与设计序列；不得使用查询产物计数。

**CO 视图：** `CO.product_purity.v1`。可与 B1／B2 共享 `observation_id`，不重复计独立证据。

**终点与重复聚合：** TP53 D16 三类计数可使纯度从 `EC.TP53.D16.unfiltered_counts.v0` 重建，是否开放留给 S06。Feat8 **无类别计数**，不可反演纯度。LargeDel 未取，不发明产物真值。分母 0 → `abstain`，父输出仍保留。

**候选池／统计单位：** observation；共享身份不复制实验。

**主指标科学含义：** 匹配分母误差；完备分布可用逐类误差及总变差距离。当前不设主任务成功阈值。不得与精确效率、WT 强行组成概率三元组。

**适用输出：** 仅当模型输出同一读数分母下互斥三类，且任务定义为 `E/(E+I)` 时，可登记确定性派生。PRIDICT v1 三类头窗口仍 `required_missing`。PrimeNet valid／unedited／erroneous 权重损坏。DeepPrime 单头**永久不适合**当纯度代理。PRIDICT2 `W_mu (3,72)` 不得继承 v1 头名。

**资格／失败政策：** 当前不建主任务。不得把图 Task C 勾选写成已成立能力。不得由效率头变换制造纯度。

**分布与暴露：** 默认零查询产物计数。

**拟支持 claim：** 本步不提案正式纯度总榜。仅登记「若未来开放，须互斥同分母」。

### 六个轴分列（B6 纯度）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | `S01.ST.B6.product_purity` |
| 基准 | `BM.S05.draft`（占位） |
| 分布 | 物种仅背景／迁移 |
| 信息预算 | 默认零查询产物计数 |
| 赛道 | 新产物头学习归 Track B |
| 面板 | `unassigned`；专项不得缩小 B1／B2 主面板定义 |

---

## 7. `S01.ST.B6.offtarget_risk`

**状态：** 扩展登记。当前不建主任务。

**预测对象：** 在声明检测体系与搜索／验证预算下，预测**指定**候选脱靶位点的检出、排序或定量风险。发现是另一项任务。

**固定项：** 在靶设计、检测方法／限、验证资格、阴性搜索空间（若声称特异性）。

**可变项：** 候选脱靶位置或序列。

**允许信息：** 在靶设计与候选位点序列。未测位点不得填零风险。

**CO 视图：** `CO.offtarget.v1`。

**终点与重复聚合：** PE-tag／LargeDel PE 子集未取。PE-tag 是否与 Off 同合同仍隔离（`I.L1.OFF.PETAG`）。CHANGE-seq 等 Cas9 资源 ≠ PE 频率真值。

**候选池／统计单位：** 位点 × 在靶设计。仅在预选已知位点评分不代表全基因组发现率。

**主指标科学含义：** 验证集合上的 AP 或预登记 ROC-AUC。当前不设主任务承诺。

**适用输出：** `DeepPrime.Off_specified_site` 指定位点风险分数。不得由在靶效率头补造。PrimeDesign CFD 是 Cas9 特异性，对 PE 效率任务 `ignored_by_model`，也不得冒充本卡 PE 频率。

**资格／失败政策：** 缺阴性空间则不构造全基因组特异性。未验证位点不得当真阴性。不得把图 Task D 勾选写成能力证据。

**分布与暴露：** Off 暴露 ≠ 发现暴露。S03：除仓库宣布 PE2-off 五成员外多为 unknown。

**拟支持 claim：** 本步不提案正式脱靶总榜。

### 六个轴分列（B6 Off）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | `S01.ST.B6.offtarget_risk` |
| 基准 | `BM.S05.draft`（占位） |
| 分布 | 检测体系范围 |
| 信息预算 | 默认零查询脱靶读数 |
| 赛道 | 专项窄面板 |
| 面板 | `unassigned`；不得缩小主面板 |

---

## 8. `S01.ST.B7.scheme_or_ngRNA_selection`

**状态：** 扩展登记。四族实测无 ngRNA 列。PE3 是背景，不是科学终点。

**预测对象：** 在固定约束、允许产物集合和总实验预算下，选择或生成可改变规定组件的完整方案。

**固定项：** 允许产物集合与约束；总预算与成本规则；声明不可变的组件与背景。OptiPrime PBS=13 不能证明任意 PBS 优化。

**可变项：** 任务明文列出的组件（ngRNA、第二 pegRNA、辅助 dsgRNA 等）。

**允许信息：** 约束、允许产物、已测或可生成候选空间。未测方案不得用模型分冒充真值。

**CO 视图：** `CO.scheme_selection.v1`。Easy-Prime 四组件行不是四个候选。

**终点与重复聚合：** 联合方案必须有匹配的整体测量才进入离线真值。`EC.EASYPRIME.rawX.parse_unknown_no_raw.v0` 当前 blocked。

**候选池／统计单位：** 方案整体。计算设计数量不计为实验量。B7 的 k 是方案预算，不是 B1 的 k。

**主指标科学含义：** 同预算下方案级实测收益，相对随机／简单设计规则。生成器另出设计 ≠ 原请求成功。两条 guide 分数相乘 ≠ 联合效率。

**适用输出：** `DeepPrime.DeepPrime_generate`、`PRIDICT2.pegRNA_design_generate`、`OptiPrime.DESIGN_PE`、`OPED.design_or_web`、`PrimeDesign.rule_generate`、`EasyPrime.PE3_combo_and_generate`、可选 MinsePIE（若允许产物变化）。B1 existing 入口不得用生成替代已测池。

**资格／失败政策：** 无整体测量则只保留设计空间资源。图片 Task E 不构成本卡已经开放的证据。

**分布与暴露：** 生成空间 ≠ 训练成员。不得用生成条数当实验量。

**拟支持 claim：** 本步不提案正式方案总榜；只登记与 B1 成功键隔离。

### 六个轴分列（B7）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | `S01.ST.B7` |
| 基准 | `BM.S05.draft`（占位） |
| 分布 | 声明的组件空间 |
| 信息预算 | 未测方案无离线真值 |
| 赛道 | 生成策略评价 ≠ 效率模型评价 |
| 面板 | `unassigned` |

---

## 9. `S01.ST.INS.relative_insertion_abundance`

**状态：** 扩展登记，语义定稿。MinsePIE **只走本卡**。不为套进 B1／B2 改变测量含义。

**预测对象：** 预测或排序来源合同下的相对插入丰度。

**固定项：** 相对插入终点合同、分母与标准化链；靶点与文库尺度处理版本。

**可变项：** 插入序列、长度、同源臂与 pegRNA 设计。不同插入常改变最终产物 → 不是固定编辑 B1，除非明确允许产物变化并改走 B7。

**允许信息：** 插入序列、HA／PBS／spacer 等来源字段。MMR 仅当来源明确才编码；未知不得填 0。`F.MP.cell_line=rc` 不是细胞系。标签 z 的 mean／std 必须是声明对象，不得用查询集重算仍称零样本。

**CO 视图：** `CO.relative_insertion.v1`。

**终点与重复聚合：** `EC.MINSEPIE.RESULTS.percIns.v0` 与 `EC.MINSEPIE.SCREENDATA.percIns.v0` 同族不同视图，禁止行数相加。禁止与任何 B2 EC 共同 MAE。仿射变换不改变分母。`F.MP.percIns` 默认 `scoring_only`。

**候选池／统计单位：** `name × experiment × 相对合同`。位点覆盖与候选数量分别计数。四命名靶点不是全基因组 `locus_id`。

**主指标科学含义：** 相对单位误差或组内排序／选择收益。**不得用绝对百分点语言报告。** 需要绝对效率则另取实验数据。

**适用输出：** 仅 `MinsePIE.relative_insertion`（`percIns_z_pred`）。其他效率头不得改挂本卡，也不得把 percIns 改名为 B2 y。

**资格／失败政策：** 直接 B2 用途不成立（硬限制，不是缺文件）。缺失标准化链则阻断。`.sav`／ViennaRNA／结构参照种子 = `required_missing`。

**分布与暴露：** 修复背景可作为 B3 式叠加，但仍使用相对终点。S03：`test_size=0.3` seed=0，**不是**五折。相对插入标签 ≠ 绝对效率标签。

**拟支持 claim（提案）：** 「相对插入丰度是否可在声明轴上预测／排序。」不得写成绝对效率泛化。

### 六个轴分列（INS）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | `S01.ST.INS` |
| 基准 | `BM.S05.draft`（占位）；只 MinsePIE 相对终点 |
| 分布 | 修复背景可叠加，终点仍相对 |
| 信息预算 | 标签标准化拟合范围计入预算 |
| 赛道 | 目标标签拟合范围进入学习预算 |
| 面板 | `unassigned`；不进入 B2 面板 |

---

## 10–12. FUNC／SCREEN／CELL（收缩为扩展登记）

三项共同评价政策：P0 缺文件 → `unknown_missing_files`，**零发明观测**。不得用 D16 `corr_perc`、`PEGG_score` 或图勾选填补。本步不开放主分析，不提案正式 k／δ。模型侧不得为这些任务填默认真值。29 变体的 `scientific_task_attachments` 均未挂这三项。

| 卡 | 预测对象 | 阻断 | 统计单位 | 拟支持 claim |
|---|---|---|---|---|
| `S01.ST.FUNC` | 声明功能测定读数 | `BLK.TP53.NUTLIN`、Herger／PE7／CFTR 缺文件；HAP1 ≠ 原代 T | 供体不可平均消失 | 不开放 |
| `S01.ST.SCREEN` | 筛选富集／耗竭 | Nutlin 目录未缓存；不得写入 B1／B2 真值 | 筛选样本 | 不开放 |
| `S01.ST.CELL` | 携带目标编辑的细胞／克隆／植株比例 | UtPE 等分母未取；≠ 读段比例 | 细胞／愈伤／植株 | 不开放 |

### 六个轴分列（三项共用收缩模板）

| 轴 | 取值 |
|---|---|
| 科学任务 | 各自 `S01.ST.*` |
| 基准 | `BM.S05.draft`（占位）；当前无可物化观测 |
| 分布 | 功能／筛选压力／培养阶段是终点的一部分，不是 B2 可忽略背景 |
| 信息预算 | 不得用查询功能／筛选／细胞计数 |
| 赛道 | 若未来训练对应头，归 Track B 新变体 |
| 面板 | `unassigned`；不进入 DNA 精确编辑主面板 |

---

## 13. `S01.ST.R0.native_replay_access_check`

**状态：** 扩展登记。官方函数仍 blocked。静态输入可恢复 ≠ R0 通过。**不得宣称原生已复现。** S03 keys-only ≠ 复现。

**预测对象：** 在作者声明的输入、预处理、权重与输出头上重放原流程，核验平台接入是否忠实。

**固定项：** 作者材料、划分或预处理版本；真实历史暴露状态。工程核验名单 ≠ 正式科学母集。

**可变项：** 无科学可变项。任何输入结构或输出头改动都登记为新变体。

**允许信息：** 作者推理所允许的信息。公开测试若用于核验必须标记 `engineering_identity_only: true`，不得再称独立科学测试。

**CO 视图：** `CO.r0_native_replay.v1`。

**终点与重复聚合：** 可引用作者训练／发布标签作对照，例如 `EC.PRIDICT2.DIVERSE.library_precise_edit.v0`、`EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0`。R0 一致率不是 B1 科学 k。仅有论文总体相关系数不足以验收逐候选 adapter。PRIDICT2 拟合物理窗还是 train 窗 = unknown，不得挑相关更高者。

**候选池／统计单位：** 作者参考案例与公开测试成员。逐候选或逐作者声明单位的一致性，不是本项目独立查询单位。Feat8 `No.=1` Fold=Test 只可工程身份。

**主指标科学含义：** 接入忠实性（与作者参考的预测差异、排序／top-k 一致率、失败率），**不是**新位点泛化。

**适用输出：** 各变体原生头，按作者后处理顺序：`native_forward` → `ensemble_mean` → `native_inverse_transform` → 可选作者百分位查找 → 可选作者池内名次。`DeepPE.quantification_scripts` 仅本卡工程，不是 `DeepPE_score`。TFM／DP6／DP7 无材料不可评。

**资格／失败政策：** 装载失败、缺键、`strict=False` 掩盖的新层均不得标原生已复现。R0 成功不写入泛化主张。接入失败：该变体不进入对应正式比较，缺口留在分母。Feat8 Test 不能当 PRIDICT2 共同未见。

**分布与暴露：** 按真实历史暴露解释。S03 作者 test／逐 fold／完整集成／发布部署分列。五折平均不自动等于每行折外。默认 `run_ids=[0]` ≠ `--use_5folds`。

**拟支持 claim（提案）：** 「平台入口是否忠实于作者流程。」不是「模型在新位点泛化」。

### 六个轴分列（R0）

| 轴 | 本卡取值 |
|---|---|
| 科学任务 | `S01.ST.R0`：接入核验 |
| 基准 | 作者材料版本；平台占位 `BM.S05.draft`（freeze=S08） |
| 分布 | 按真实历史暴露，不混入新的未见泛化 |
| 信息预算 | 作者推理允许的信息 |
| 赛道 | 仅 Track A 冻结方法；改输入结构的重训是新变体 |
| 面板 | 工程核验名单 ≠ 正式科学母集 |

---

## 14. 真实样例验收（一个来源多任务、一个任务多来源）

与 A 并行：身份键听 A 快照；评价处置听本卡。普查计数不是已验收 N。不宣称 `task_eligible`。

### 14.1 `deletion_0` 两窗：同名 ≠ 同 construct；该窗 B1 无定义

| 项 | S04 代表事实 |
|---|---|
| 来源 | `SF.PRIDICT2.MATHIS2024`／sheet 2 |
| Name | `deletion_0` |
| barcode A | `ACGCCGCG`，物理窗以 `GGCGTTTA…` 起 |
| barcode B | `CCTCCAAA`，物理窗以 `GGAGGTTA…` 起 |
| 阻断 | `BLK.DIVERSE.NAME`；`BLK.DIVERSE.B1.FULLWIN` |
| 全表观察 | 完整 99 nt WT／产物窗对全部唯一；`n_groups_ge2=0` |

**B1：** 不得按 Name top-k。两 barcode 是两个 `construct_id`、两个 `decision_unit`（若组键按完整窗）。保守完整窗口上**没有**多候选组 → **该窗 B1 主指标无定义**。SimpleFixed 随机闭式同样无定义（不是序列缺件）。不得放宽侧翼凑组。

**B2：** 两条观测仍可分别做单候选预测（若终点识别为 `EC.PRIDICT2.DIVERSE.library_precise_edit.v0`）。换任务不合并 construct。

**`request_id`：** 物理窗 vs 训练窗是不同请求。`wide_initial_target` 与 `wide_initial_train` 对 `CGGTGCAT` 全部不同（独立观察 22956 对同名列）。不得挑相关更高者。

### 14.2 `peg_0`／`peg_2`：同变异名不足以并池；同一观测服务 B1 与 B2

| 键 | `peg_2` | `peg_0` |
|---|---|---|
| 设计文件 | `p53_design.csv` | 同文件 |
| HGVSp | R175H | R175H |
| `CorrectEdit_sensor` | 以 `GTCACAGCA…` 起 | 以 `CAGCACATG…` 起（另有 7 个不同 CE） |
| D16 R1 | aligned=1431，correct=23，`corr_perc=1.607268` | aligned=0，`corr_perc=0.0`；backsub `WT_perc_backsub=100` |
| `observation_id` | `obs.TP53.D16.R1.unfiltered.peg_2` | 零对齐观测存在，但 **B2 真值阻断**（`BLK.TP53.ZERO`） |
| PBS／RTT | PAM−：`PBS_RTT_5to3 == RTT+PBS` | PAM+：`rev(RTT)+rev(PBS)`（非 RC） |
| `PEGG_score` | 3.47 | 3.72；`scoring_only`，不是 y |

**一个来源多任务：** `obs.TP53.D16.R1.unfiltered.peg_2` 同时被 B2（单设计预测 `corr_perc`）与 B1（决策组成员）引用。正式组键听 A：`(WT_sensor, CorrectEdit_sensor)` × A549 × D16 未加 Nutlin × 同一 EC。A 独立观察（非已验收 N）：construct 键中 ≥2 `peg_id` 且出现在 D16 的组 3740；aligned>0 的组 3054。**见到多候选组 ≠ B1 基准已成立，也不是 S06 资格。** 同组另有 A 已见 `peg_4`／`peg_5`（PBS／RTT 不同、WT／CE 相同）→ 合法候选，不是新实验。R2／R3 是另两次观测、同一个 `candidate_id`。backsub 是 `requant_copy`，不可与 unfiltered 混组。

**DeepPrime `P_m`：** 60 nt `WT_sensor` = `ignored_by_model`；兼容 74 nt = `required_missing`。禁止 hg38 补侧翼。请求身份仍保留，输出为缺输入。

**不得：** 按 R175H 把 `peg_0` 并入 `peg_2` 组；把 `peg_0` 文件 0 当 `measured_zero`；用 `PEGG_score` 填 y。

### 14.3 R175H sensor vs 内源：名称行不是精确设计配对

| 项 | 值 |
|---|---|
| 文件 | `p53_sensor_endogenous.csv` `Mutation=R175H` |
| Sensor-D3 | 0.979819 |
| Endogenous-D3 | 0.094687 |
| 合同 | `EC.TP53.SENSOR_ENDOGENOUS.pairing_no_peg_id.v0` |
| 另有 | 无 `peg_id`；D3／D7 ≠ D16 |

**B5：** 这是名称级配对线索，不能认证精确设计配对，不能并入 `peg_2` 的 D16 组。sensor 与内源是不同 `observation_id`，不得互换效率真值。ePRIDICT／PrimeNet 不得用 `chr17:7578406` 冒充 sensor 整合位置。

**B1／B2：** 不得把这两行当成两个候选或同一观测的两个任务副本。

### 14.4 MinsePIE `percIns`：只挂 INS，不进 B2

| 项 | 值 |
|---|---|
| 文件 | `minsepie_screendata.csv` |
| 键 | `name=Gly4`，`axis_name=FANCF HEK293T`（S04 代表行写作 `FANCF_293T_PE2_3` 视图表而定） |
| `F.MP.percIns` | 1.875458… |
| 按 axis 重算 z | ≈3.232（声明对象上重算，禁止用查询集） |
| 合同 | `EC.MINSEPIE.SCREENDATA.percIns.v0` |
| 阻断 | `BLK.MINSEPIE.B2` |

**INS 卡：** 合法 y。相对单位误差或组内排序。

**B2 卡：** 资格为零（硬限制）。仿射变换、z 分数、百分比外观都不能进入 `MAE_g` 与 D16／Diverse／Feat8 的共同池。

**B1 卡：** 插入序列常改产物，全库不得当固定同一精确编辑组。

### 14.5 Feat8 `No.=1`：工程身份 ≠ 独立科学测试 ≠ PRIDICT2 新监督

| 项 | 值 |
|---|---|
| 文件 | `dp_DeepPrime_dataset_final_Feat8.csv` **只读首行，未复制全表** |
| 键 | `No.=1`，`Fold=Test` |
| `F.DP.Measured_PE_efficiency` | 9.89010989 |
| `WT74_On` | 长 74 |
| 合同 | `EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0` |
| 暴露 | PRIDICT2 Model B 使用全部 288,793 行**含**原 Test |

**R0：** 可作 `engineering_identity_only`。Test 列 ≠ 序列未见。

**B2：** 可分层挂 DeepPrime 自身合同族；**禁止**与 `corr_perc` 共同 MAE；**禁止**当 PRIDICT2 新监督／共同未见。

**输入等价类：** S04 另登记 Small 例 `No_test=1506` 与 `No_train=11` 可共享 WT74／几何而 y 不同 → 相同张量仍保留两条身份。

### 14.6 Diverse `ACGGGCAG`：同一 barcode 服务 B2 与 B3

HEK `HEKaverageedited=77.200…` 与 K562 `K562averageedited=38.131…` 是两条 `observation_id`、同一 `construct_id`（完整 99 nt 物理窗对，不是 Name，也不是 train 窗）。B2 分别预测；B3 把 HEK vs K562 登记为情景轴。不是两个独立来源族。

### 14.7 sheet7 首行：同设计不同位置是不同观测

K562 reporter=2.230256 vs 内源=13.694565。合同 `EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0`。B5 配对线索，不是已认证尺度统一，也不是六个候选。预测列 45.911586 隔离。

---

## 15. 评价卡如何处理 Diverse 0 组与 MinsePIE

### 15.1 Diverse 保守窗 0 多候选组

| 评价对象 | 处置 |
|---|---|
| B1 主指标 `best_measured_at_k`／相对随机增益 | **该窗无定义**。不是缺件，不是 `required_missing`。不得放宽侧翼、按 Name、按短窗重叠凑组 |
| SimpleFixed 随机闭式 `E[random_best_at_k]` | **同样无定义**（公式需要 `N_g≥k≥1` 的固定池） |
| SimpleFixed 散列／几何 | 无组则无组内次序可评 |
| B2 单候选 | 仍可分层审查（终点识别后）；HEK 空保持未测 |
| B3 HEK vs K562 | 引用已有观测当情景，不因此创造 B1 组 |
| PRIDICT2 生成器 | 走 B7；另出设计 ≠ 原 B1 请求成功 |
| 主候选身份 | 听 A：B1 主候选保留在「固定构建的已测选优」问题上，关掉的是 Diverse 选优路径，不是把 B1 降为扩展登记 |

### 15.2 MinsePIE ≠ B2

| 评价对象 | 处置 |
|---|---|
| B2 MAE／共同百分比池 | **禁止**。`BLK.MINSEPIE.B2` |
| INS 卡 | 唯一合法精确编辑以外的相对插入任务 |
| B1 | 插入常改产物，不进固定编辑组 |
| B7 | 仅当任务明确允许不同编码／产物时审查 |
| 输出头 | 只挂 `MinsePIE.relative_insertion`；不得把 percIns 改名后喂其他效率头的评分器 |
| results 与 screendata | 禁止行数相加 |
| z 分数 | 按声明 `axis_name`；禁止用查询集重算 |
| `cell_line=rc` | 不是细胞系，不得当 B3 细胞迁移成功 |

---

## 16. 跨任务依赖（评价侧）

| 共享 | 必须分列 | 禁止 |
|---|---|---|
| `obs.TP53.D16.R1.unfiltered.peg_2` 被 B1 与 B2 引用 | `task_id`／`request_id` 可以不同 | 当成两份独立实验支持 |
| Diverse HEK／K562 被 B2 与 B3 引用 | `regime` 轴不同 | 四个背景行数相加得新 guide |
| 同一测量的 unfiltered vs backsub | 两个 `observation_id`、两个 EC | 混组 B1 |
| 编码等价的两条 Feat8 行 | 两条 `candidate_id`／观测 | 按张量去重抬覆盖 |

B4 打开的支持标签若来自某观测，该观测不得在另一任务上同时作为最终 Q。本步只写规则，不冻划分。

---

## 17. 本步刻意未做

- S06 来源×任务资格表、七表、`task_eligible=true`
- S08／S10 的 k／δ／划分／U_m／共同面板冻结
- adapter 实现、正式查询、原生复现宣称
- 改写已存在的 `projection_contracts.yaml` 等文件
- 把工程试跑升格正式母集
- 为 TFM／DP6／DP7 填接口或预接入 B2／B6

**C1／C2 decision：仅提案或未验证。**
