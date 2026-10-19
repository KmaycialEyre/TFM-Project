# 重复层级与缺失（S04.9 正式）

- 日期：2026-09-23。Agent C 收束。科学缺失听 A。评分状态码听 B（`status_dictionary.md`）。用词对照不删。
- decision：提案 / 未验证。
- 重复至少表达：供体/克隆 → 实验日或批次 → 独立培养/转染 → PCR/文库 → 测序。同名 technical replicate 跨来源不可假设同一层级。
- 标签状态：实测零 / 实测非零 / 低于检测限 / 未测 / 实验或定量失败 / 定义未知。计划设计失败保留资源记录，不把未测填成 0。

## 1. 重复层级

| 来源 | 作者名称 | 本轮解释 | 证据等级 |
|---|---|---|---|
| TP53 D16 | 文件名 R1/R2/R3 | 三份独立计数表，按 `peg_id` 对齐，不用行序。第三层默认生物重复等权 | source_explicit 文件分离；是否独立转染 `inferred` 自作者惯例 |
| TP53 质粒 | 单表 | 文库对照，不是第四生物重复 | source_explicit |
| MinsePIE | percIns_R1/R2/R3 | 重复级相对量；`percIns` 可能再缩放，不能用均值覆盖 | source_explicit 列；缩放 reconstructed |
| PRIDICT2 Diverse | `*averageedited` | 平均已发生；重复份数/层级 unknown | unknown |
| PRIDICT2 sheet7 | 每细胞一列 | 细胞是 context，不是同一测量的技术重复 | source_explicit |
| DeepPrime | 无生物重复列；`Fold` | Fold=配方成员。同一设计多 `No.` 可能重复实验，Small Test 键重叠 11 为线索 | Fold=source_explicit；重复实验 `ambiguous` |

供体 / 实验日 / PCR 层级：四族发布表均未给出 → `unknown`。不得用 reads 数制造生物学重复。独立单位不按表行数计算（听 B）。

## 2. 缺失词典（含 TP53 零对齐独立抽查）

| A 科学状态 | B 评分码 | 操作定义 | 四族实例 |
|---|---|---|---|
| 实测非零 | `measured_nonzero` | 分母>0 且分子>0 | D16 `peg_4` correct=18, aligned=1698；B 另举 `peg_2` aligned=1431, correct=23 |
| 实测零 | `measured_zero` | 分母达到合同阈值且精确计数=0 | 本步**不**把 D16 文件 0 或 Feat8 效率 0 自动标成此项 |
| 低于检测限 | `below_lod` | 有 LOD 才写上界 | 四族表无 LOD → 不生成。`peg_1` aligned=2 是低深度，未自动生成 LOD |
| 未测 | `not_measured` | 该背景/细胞列为空 | Diverse HEK 空 7184、K562 空 7051；barcode `TCTCTCTG` HEK 空 |
| 实验/定量失败 | `failed_experiment_or_quant` | 作者分类失败 | D3 `bad quality` / `unaligned` / `not found`（未重定量，只登记状态词） |
| 定义未知 / 无覆盖 | `definition_unknown`（及 B 对 `peg_0` 所用 `not_measured`） | 分母为 0 或合同未定义 | **TP53 D16 零对齐** `BLK.TP53.ZERO`；Feat8 0 另为 `AMB.DP.ZERO` |

未决项：A 把 D16 `peg_0` 定为 `undefined_no_coverage`；B 状态字典示例写 `not_measured`。正式两边都禁止当 `measured_zero` 或「实测全野生型」。科学阻断听 A。

B 另有评分专用码：`prediction_column`、`design_score`、`library_scaled_relative`、`screen_or_function`。见 `status_dictionary.md`。

### TP53 D16 零对齐（独立抽查，不抄审计句当验收）

压力例 `peg_0`（R1 unfiltered + backsub）：

- `Reads_in_input=0`, `Reads_aligned_all_amplicons=0`，各类计数 0，`corr_perc=0.0`。
- backsub：`corr_perc_backsub=0.0`，`WT_perc_backsub=100.0`。

解释：没有对齐 reads，百分比是边界填充。`WT_perc_backsub=100` **不能**读成「实测全野生型」。状态 = `undefined_no_coverage`。

本轮观察（库存，非基准）：

| 表 | R1 | R2 | R3 |
|---|---:|---:|---:|
| unfiltered 零对齐 | 6386 | 6975 | 7204 |
| unfiltered 行数 | 28674 | 28674 | 28674 |
| backsub `aligned=0` 且 `WT_perc_backsub=100`（设计键） | 5934 | 6523 | 6752 |
| unfiltered 中不在 design 的 peg_id | 455（R1 中 452 条零对齐） | — | — |

审计风险清单中的 5934/6523/6752 与 **backsub/设计子集** 观察一致；unfiltered 全表零对齐更多。B／部分审计口径写「R1 零深度 5,934」：正式记为 backsub／设计子集独立观察，不是 unfiltered 全表，也不是已验收 N。

Feat8 / Small `Measured_PE_efficiency==0`：无深度 → 不得升级为实测零（`AMB.DP.ZERO`）。MinsePIE `percIns==0`：相对丰度为 0，仍不是 B2 实测零效率。两种「零」禁止合并。

## 3. 选择偏差

- 只发布成功/过滤后设计：Feat8、Diverse `*averageedited` 空值、MinsePIE screendata 相对 results 的子集。登记选择偏差，不填 0。
- Nutlin 只公开筛选成功：文件未取，偏差 unknown。
- D3 只看了前 80k 分类词频，不是失败率估计。
- 「至少两重复 ≥100」留下 12445 种 guide：敏感性规则观察，不是已验收筛选分母。评价若采用必须记账该分母（听 B），资格留给 S05／S09。
