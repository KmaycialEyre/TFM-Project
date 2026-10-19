# 特征扰动：工况分层，而不是物种比较

只读已发表的 `exploration_v1` 与 `alignment_v1` 汇总表。没有重跑 TabPFN，也没有改扰动协议。

**不要写成人和小鼠的差异。** 小鼠只有体内肝细胞一个条件，和物种、器官、in vivo 叠在一起。K562 是人的，扰动谱更像小鼠肝。

## 1. 两种工况

| 工况 | 细胞 | 基线 Spearman | 基线 MAE | 排序最怕换谁 | 最强交互 |
|---|---|---:|---:|---|---|
| HeLa / A549（贴壁上皮） | A549 | 0.603 | 0.042 | spacer_and_local_sequence (drop 0.216) | design_geometry × spacer_and_local_sequence |
| HeLa / A549（贴壁上皮） | HeLa | 0.800 | 0.033 | spacer_and_local_sequence (drop 0.269) | design_geometry × spacer_and_local_sequence |
| K562 / 小鼠肝 in vivo | K562 | 0.725 | 0.210 | design_geometry (drop 0.268) | design_geometry × extension_composition |
| K562 / 小鼠肝 in vivo | mouse_hepatocyte_in_vivo | 0.597 | 0.258 | design_geometry (drop 0.229) | design_geometry × extension_composition |

等权平均后的组排名：

| 工况 | 按 Δŷ/MAE 第 1 | 按 Spearman 下降第 1 | 几何 Δŷ/MAE | spacer Δŷ/MAE |
|---|---|---|---:|---:|
| HeLa / A549（贴壁上皮） | spacer_and_local_sequence | spacer_and_local_sequence | 0.99 | 1.10 |
| K562 / 小鼠肝 in vivo | design_geometry | design_geometry | 0.72 | 0.28 |

## 2. 同编辑类型后，几何还是不是第一

其他组没有同编辑类型过滤，所以这是「只把几何换成干净 donor」的保守重排名，不是六组都重做。

| 细胞 | 原来的几何 (pp) | 同类型 (pp) | 跨类型 (pp) | 跨/同 | 同类型后是否仍第一 | 被谁压过 |
|---|---:|---:|---:|---:|---|---|
| A549 | 3.74 | 3.94 | 3.58 | 0.91 | 否，spacer 仍更大 | spacer_and_local_sequence |
| HeLa | 3.54 | 3.76 | 3.39 | 0.90 | 否，spacer 仍更大 | spacer_and_local_sequence |
| K562 | 16.15 | 9.95 | 21.58 | 2.17 | 是，但差距缩小 | extension_composition |
| mouse_hepatocyte_in_vivo | 17.06 | 11.91 | 22.31 | 1.87 | 是，但差距缩小 | spacer_and_local_sequence |

## 3. 相对系数：Δŷ / MAE

逐 query 预测标准差不在本机（`runs/` 被 gitignore）。跨细胞比较用基线 MAE 做分母。

| 细胞 | spacer Δŷ/MAE | 几何 Δŷ/MAE | spacer Spearman 下降 | 几何 Spearman 下降 |
|---|---:|---:|---:|---:|
| A549 | 0.98 | 0.90 | 0.216 | 0.077 |
| HeLa | 1.22 | 1.08 | 0.269 | 0.180 |
| K562 | 0.29 | 0.77 | 0.084 | 0.268 |
| mouse_hepatocyte_in_vivo | 0.26 | 0.66 | 0.073 | 0.229 |

## 4. OptiPrime 对齐：小鼠标成 out-of-spec

官方发布权重对 A549 / HeLa / K562 有精确条件。小鼠肝用的是 HeLa 默认组，**不能进主声明**。

- 精确条件、按配对汇总的 spacer ρ = **0.461**（n=1123）。这是 01 号实验已经发表的主数字。
- HeLa / A549 等权平均 spacer ρ = **0.559**。
- 把小鼠加进 all-context 后，spacer ρ 掉到 **0.355**。这是稀释，不是新发现。
- 小鼠单独 spacer ρ = **0.126**［0.016, 0.227］。区间贴着 0，且条件错配，不能写成「小鼠不用 spacer」。

| 范围 | 组 | ρ | 能否写进主声明 |
|---|---|---:|---|
| A549 | design_geometry | 0.259 | 是 |
| A549 | extension_composition | 0.199 | 是 |
| A549 | spacer_and_local_sequence | 0.509 | 是 |
| HeLa | design_geometry | 0.181 | 是 |
| HeLa | extension_composition | 0.227 | 是 |
| HeLa | spacer_and_local_sequence | 0.609 | 是 |
| K562 | design_geometry | 0.221 | 是 |
| K562 | extension_composition | 0.362 | 是 |
| K562 | spacer_and_local_sequence | 0.347 | 是 |
| mouse_hepatocyte_in_vivo | design_geometry | 0.189 | 否 |
| mouse_hepatocyte_in_vivo | extension_composition | 0.343 | 否 |
| mouse_hepatocyte_in_vivo | spacer_and_local_sequence | 0.126 | 否 |
| exact_released_pooled | design_geometry | 0.222 | 是 |
| exact_released_pooled | extension_composition | 0.283 | 是 |
| exact_released_pooled | spacer_and_local_sequence | 0.461 | 是 |
| all_context_includes_mouse | design_geometry | 0.214 | 否 |
| all_context_includes_mouse | extension_composition | 0.307 | 否 |
| all_context_includes_mouse | spacer_and_local_sequence | 0.355 | 否 |
| epithelial_equal_cell | design_geometry | 0.220 | 是 |
| epithelial_equal_cell | extension_composition | 0.213 | 是 |
| epithelial_equal_cell | spacer_and_local_sequence | 0.559 | 是 |

## 解释边界

- 主假设如果跟湿实验细胞走，应写 HeLa / A549 的 spacer，而不是四细胞宏平均后的几何。
- K562 / 小鼠混用 donor 时几何是 16–17 pp；只留同编辑类型后降到 10.0 / 11.9 pp，跨类型会再胀到约 22 pp。清洗后仍比上皮大，但不是原来那个表象。
- 没有做 06 残差化。同编辑类型只清洗了几何组。
- 没有把扰动系数写进排序或 BO。变大不等于机制更真。
