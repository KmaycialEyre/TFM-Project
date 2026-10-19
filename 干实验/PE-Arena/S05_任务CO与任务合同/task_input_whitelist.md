# 任务输入白名单（S05 正式交付）

- 日期：2026-09-23。Agent C 整合。`P_m` 可编码字段与四态提醒 **听 B**。科学 `scoring_only`／`forbidden` **听 A**（`input_and_label_permissions.md`）。
- 草稿：`_drafts/B/task_input_whitelist.md`。
- decision：**提案 / 未验证**。落地 S01 `预测前信息边界.md` 的 `availability` 到 **S04 字段名／`F.*`／CO 名**。
- 完整来源 CO 可以含结果；传给模型的是任务白名单投影。S01 黑名单本步**不放宽**。
- 忽略 ≠ 缺必需。白名单字段仍可被某变体 `ignored_by_model`。

**C 分工：** 不得把 A 的标签列改写成 `encoded`。E1／S04 硬限制（74 nt、ClinVar 复用、两种「零」、双窗口）写入本白名单例外表。

本表约束 `P_m(CO)` 允许读取的科学事实；变体四态见 `投影合同.md`。

原则：完整来源 CO 可以含结果；传给模型的是任务白名单投影。预测时可得性按「实验开始前能否合法取得」判断，不按「磁盘上是否和标签同文件」判断。S01 黑名单本步**不放宽**。来源专用例外必须显式写出；未批准的例外保持 forbidden／scoring_only。

`availability`：`pre_prediction` / `support_budget` / `scoring_only` / `forbidden`。  
投影四态：`encoded` / `routing_only` / `ignored_by_model` / `required_missing`。  
忽略 ≠ 缺必需。白名单字段仍可被某变体 `ignored_by_model`。

---

## 1. 预测前可编码（`pre_prediction`）→ S04 落地

