# S12 指标执行器说明（Agent B 草稿）

日期：2026-10-05。  
**decision：提案 / 未验证。**  
书面合同：第三层 S08.3（已冻结公式）与 S12；第二层 S12。公式不改写。

本文件说明冻结公式如何落到 `scripts/score_references.py`。脚本只跑人工参考与一个合成缺失小组。**全部数字都是工程核对，不代表任何模型，不是科学排行榜，不是完整 benchmark 已运行。**

`task_eligible` 仍为 false。`C_task`／`C_end` 对真实模型仍未核定。k 仍为 `[1, 3, 5]`。人工例使用 k=2 只因为 S08.3 书面例子如此冻结，不把报告 k 改成 2。`δ` 为 null。多数阈值 unset。禁止用测试集百分位当成功阈值。不同终点 MAE 不直接平均。

## 1. 拟实现职责与本步实际接通

第三层 S12 列出的职责接口仍是拟实现：

```text
validate_task_and_versions
materialize_fixed_panel
validate_predictions
score_units
aggregate
compare_paired
export_results
```

本步只接通其中与**指标数学和完整性**有关的薄层：

| 职责 | 本步代码 | 只是工程验证？ |
|---|---|---|
| 固定已测池 `C_g`，禁止按成功行缩小 | `score_selection_group` 始终保留 `pool_ids` | 是 |
| 必需预测完整 | `prediction_complete` + `required_outputs_incomplete` | 是 |
| 候选选择主指标 | `gain_over_random_at_k` 及组成量 | 是；人工例 |
| 随机参照两条路径 | `expected_random_best_closed_form` 与 `expected_random_best_enumeration` | 是 |
| 并列均匀期望 | `legal_topk_index_sets` | 是 |
| 组内 Spearman | `spearman_within_group` | 是 |
| 绝对误差 | `mae_percentage_points` / `rmse_percentage_points` | 是 |
| 位点／行、组均值／汇合开方 | case 07、08 的命名分开 | 是 |
| 终点合同 | `mae_absolute_edit_rate` | 是；MinsePIE 负例 |
| 配对比较、正式 Q、真实开发闭环 | **未实现** | 未跑 |

未物化 Parquet 七表。未读真实 `sealed_truth`。未对 S02 模型族打分。未分区调度。大规模分区不能把同一决策组拆开各算 top-k——本步尚无分区，只在单组内存计算。

## 2. 冻结公式 → 代码

### 2.1 候选选择（S08.3a）

书面：

```text
best_measured_at_k(g,m) = max{y_gi : i ∈ Top_k(m,C_g)}
observed_regret_at_k(g,m) = max{y_gi : i ∈ C_g} - best_measured_at_k(g,m)
E[random_best_at_k] = Σ(j=k…N) y_(j) × C(j-1,k-1) / C(N,k)
gain_over_random_at_k = best_measured_at_k - E[random_best_at_k]
```

代码：

- 给定确定所选集合时，`best_measured_at_k` 就是所选 y 的最大值。人工例直接使用「选中 5 与 20」。
- 给定分数时，`legal_topk_index_sets` 先收下严格更高分的候选，再对边界并列枚举全部合法补齐方式，对 `max(y)` 取均匀平均。不用标签、不用原始行号破并列。
- 闭式随机期望按升序顺序统计量累加组合权重；穷举对候选**位置**做 `itertools.combinations`，相同 y 仍按位置计数。
- 主指标是 `gain_over_random_at_k`。同时报告最佳所选与观测后悔。

判定顺序（先容量，再完整性，再算分）：

1. `N_g < k` → `not_applicable`，`value` 为空，**禁止** `min(k, N_g)`。池不缩小。
2. 缺预测行、score 空、运行态非 `ok`、丢失必需头、或重复主键 → `incomplete`，`value` 为空，**不是 0**。池不缩小，不产生排名。
3. 完整后才计算 `gain_over_random_at_k`。

