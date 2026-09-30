# 歧义、阻断与 A/B 绑定（S04 正式）

- 日期：2026-09-23。Agent C 收束。阻断／科学歧义听 A；模型隔离项听 B。冲突不删。
- decision：提案 / 未验证。
- 关键身份 / 产物 / 分母错误：**阻断相关对象**，不用大量格式正确字段平均稀释。
- 猜测不得算新信息。无法确定的事实**不**用通用默认值填模型接口。接口匹配 ≠ 科学兼容。

B 起草时 A 正式目录未落盘。下表用 A 的 `endpoint_contract_id`／`BLK.*`／`AMB.*` **绑定** B 的 `I.L1.*`。

## 0. 对照表：`I.L1.*` ↔ A 对象／合同／阻断

| B `I.L1.*` | A 绑定 | 正式裁定 | 模型侧做法 |
|---|---|---|---|
| `I.L1.WINDOW.PRIDICT2` | `AMB.WINDOW.TRAIN`；`F.P2.wide_initial_target` vs `F.P2.wide_initial_train`；`EC.PRIDICT2.DIVERSE.library_precise_edit.v0` | 两列分存；R0 窗口身份 unknown | 禁止按列名合并；不得挑相关更高者 |
| `I.L1.GROUP.DIVERSE` | `BLK.DIVERSE.B1.FULLWIN`、`BLK.DIVERSE.NAME` | 保守完整窗口 0 多候选组（硬限制）；同 Name ≠ 同 construct | 不按名称 top-k；随机参照无组则公式无定义 |
| `I.L1.DIR.TP53` | A 方向公式（Gould 设计表已核回） | 听 A：`+ → rev(RTT)+rev(PBS)`（非 RC），`− → RTT+PBS`。**不推广**。已核回方向 ≠ 任务已成立 | 只消费已核回 5'-to-3' RNA；adapter 不重猜；禁止故意反转当对照 |
| `I.L1.74NT.TP53` | A 74 nt 降级；`WT_sensor` 恒 60 nt | **听 A**：DeepPrime 兼容 74 nt 产物本步未恢复；hg19 reconstructed | `required_missing`；禁止 hg38 补侧翼 |
| `I.L1.EP.FEAT8` | `EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0` vs `EC.TP53.D16.unfiltered_counts.v0` | 两合同已提案，仍不可共同 MAE；Feat8 无类别计数 | 原生标签只服务 R0/同源合同 |
| `I.L1.EP.MINSEPIE` | `BLK.MINSEPIE.B2`；`EC.MINSEPIE.RESULTS.percIns.v0` | 相对丰度 ≠ B2（硬限制） | 只挂 `S01.ST.INS` |
| `I.L1.ZERO.D16` | `BLK.TP53.ZERO` | 定义未知／无覆盖；backsub WT%=100 不是实测全 WT | 评分器不填零；不是 `measured_zero` |
| `I.L1.TRIP.LUT` | `BLK.TRIP.LUT`；`EC.PRIDICT2.SHEET12.TRIP_unverified_LUT.v0` | 暂停位置／染色质转换 | 位置缺失 → `missing_input`，不借轨道 |
| `I.L1.PAIR.SHEET7` | `EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0` | 配对未认证；预测列隔离 | 分层保留 |
| `I.L1.OPED.BED` | `EC.OPED.BED.parse_unknown_no_raw.v0`；`BLK.OPED.RAW` | 无 raw，不编行 | `required_missing` |
| `I.L1.EASYPRIME.RAWx` | `EC.EASYPRIME.rawX.parse_unknown_no_raw.v0` | 四行 ≠ 四候选；文件未取 | blocked |
| `I.L1.CLINVAR.OBJ` | `BLK.CLINVAR.JOINT_UNSEEN` | ClinVar 不能当 PRIDICT2 新监督／共同未见 | 暴露记账，不升新 N |
| `I.L1.TFM` | （A 无新材料） | 听 B 与 S03 | U01–U12 unknown |
| `I.L1.DP67` | （A 无新裁定） | 听 B：不得继承 74 nt | 全部 `required_missing` |
| `I.L1.OPTIPRIME.PBS13` | A 硬限制 PBS=13；本步无 OptiPrime 测量表 | 硬限制不是缺下载 | 任务不得扩成任意 PBS |
| `I.L1.PRIMENET.MUT_EPI` | A 无新裁定 | 保留 B 隔离 | 表观填 0 forbidden |
| `I.L1.DEEPPE.WINDOW` | A 无新裁定 | 保留 B 隔离 | 不得填 74/99 nt |
| `I.L1.OPTIPRIME.CTX` | A 无新裁定 | 保留 B 隔离 | 文件名 forbidden |
| `I.L1.OFF.PETAG` | A 无新裁定 | 保留 B 隔离 | 指定位点 ≠ 发现 |
| `I.L1.PRIDICT2.W_MU3` | A 无新裁定 | 保留 B 隔离 | 不继承 v1 头名 |

