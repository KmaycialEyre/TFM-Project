# 歧义、信息损失、失败与暂停转换（S04.4 / S04.10）

- 日期：2026-09-23。Agent A。decision：提案 / 未验证。
- 关键身份 / 产物 / 分母错误：**阻断相关对象**，不用大量格式正确字段平均稀释。
- 猜测不得算新信息。

## 1. 阻断（相关对象暂停）

| ID | 对象范围 | 原因 | 证据等级 | 后果 |
|---|---|---|---|---|
| BLK.TRIP.LUT | sheet12 全部位置/染色质真值 | 有 barcode+chr+pos，但不能认证完整实际整合 LUT | reconstructed 风险 + S03 冲突 | 暂停 TRIP 位置转换；PE 效率列可保留为「表内 native_label」，不得当基因组位点任务 |
| BLK.P0.MISSING | Herger / PE7 / CFTR / UtPE / Ferreira / LargeDel | 登录号已冻，文件未取 | source_explicit 缺件 | `unknown_missing_files`；不发明序列/分母 |
| BLK.TP53.NUTLIN | FUNC/SCREEN 标签 | Nutlin 目录未缓存；`pe_screening_tree.html` 是错误仓库树 | source_explicit | 暂停；禁止 PEGG_score / D16 填补 |
| BLK.TP53.ZERO | 零对齐 peg 的效率真值 | 文件 0 与 `WT_perc_backsub=100` 无测量信息 | 独立抽查 peg_0 + 全表计数 | 阻断这些 observation 的 B2 真值，不删除设计行 |
| BLK.MINSEPIE.B2 | 全部 percIns → 绝对效率 | 相对丰度分母不同 | source_explicit 终点 | 不挂 `S01.ST.B2` |
| BLK.CLINVAR.JOINT_UNSEEN | Feat8 当作 PRIDICT2 新监督/共同未见 | 原生复用边 R015 | source_explicit | 永久 derived |
| BLK.DIVERSE.B1.FULLWIN | 按完整 99 nt 窗口组 B1 | 本轮观察 0 个多候选组 | 独立复算 | 不宣称 B1 组池；硬限制不是缺下载 |
| BLK.DIVERSE.NAME | 按 Name 合并 construct | `deletion_0` 两 barcode 窗口不同 | source_explicit 样例 | 阻断该 Name 级 construct |
| BLK.FINETUNE.RUNMAP | DeepPrime FineTune 跨条件已覆盖 | 无 run 映射 | unknown | 暂停 |
| BLK.OPED.RAW / CLINVAR.VCF / EASYPRIME.RAWX | 三个解析案例实例 | 无 raw 文件 | unknown | 不编行 |
| BLK.FASTQ | 作者定量复现 | 未下载 SRA；MinsePIE 无 SRA | source_explicit | 不得假装已复现 |
| BLK.SHEET7.PRED | 预测列当内源/reporter 测量 | 同 sheet 混列 | source_explicit | 隔离预测列，不阻断测量列 |

## 2. 歧义（可识别，不静默转换）

| ID | 字段 | 歧义 | 处置 |
|---|---|---|---|
| AMB.WINDOW.TRAIN | `wide_initial_target` | 正式表物理窗口 vs splits 同名训练窗口 | 分列；禁止按名合并 |
| AMB.RTPBS.DIR | `PBS_RTT` vs `RT-PBS` vs `PBS_RTT_5to3` | 书写方向、是否 RC、是否含 linker | 来源专用规则；Gould 正链是 **rev 不是 RC** |
| AMB.EDITPOS | `edit_position` / `Edit_pos` / `Editing_Position` / `distance_to_nick` | 0/1 基准、参考 vs 产物 | 保留区间；不合并标量 |
| AMB.CELL.RC | MinsePIE `cell_line=rc` | 像细胞系 | 结合 experiment → barnacle RC 对照 |
| AMB.CELL.OPTI | A549 文件名 Opti | 像 OptiPrime | 保持 `SF.DEEPPRIME` |
| AMB.DP.ZERO | Feat8 效率 0 | 实测零 vs 过滤后零 vs 未覆盖 | 保持 native 0，状态 unknown_denominator |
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

## 4. 解析失败 / 未做

- 启发式 74 nt ≠ DeepPrime WT74 对齐失败：未尝试逐条比对 Feat8（禁止把 Feat8 物化进 S04，且定义不同）。
- D3 全表分类与 guide 连接：未做。
- sheet7 146 行与 Diverse barcode 的设计级连接：未认证。
- OPED 帮助文字 vs 示例冲突：无运行示例，失败保持 unknown。

## 5. 硬限制（不是缺件）

Diverse 保守完整窗口 0 多候选组；MinsePIE ≠ B2；ClinVar 不能当 PRIDICT2 新监督/共同未见；TP53 单基因；OptiPrime PBS=13（本步无 OptiPrime 测量表）；Herger HAP1 ≠ 原代 T。