`k = N_g` 时，**只有完整评分**才到达观测最优，增益与后悔均为 0；代码打上 `not_method_effectiveness_evidence`，不得当方法有效证据。预测缺失时即使 k=N 仍是 `incomplete`，不得改写成增益 0。

`success_at_k` 在并列时计算 `E[1(max_selected_y ≥ τ)]`，禁止先对期望最高值取阈值。随机参照 `1 − C(N−h,k)/C(N,k)`，分子不可取的组合数记零。本步唯一使用的 τ 是书面例子的 75%，不是测试集百分位。

### 2.2 排序（S08.3b）

组内 Spearman：平均秩；`N_g ≥ 3` 才报告。`scipy.stats.spearmanr` 只取其系数，不用默认 P 值。标签恒定、预测恒定、`N_g < 3` 分别给出 `reason`，`value` 为 null，**禁止填 0**。

NDCG 不是首要指标。全零增益时标记 `undefined` / `all_zero_gain`，不把库函数的退化返回值当成有判别能力。

### 2.3 绝对预测（S08.3c）

内部 y、p 用 fraction。展示：

```text
MAE_g = 100 × mean_i |p_gi - y_gi|
RMSE_g = 100 × sqrt(mean_i (p_gi - y_gi)^2)
```

单位是百分点。合法百分数转换（20% ↔ 0.20）必须先回到 fraction 再 ×100，不能把 0.05 报成「0.05 个百分点」。

汇总必须分开命名：

| 名称 | 含义 | 人工例 |
|---|---|---|
| `locus_equal_weight_MAE` | 各位点 `MAE_g` 再等权平均 | 25 |
| `row_equal_weight_MAE` | 全体候选行等权 | 50/101 |
| `mean_group_RMSE` | 各组 `RMSE_g` 再等权平均 | 25 |
| `pooled_equal_group_weight_RMSE` | 组等权汇总平方误差后开方 | 50/√2 ≈ 35.355 |

后两者不能混名。不同科学终点的原始 MAE 不直接求平均；跨终点请求返回 `invalid_contract`。

### 2.4 合同拒绝（第二层 S12 混淆负例）

把下列量当作绝对编辑率去算 MAE，必须拒绝，不算下一个数：

- MinsePIE 相对插入（`relative_insertion` / percIns）
- 纯度
- 事件概率 / 达阈值概率

状态：`invalid_contract`。这是终点语义，不是缺权重，也不是把失败填成 0。

## 3. 指标状态与运行六态

评分规范：

`ok` / `undefined` / `not_applicable` / `incomplete` / `invalid_contract`

运行六态（S11 合同，本步不改写）：

`ok` / `unsupported_input` / `missing_input` / `runtime_error` / `timeout` / `abstain`

唯一词面重叠是 `ok`，必须分字段：`metric_status` 与预测行 `status`（运行态）。合成缺失小组的预测行保持 `missing_input`，主指标为 `incomplete`，不得互相覆盖。失败分数不是 0。

## 4. 完整性：失败仍在分母

主分析：`required_outputs_complete`。删掉一条预测或丢失必需头：

- `metric_status = incomplete`
- 主指标 `value` 为 null，不是 0
- `C_g` 仍是原 planned 池，`pool_shrunk = false`
- 不产生排名（不按空分排序，不按隐藏 y 排序）

合成小组：三个候选有真值，预测全部 `missing_input`、`score` 空。k=1 与 k=N=3 主指标都是 `incomplete`；k=5 因容量不足为 `not_applicable`。用于证明失败仍在账里。不是模型结果，也不是 Agent A 的 TP53 真实组。

## 5. 本步明确没有做的事

- 没有真实开发小面板贯通，没有冷／热缓存重跑。
- 没有 `compare_paired`，没有正式 Q。
- 没有给 TFM 或任何 S02 族打分。
- 没有宣称模型可比较、主分析已开放、原生已复现。
- 没有生成科学排行榜。
- 没有数值拟合，没有复制权重或 Feat8。
