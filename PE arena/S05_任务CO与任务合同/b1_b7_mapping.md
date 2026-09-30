# B1–B7／R0 映射（S05 正式交付）

- 日期：2026-09-23。Agent C 整合。B1–B7 映射、主候选／收缩、失败出口 **听 A**。变体挂接见 `投影合同.md` 第 10 节，仅为提案。
- 草稿：`_drafts/A/b1_b7_mapping.md`。
- decision：**提案 / 未验证**。
- 任务族索引 ≠ 实例主键。`scientific_task_id` 已定稿语义；`benchmark_id=BM.S05.draft`；`panel_id=unassigned`。k／δ freeze=S08。
- Track A／Track B ≠ B1–B7 ≠ B-data／B-method／B-feature。图片 Task A–E 只是浏览别名。

| 任务族索引 | 已定稿 scientific_task_id | task_spec_id | S01 状态 → S05 语义 | 相对 S01 收缩了什么 | 关键边界 |
|---|---|---|---|---|---|
| B1 | `S01.ST.B1.exact_edit_candidate_selection` | `S05.TS.B1.exact_edit_candidate_selection` | 主候选，语义定稿 | **路径收缩：** Diverse 保守完整窗口 B1 **无定义**（本步独立观察 `n_groups_ge2=0`），不得放宽侧翼。主候选身份保留。TP53 组键本步见到 ≥2 `peg_id`（独立观察，非已验收 N），但仍单基因 | MinsePIE 不进；ngRNA 改 B7 |
| B2 | `S01.ST.B2.matched_endpoint_precise_edit_prediction` | `S05.TS.B2.matched_endpoint_precise_edit_prediction` | 主候选，语义定稿 | **来源收缩：** MinsePIE 不进 B2。跨不相容 EC **禁止共同 MAE**（S01 已禁，本步用真实 EC 落地） | ClinVar ≠ PRIDICT2 新监督/共同未见；74 nt 不迁就模型 |
| B3 | `S01.ST.B3.cross_cell_editor_source_regime` | `S05.TS.B3.cross_cell_editor_source_regime` | 轴情景 | FineTune 缺映射暂停「已覆盖」。HEK vs K562 明确为轴、不是新终点 | HAP1 ≠ 原代 T |
| B4 | `S01.ST.B4.fixed_support_information_budget` | `S05.TS.B4.fixed_support_information_budget` | 轴情景 | 无冻结支持成员 | 不是第三条赛道 |
| B5 | `S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime` | `S05.TS.B5.sensor_to_endogenous_or_in_vivo_regime` | 轴情景 | **材料收缩：** TRIP 位置暂停；体内专表缺文件 | 名称级 TP53 8 行无 peg_id |
| B6 | `S01.ST.B6.product_purity` | `S05.TS.B6.product_purity` | 扩展登记 | LargeDel 未取，不发明产物真值 | 不得由效率头变换制造纯度 |
| B6 | `S01.ST.B6.offtarget_risk` | `S05.TS.B6.offtarget_risk` | 扩展登记 | PE-tag 未取 | Cas9 资源 ≠ PE 频率 |
| B7 | `S01.ST.B7.scheme_or_ngRNA_selection` | `S05.TS.B7.scheme_or_ngRNA_selection` | 扩展登记 | 四族无 ngRNA 实测列。MinsePIE 产物变化若被允许才审本卡 | PE3 是背景；PBS=13 |
| INS | `S01.ST.INS.relative_insertion_abundance` | `S05.TS.INS.relative_insertion_abundance` | 扩展登记，语义定稿 | 不为套进 B1/B2 改测量含义。同名 Gly4 可对应不同插入 | percIns ≠ B2 |
| FUNC | `S01.ST.FUNC.functional_recovery` | `S05.TS.FUNC.functional_recovery` | **收缩为扩展登记** | 因缺文件从「可审查晋升」锁死为占位 | 不发明观测；HAP1 ≠ 原代 T |
| SCREEN | `S01.ST.SCREEN.enrichment_or_dropout` | `S05.TS.SCREEN.enrichment_or_dropout` | **收缩为扩展登记** | Nutlin 未缓存 | 不得写入 B1/B2 真值 |
| CELL | `S01.ST.CELL.edited_cell_fraction` | `S05.TS.CELL.edited_cell_fraction` | **收缩为扩展登记** | UtPE 等分母未取 | ≠ 读段比例 |
| R0 | `S01.ST.R0.native_replay_access_check` | `S05.TS.R0.native_replay_access_check` | 扩展登记 | 官方函数 blocked；**不宣称原生已复现** | 公开测试只可工程身份 |

插入专项在套件中明确标为 INS。索引可扩展，科学终点保持独立。

## 主候选收缩一句话

- **B1 主候选**没有被取消；被取消的是「Diverse 保守完整窗口已经构成选优基准」这一路径。TP53 双视图可引用，资格留给 S06。
- **B2 主候选**没有被取消；被取消的是「MinsePIE percIns 作为绝对效率」以及「跨不相容 EC 共同 MAE」。

## 与 B 投影／评价卡的并置（保留，不删）

- **B1 主候选 vs Diverse 路径关闭：** 听 A——主候选保留、该窗无定义，不降为扩展登记。B 的 `PRIDICT2.deeppridict` 对 B1 记「窗无定义」，与 A 一致。随机闭式同样无定义。
- **TP53 双视图：** A 独立观察见到 ≥2 peg 组（3740／3054，非已验收 N）。B 评价卡用 `peg_2` 共享 B1+B2。正式听 A 组键；组数不是资格；不得写成 B1 基准已成立。
- **MinsePIE ≠ B2：** 听 A 与 B。变体只挂 `S05.TS.INS.*`。
- **FUNC／SCREEN／CELL：** A 因缺文件锁为扩展登记占位。B 未挂 29 变体。正式保持扩展、零发明观测。
- 工程试跑名单（DeepPrime、PRIDICT2.0、简单固定参照）**不是**正式模型母集。