Feat8 效率 0 **不是**上表 `I.L1.ZERO.D16`。见 `AMB.DP.ZERO`。

## 1. 阻断（相关对象暂停；听 A）

| ID | 对象范围 | 原因 | 证据等级 | 后果 |
|---|---|---|---|---|
| BLK.TRIP.LUT | sheet12 全部位置/染色质真值 | 有 barcode+chr+pos，但不能认证完整实际整合 LUT | reconstructed 风险 + S03 冲突 | 暂停 TRIP 位置转换；PE 效率列可保留为「表内 native_label」 |
| BLK.P0.MISSING | Herger / PE7 / CFTR / UtPE / Ferreira / LargeDel | 登录号已冻，文件未取 | source_explicit 缺件 | `unknown_missing_files`；不发明序列/分母 |
| BLK.TP53.NUTLIN | FUNC/SCREEN 标签 | Nutlin 目录未缓存 | source_explicit | 暂停；禁止 PEGG_score / D16 填补 |
| BLK.TP53.ZERO | 零对齐 peg 的效率真值 | 文件 0 与 `WT_perc_backsub=100` 无测量信息 | 独立抽查 peg_0 + 全表计数 | 阻断这些 observation 的 B2 真值，不删除设计行 |
| BLK.MINSEPIE.B2 | 全部 percIns → 绝对效率 | 相对丰度分母不同 | source_explicit 终点 | 不挂 `S01.ST.B2` |
| BLK.CLINVAR.JOINT_UNSEEN | Feat8 当作 PRIDICT2 新监督/共同未见 | 原生复用边 R015 | source_explicit | 永久 derived |
| BLK.DIVERSE.B1.FULLWIN | 按完整 99 nt 窗口组 B1 | 本轮观察 0 个多候选组 | 独立复算 | 不宣称 B1 组池；硬限制不是缺下载 |
| BLK.DIVERSE.NAME | 按 Name 合并 construct | `deletion_0` 两 barcode 窗口不同 | source_explicit 样例 | 阻断该 Name 级 construct |
| BLK.FINETUNE.RUNMAP | DeepPrime FineTune 跨条件已覆盖 | 无 run 映射 | unknown | 暂停 |
| BLK.OPED.RAW / CLINVAR.VCF / EASYPRIME.RAWX | 三个解析案例实例 | 无 raw 文件 | unknown | 不编行 |
| BLK.FASTQ | 作者定量复现 | 未下载 SRA；MinsePIE 无 SRA | source_explicit | 不得假装已复现 |
| BLK.SHEET7.PRED | 预测列当内源/reporter 测量 | 同 sheet 混列 | source_explicit | 隔离预测列，不阻断测量列 |

## 2. 歧义（可识别，不静默转换；听 A，并保留 B 模型项）

