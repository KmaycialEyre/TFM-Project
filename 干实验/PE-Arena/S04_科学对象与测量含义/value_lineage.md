# 原值 / 派生链（S04.7 正式）

- 日期：2026-09-23。Agent C 收束。价值链听 A。拟合桥接不得伪装成原始测量。backsub ≠ 新实验。预测列不得填测量。
- decision：提案 / 未验证。

## 1. 链规则

| value_kind | 本轮允许的例子 | 禁止 |
|---|---|---|
| `raw` | TP53 D16 / 质粒的 reads 计数列；D3 per-read 的 `read_id`（未重定量） | 把百分比列改名为 raw；把 Feat8 效率当 raw counts |
| `native_label` | `corr_perc`、`HEKaverageedited`、`Measured_PE_efficiency`、`percIns` | 改单位后仍称 native |
| `reconstructed` | `corr_perc` 由计数重算；`corr_perc_backsub` 由固定公式重算；`PBS_RTT_5to3` 由 PBS/RTT+链向重算（与原列核对） | 用未证明公式「修复」作者列 |
| `bridge` | 无。MinsePIE Set1/Set2 乘数、跨实验室尺度 **未** 在本步拟合 | 把 percIns 代数换成 B2；把 sheet7 比值当跨实验室校正 |

后处理词汇（听 B；顺序不得颠倒后冒充原生）：`native_forward` → `ensemble_mean` → `native_inverse_transform` → 可选作者百分位查找 → 可选作者池内名次 → `display_only_derived`。

## 2. 四族链（样例）

### TP53 D16

```
raw: p53_D16_R1_unfiltered.csv :: peg_4
  Reads_aligned_all_amplicons=1698, WT=1560, correct_edit=18, byproduct_all=120
native_label: corr_perc = 100*18/1698
reconstructed: 同上，容差 1e-8 内与作者列一致（全表观察，独立观察）
parent_observation: 无（根）

requant: p53_D16_R1_backsub.csv :: peg_4
value_kind: reconstructed
formula: max(0, corr_perc - plasmid.corr_perc)
parent_observation_id: D16_R1_unfiltered + plasmid_unfiltered
label_version: author_backsub_max0_minus_plasmid
不是新 measurement_id
```

零对齐 `peg_0`：raw 计数全 0；native_label `corr_perc=0`；backsub `WT_perc_backsub=100`。`missing_status=undefined_no_coverage`。不得把 native 0 当实测零编辑。

`PEGG_score`：`value_kind` 不适用测量链；`author_feature` / 设计分。

D3：raw 分类存在；native 效率 **未** 从这些 reads 重建。

sensor–内源 8 行：native_label 百分比，无 parent counts，无 peg_id。

### PRIDICT2

- sheet2 `*averageedited`：native_label，无 raw parent。
- sheet2 `PRIDICT*` / `base_*_score`：`model_prediction`，隔离。
- `wide_initial_train`：同一 barcode 的派生**序列视图**，不是新观测。
- splits：split 元数据 + 训练窗口视图；标签若出现，按导出精度与 sheet2 核对（审计曾报精度差；本步未重复全列浮点差普查，不把审计数字写成已验收）。
- sheet7 百分比：native_label；`*_ratio` reconstructed from 两百分比；预测列隔离。
- sheet12 PE/ABE/BE/Cas9：各编辑器 native_label；ENCODE 均值：外部轨道聚合，不是编辑测量。

### DeepPrime

- `Measured_PE_efficiency`：native_label（筛选+校正后）。无 raw 类别计数 → 不能 reconstructed 回 WT/精确/副产物。
- Tm/MFE/DeepSpCas9：author_feature。
- `Fold`：暴露/配方成员，不是标签。
- Genet `exp(mean)-1` vs 论文 softplus：入口合同，R0 未闭合。`dp_mean`/`dp_std` 是标签缩放，不是特征缩放。

### MinsePIE

- `percIns_R*`：native 重复级相对量。
- `percIns`：多数行 = 三重复均值（reconstructed 可核）；3171 行 ≠ 均值 → 保留为 native_label 含文库缩放，`parent` 为重复列但公式不是纯算术均值。
- `percIns_z`：bridge/标准化候选，本步不物化为评测标签。
- dataprep 中把 DeepPE `Measured PE efficiency` 改名为 `percIns`：那是**外源标签盗用列名**，禁止并入 MinsePIE 真值。

## 3. 没有的链

- 任何来源的 FASTQ → 作者计数：未做。`raw` 在 FASTQ 层 = unknown_missing_files（MinsePIE 无 SRA 则来源即如此）。
- 跨实验室测量桥接：指定四族材料中确认边为 0（审计风险；本步无新配对实验）。
- Nutlin / P0 功能分数：缺文件，无链。
- TP53 启发式 74 nt → DeepPrime WT74：刻意不建链。
- PRIDICT2 物理窗 → 发布权重拟合身份：R0 unknown，不建「已选窗」链。
