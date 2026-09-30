# S03 参考资产层级（正式）

日期：2026-09-17。integrator：Agent C。参考层级 **听 B**（承接 `_drafts/B/reference_assets.md`）。  
层级：**作者样例 > 官方函数可重复结果 > 论文相关系数不够**。本步未跑官方函数，故没有任何变体升到第二层。已哈希的缓存表 **不是** 已解释观测；终点合同留给 S04。

## 使用规则

1. 只有能被官方入口以固定种子/固定权重重复的输入–输出对，才可作为 R0 工程身份核验。
2. 论文表中的 Spearman/Pearson **不能**单独当作参考输出。
3. 工程试跑名单 ≠ 正式母集，其输出不得回写成作者参考。
4. 作者 test / 逐 fold / 完整集成 / 发布部署必须分列（见 `exposure_split_records.md`）。

## DeepPrime / GenET

| 层级 | 资产 | 状态 |
|---|---|---|
| 作者样例 | `workspace/wangheyi/external/DeepPrime/example_input/dp_code_test.csv`（RefSeq / Edited Seq / EditType，121 bp 行） | 文件存在，**未跑**官方评分 |
| 作者样例（缓存文档） | 可行性审计缓存 Genet README 中 BRCA1e17 121 bp + 特征表叙述 | 只读；未复算 |
| 官方函数可重复结果 | `DeepPrimeGuideRNA` 或源码 `DeepPrime.py` 对上述样例的输出 | **未取得** |
| 论文相关 | Cell 2023 图表 | 不够作为参考输出 |

74 nt 合同与 121 bp 样例行如何对齐：unknown，直至官方函数跑通（本步不做）。

## PRIDICT / PRIDICT2.0

| 层级 | 资产 | 状态 |
|---|---|---|
| 作者样例 | PRIDICT2 仓库/README 示例（缓存 `pridict2_README.md`） | 文档缓存；未跑 |
| 百分位参考文件 | `20230913_Library_Diverse_Ranking_Percentile.csv` sha256 `07225b63…` | 本地有；是百分位查找表，不是模型输出金标 |
| 官方函数可重复结果 | `deeppridict` 默认 run_0 vs `--use_5folds` | **未取得**；两者必须分两条记录 |
| 论文相关 | Mathis 等 | 不够 |

Diverse 的逐 fold 与 5-fold 均值：均值 **不**自动等于每行折外。

## DeepPE / OptiPrime / MinsePIE / 其他

| 方法 | 作者样例 | 官方可重复结果 |
|---|---|---|
| DeepPE 三子模型 | unknown_file_level | 未取得 |
| OptiPrime | README 用法宣布 | 未取得 |
| MinsePIE | 缓存 `minsepie_sequences.tsv` / guides / screendata | 相对插入尺度；未跑模型 |
| OPED / Easy-Prime / ePRIDICT | 未取回 | 未取得 |
| PrimeNet | 仓库示例 unknown | 本地 pth 损坏，未取得 |
| PrimeDesign | 规则示例 unknown | 未取得 |
| SimpleFixed | S01 定义即参考行为 | 无模型输出 |
| TFM | 无公开样例 | 无 |
| DeepPrime6/7 | live README 可能含示例（2026-09-17 与 S02 分叉） | 权重未取回，未跑 |

## 明确降级

- DeepPrime ClinVar 作者 Test 列：可用于**训练配方审计**与 R0 身份，不得标为 PE Arena 独立科学测试。
- PRIDICT2 Model B 使用全部 288793 ClinVar 行（含原 Test）：不能当新监督，也不能当「对 DeepPrime Test 未见」。
- MinsePIE percIns / z：相对量，不能当绝对效率参考输出。