| ID | 字段 | 歧义 | 处置 |
|---|---|---|---|
| AMB.WINDOW.TRAIN | `wide_initial_target` | 正式表物理窗口 vs splits 同名训练窗口 | 分列；禁止按名合并；R0 拟合窗 unknown |
| AMB.RTPBS.DIR | `PBS_RTT` vs `RT-PBS` vs `PBS_RTT_5to3` | 书写方向、是否 RC、是否含 linker | 来源专用规则；Gould 正链是 **rev 不是 RC** |
| AMB.EDITPOS | `edit_position` / `Edit_pos` / `Editing_Position` / `distance_to_nick` | 0/1 基准、参考 vs 产物 | 保留区间；不合并标量 |
| AMB.CELL.RC | MinsePIE `cell_line=rc` | 像细胞系 | 结合 experiment → barnacle RC 对照 |
| AMB.CELL.OPTI | A549 文件名 Opti | 像 OptiPrime | 保持 `SF.DEEPPRIME` |
| AMB.DP.ZERO | Feat8 效率 0 | 实测零 vs 过滤后零 vs 未覆盖 | 保持 native 0，状态 `unknown_denominator`。**不要**与 `BLK.TP53.ZERO` 合并 |
| AMB.SENSOR.ENDO | TP53 8 变异名 | 无 peg_id | 不可当成 8 条设计 |
| AMB.D3.CLASS | endogenous 分类 0–7 | 数字码语义未在本步解码 | 不重定量 |
| AMB.SHEET12.POS | TRIP position | 整合 vs 源基因组 | 未认证前当 ambiguous 坐标 |
| AMB.SPACER20 | PRIDICT2 spacer 20 vs 19 nt 注释 | 额外 G | 保留 20 nt；特征规则另列 |

## 3. 信息损失（为统一表示将发生的损失；本步不执行损失性扁平化）

- DeepPrime `Edited74_On` 掩码丢掉完整产物序列。
- Diverse 发布百分比丢掉类别计数，无法在三种分母间换算。
- MinsePIE 相对量无法反演单细胞绝对效率。
- TP53 `CorrectEdit_sensor` 不能从 oligo 连续切出；丢掉「oligo 即产物 amplicon」的错误捷径。
- 若按列名连接 PBS_RTT 与 RT-PBS，会静默反转 RNA。
- 若用 hg38 补 TP53 侧翼凑 74 nt，会改对象。

## 4. 解析失败 / 未做

- 启发式 74 nt ≠ DeepPrime WT74 对齐失败：未尝试逐条比对 Feat8（禁止把 Feat8 物化进 S04，且定义不同）。正式保持 `required_missing`。
- D3 全表分类与 guide 连接：未做。
- sheet7 146 行与 Diverse barcode 的设计级连接：未认证。
- OPED 帮助文字 vs 示例冲突：无运行示例，失败保持 unknown。
- R0 官方函数：全部学习器仍 blocked → 不知 PRIDICT2 拟合窗、不知 Genet exp−1 vs softplus 哪条是所用检查点原生、不知 decoder 三维名称。

## 5. 硬限制（不是缺件）

Diverse 保守完整窗口 0 多候选组；MinsePIE ≠ B2；ClinVar 不能当 PRIDICT2 新监督/共同未见；TP53 单基因；OptiPrime PBS=13（本步无 OptiPrime 测量表）；Herger HAP1 ≠ 原代 T。

## 6. 模型侧已相对清楚、不交第一层冒充对象的事项（听 B）

- Genet `select_cols` 列名 vs 训练 `dp_utils_data.select_cols` / `mean.csv` vs `mean_231124.csv`
- Genet `exp(mean)-1` vs 论文 softplus
- PRIDICT2 默认 `run_ids=[0]` vs `--use_5folds`
- S03 keys-only ≠ `load_state_dict` ≠ 原生复现
- 个人克隆 ≠ PE Arena 冻结仓

这些是入口合同，不是源科学对象。

## 7. 未决项（并置差异，不删）

1. D16 `peg_0` 状态码：A `undefined_no_coverage` vs B `not_measured`（及 `failed_experiment_or_quant` 覆盖零深度）。都不是实测零。
2. R1 零对齐口径：A unfiltered 6386 vs backsub/设计 5934；B 常写 5934。正式分列。
3. 12445：A 敏感性观察 vs B 记筛选分母。正式：独立观察，非已验收。
4. Feat8 合同已提案 vs B 原「尚未冻结」：正式合同存在但不可反演三类分母。
5. `I.L1.PRIMENET.MUT_EPI` / `DEEPPE.WINDOW` / `OPTIPRIME.CTX` / `OFF.PETAG` / `PRIDICT2.W_MU3` / `DP67`：A 无新裁定，B 隔离保留。