| S01 字段／CO 提案 | S04 字段或对象 | 进入 `P_m` 的条件 | 变体提醒 |
|---|---|---|---|
| `observation_id` / `request_id` / `design_id` / `candidate_id` / `decision_unit_id` | S04 对象类型；`construct_id` 听 A | 身份对齐；本身不含标签 | SimpleFixed 随机只读 N、k；散列读 ID |
| `CO.design.spacer` | `F.P2.spacer`（20 nt 含额外 G）；DeepPrime 由 74 nt `target[24-spacer_len:24]` 派生 | 合成形式，不得改成 19 后强行通过 | TFM／DP6／DP7：`required_missing` |
| `CO.design.pbs_5to3_rna` / `rtt_5to3_rna` / `extension_5to3` | `F.TP53.PBS`（展示向）；`F.TP53.PBS_RTT_5to3`（Gould：`+ → rev(RTT)+rev(PBS)`，`− → RTT+PBS`，非 RC）；`F.P2.Extension_seq`；Feat8 `RT-PBS` 命名 | 已有候选评分必须保留实际片段；禁止只按列名交换拼接 | 展示列直接拼接会错正链；故意反转禁止当对照 |
| `CO.design.scaffold` | 方法级明确 scaffold；猜测则 unknown | 不得静默填实验室习惯 | 四族实测无独立 scaffold 列时保持 unknown |
| `CO.design.nicking_guide` | 四族实测无 ngRNA 列 | PE2：设计不适用，**不得填距离 0**；PE3／B7：真实组件才编码 | Easy-Prime PE2 vs PE3 分变体 |
| `CO.edit.type_len_pos` | `F.DP.Edit_pos`；`F.P2.Editing_Position`；`F.TP53.distance_to_nick`；`F.DP.RTlen` / `F.P2.RTTlength` / `F.TP53.RTT_length` | 坐标系必须声明；禁止标量合并 | DeepPrime `edit_len`∈{1,2,3} 超范围 = `unsupported_input`，不得截短 |
| `CO.construct.sensor_wt_window` / `sensor_edited_window` | TP53 `WT_sensor`（恒 60 nt）、`CorrectEdit_sensor`（完整产物不是 oligo 连续子串） | 构建身份；**不是** DeepPrime 74 nt | DeepPrime 对 TP53 74 nt = `required_missing`；禁止 hg38 补侧翼 |
| `CO.construct.physical_reporter_window` | `F.P2.wide_initial_target` | 物理 99 nt；缺该视图 ≠ 自动全不合格 | `pridict2_predict.py` 读字面列名 |
| `CO.construct.training_input_window` | `F.P2.wide_initial_train`（另存 Diverse 的 `wide_initial_target` 是此视图） | 与物理窗分列；R0 拟合窗 unknown | 不得挑相关更高者 |
| `CO.construct.barcode_or_flank` | Diverse barcode 行主键；窗口内生物侧翼 | 写入序列的侧翼可随窗口编码；**技术连接条码**见 forbidden | 身份键 ≠ 来源类别特征 |
| `CO.target_edit.intended_allele` | `target_edit_id`；预期产物序列 | 设计目标，不是测序观察 | B1 禁用会改产物的自动共编辑 |
| `CO.locus.reference_coord` | `target_locus_id`；TP53 `chr17:7578406` 为参考坐标 | 可作溯源；空值不得聚成全球位点 | 不得冒充 TRIP 整合 |
| `CO.locus.actual_integration_coord` | sheet12 chr+pos；`BLK.TRIP.LUT` | 仅已核实实际受编辑位置 | ePRIDICT／PrimeNet 缺则 `required_missing`，不借轨道 |
| `CO.context.cell_editor_mmr_delivery` | `context_id`；`F.MP.cell_line`（`rc` 不是细胞系）；`F.DP.PE2_PEmax`；`F.DP.A549_Opti_filename` ≠ OptiPrime | 实验前背景；常为 `routing_only` | 禁止文件名捷径；禁止按测试表现挑头 |
| `planned_measurement_time` | OptiPrime 时间参数 | 计划时长；缺失不得把代码默认值当观测时长 | 资产缺则 `required_missing` |
| `chromatin_track_values` | ePRIDICT 多尺度窗；PrimeNet DNase／甲基化 | 预测前可取得且细胞／装配／位置匹配 | 填 0 冒充无信号 forbidden；light 不得冒充 full |
| `native_feature_vector` / 上游分数 | DeepPrime 24 维 Tm／MFE／GC／DeepSpCas9；PRIDICT2 Tm／DeepCas9；MinsePIE feat_core | 完整方法一部分；须对齐 mean/std **文件名** | 缺失 Tm／MFE 不得填 0；ViennaRNA 未核 = `required_missing` |
| `public_sequence_descriptors` | 由已恢复序列确定性计算的长度／GC／同聚物 | 算法不读查询标签分布 | SimpleFixed 几何；S08 区间未冻 |
| 插入模板 | MinsePIE `insertion` | 变长插入是设计 | 不同插入常改产物 → 不是固定编辑 B1 |

**确定性派生不算新增知识。** GC／Tm／MFE／spacer 切片按原生定义重算；可逆部分独立反查。不得因此删除独立观测。

---

## 2. 默认 forbidden（推理不可见）

落地到 S04 时，下列**即使与序列同表**也不得进入 `P_m` 特征或路由捷径。

| S01 字段 | S04 落地 | 禁止原因 |
|---|---|---|
| `source_family_id` / `library_family_id` | `SF.PRIDICT2.MATHIS2024` 等 | 来源可分性 ≠ 生物效应；lineage 可持有 |
| `filename_or_paper_name` | `F.DP.A549_Opti_filename`；OptiPrime `stem.split` | 文件名路由 forbidden |
| `train_test_index` / `author_fold_id` / `split_role` | Feat8 `Fold=Test`；PRIDICT2 splits 角色 | 划分是协议；Test 列 ≠ 独立科学测试 |
| `source_row_id` | Feat8 `No.` 仅技术行键 | 易成捷径；保留身份但不进特征 |
| `technical_demultiplex_barcode` | 仅连接用条码 | 与窗口内生物侧翼分开 |
| `sample_or_batch_name` | 实验室／批次名 | 应用语义化 `context_id` |
| `test_set_percentile` | 在 PE Arena 测试集重算百分位 | 作者百分位 CSV 仅查找，不得重定义 |
| `post_hoc_topx_filter` | Easy-Prime `topX` | 已筛选池 ≠ 完整 B1 池 |
| `full_source_result_table` | 带效率列的补表整表挂载 | 标签回流 |
| `query_pool_mean_or_variance` | 用查询集重算 MinsePIE z 或全局 z-score | 隐藏标签／transductive |
| 图勾选／推荐统一列 | TFM 文献建议列 | `not_imported_from_figure` |

