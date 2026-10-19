# S06 Agent B 草稿（模型侧静态输入／监督预审）

日期：2026-09-26  
角色：PE Arena S06 模型侧静态预审代理（Agent B）  
**decision：提案 / 未验证。**

本目录只含**新建**文件。未改写任何已存在源文件。未读 v1.0。未实现 adapter。未跑正式查询当科学测试。未宣称原生已复现。未生成共同面板或 U／R 覆盖（S10）。未定正式模型母集。未 git commit。未复制权重、Feat8 全表、FASTQ。

**第一层正式资格表尚未落盘**（S06 根目录无正式包）。起草之初 `_drafts/A/` 不存在，本草稿按 **S05 合同** 与 S01–S04 只读材料写成。随后只读到 A 草稿 `source_task_eligibility.md`（约 114 行）。**本草稿不替代第一层 `match_state`。** 第二层状态与第一层「可直接纳入／需确定性恢复／需桥接或补件／当前不合格」分开书写，不压成一个 `usable`。未改写 A 的任何文件。

硬限制四条与 A 草稿一致，但词表不同，例如：A 对 TP53 D16 B1 记 **需确定性恢复**（候选版本，非正式开放）；本层对 SimpleFixed 记 **待补证据**，第三层把「组键可审查」标 **可开发**、把「B1 基准已成立」标 **当前不成立**。A 的 **可直接纳入**（Diverse B2／B3、ClinVar 来源内 B2、MinsePIE 原生 INS、TP53 D16 B2）不等于本层「该变体入口直接可用」，更不是已经运行。

工程试跑 ≠ 正式母集。静态交集 ≠ 已经运行或已经学习。可作新监督 ≠ 权重中完全未见或实际收益。可作独立查询 ≠ 所有模型共同未见。未实现 adapter ≠ 数据不合格。接口匹配 ≠ 科学兼容。

## 三层状态（必须分列）

| 层 | 状态词 | 本目录是否裁定 |
|---|---|---|
| 第一层来源×任务资格 | 可直接纳入／需确定性恢复／需桥接或补件／当前不合格 | **否。** A 未落盘；不发明 `task_eligible` |
| 第二层静态输入／监督 | **直接可用／可确定性恢复／待补证据／当前不合格** | 是（本目录；按变体入口） |
| 第三层主张开放 | **可开发／待补证据／当前不成立** | 是（本目录；按主张分列，后一项不抹掉前一项） |

普查组数（3740／3054／29767／0）不是已验收 N。见到 TP53 多候选组 ≠ B1 基准已成立。四个研究族 ≠ 四个独立测试来源。

## 硬限制（本步不放开）

- Diverse 保守完整窗口 B1 无定义；SimpleFixed 随机闭式同样无定义。
- MinsePIE 不得仿射进 B2。
- ClinVar 不得当 PRIDICT2 新监督或共同未见。
- TP53 74 nt 对 DeepPrime = `required_missing`，禁止 hg38 补侧翼。
- 单头效率不得造 B6 纯度。
- PRIDICT2 三维不继承 v1 头名。
- TFM：ordinary unpublished；公开 unavailable；研究内 unknown；U01–U12 仍 unknown。无专属通道。图勾选不导入。不因缺席退出分母。

## 交付

| 文件 | 内容 |
|---|---|
| `static_input_supervision.yaml` | 来源族 × 任务 × 变体的第二层机读表 |
| `静态输入与监督可用表.md` | 人读对照；硬限制与工程缺口分列 |
| `恢复优先级.md` | 数据科学缺件 vs 工程未接通；不提升镜像／已见文库 |
| `新增信息候选账本.md` | 来源增加什么 vs 模型增加什么；穿透复用 |
| `可开发待补不成立.md` | 第三层按主张开放；明示行／候选／组／位点代理／独立来源／未知分母 |
| `TFM登记_S06.md` | 无新内部材料；U01–U12 仍 unknown |
| `模型侧创新审计草案.md` | 消费路径 vs 镜像；C1／C2 仅提案／未验证 |
| `snapshots/` | 本步新建小索引；不复制源数据 |

## 29 变体（与 S05 对齐）

`DeepPrime.GuideRNA_existing`／`DeepPrime_generate`／`base_and_FT_family`／`Off_specified_site`；`PRIDICT.v1_intended_unintended_unedited`；`PRIDICT2.deeppridict_existing_candidate`／`pegRNA_design_generate`；`DeepPE.DeepPE_score`／`PE_type`／`PE_position`／`quantification_scripts`；`OptiPrime.PREDICT_PE`／`DESIGN_PE`；`MinsePIE.relative_insertion`；`OPED.predict_core`／`design_or_web`；`EasyPrime.PE2_score`／`PE3_combo_and_generate`；`PrimeNet.with_epigenetics`／`no_epigenetics`；`ePRIDICT.light`／`full`；`PrimeDesign.rule_generate`；`SimpleFixed.R_random_equal_prob_without_replacement`／`R_public_hash_order`／`R_geometry_heuristic_v0`；`TFM.unpublished_ordinary_baseline`；`DeepPrime6.candidate`／`DeepPrime7.candidate`。