S04 已标明的预测列：`F.P2.PRIDICT_pred`（`PRIDICT2_0_editing_Score_deep_HEK`）= `prediction_column`，**forbidden 当 y，也 forbidden 当默认特征**（仅 R0 历史重放可按原生入口重跑，不把表内预测列回灌）。

---

## 3. scoring_only（评分器／真值物化器）

| S01 字段 | S04 落地 | 可否当预测输入 |
|---|---|---|
| `intended_efficiency_label` | `F.DP.Measured_PE_efficiency`（`EC.DEEPPRIME.CLINVAR.*`）；`F.P2.HEKaverageedited`（`EC.PRIDICT2.DIVERSE.*`）；`F.TP53.corr_perc`（`EC.TP53.D16.*`） | 否 |
| `product_purity_label` / 三类计数 | Feat8 **无类别计数**，不可反演纯度 | 否；不得由单头效率补造 |
| `off_target_label` | 指定位点读数（Off 合同未冻） | 否 |
| 相对插入标签 | `F.MP.percIns`（`EC.MINSEPIE.*.percIns.v0`） | 否；且不得改名为 B2 y |
| `allele_counts` / `read_depth` | D16 WT／correct／aligned；零对齐 `BLK.TP53.ZERO` | 否；`peg_0` 不是 y=0 |
| `plasmid_or_negative_control_counts` | TP53 质粒对照 | 否；定义真值，不自动成特征 |
| `background_corrected_label` | D16 backsub；`WT_perc_backsub=100` 不是实测全 WT | 否 |
| `replicate_aggregated_label` | 重复聚合版本 | 否 |
| `measurement_id` | 混池一次测序 | lineage 可保存；禁止当特征 |
| `sealed_query_truth` | 最终 Q | 只交评分器 |
| `eligibility_flags` | 资格本身 | 进入模型 = 用规则答案预测 |
| `CO.measurement.endpoint_contract_id` | `EC.*` | **引用合同身份**可出现在请求元数据（`routing_only`／评分）；**数值标签** scoring_only |
| 设计启发式 | `F.TP53.PEGG_score` | 不是 y；几何参照另走 SimpleFixed |

测量对照用于定义真值时保留公式与顺序，不因此获得 `pre_prediction`。

Feat8 0（`AMB.DP.ZERO`，`unknown_denominator`）与 D16 零对齐（`BLK.TP53.ZERO`）分列，评分器不填零。

---

## 4. 预算另计（`support_budget`）

B4 打开的是**定量支持成员**，不是整张结果表。支持标签、同终点校准、上下文检索必须写入 `support_digest`，计入预算。无支持时摘要为空。作者文库百分位查找绑定发布 CSV，不是当前测试池统计。

MinsePIE 标签 z 的 mean/std 必须是声明对象，不得用查询集重算仍称零样本。

---

## 5. 本步批准／不批准的来源例外

| 例外 | 裁定 |
|---|---|
| Gould 方向公式只用于 `SF.TP53.GOULD2024` 已核回设计表 | 批准为该源 `pre_prediction` 转换；不推广；已核回 ≠ 任务已成立 |
| PRIDICT2 两窗分列，R0 未跑 | 两列均可作为**候选输入视图**，但一次 `request_id` 必须声明读哪一列；不得按相关选列 |
| DeepPrime 对 TP53 用 hg38 补 74 nt | **不批准** |
| ClinVar 作 PRIDICT2 新监督 | **不批准**（`BLK.CLINVAR.JOINT_UNSEEN`） |
| MinsePIE `mmr=0` 填未知背景 | **不批准** |
| PrimeNet 表观未知填 0 | **不批准** |
| OptiPrime 文件名解析背景 | **不批准**为默认预测输入 |
| TFM 推荐统一输入 | **不批准** |

未调查：PrimeNet mutated 表观是否仅为预测前坐标映射；作者原生特征是否已含标签统计；OptiPrime 回退因子语义。关闭前不得按「图上有该列」放行。
