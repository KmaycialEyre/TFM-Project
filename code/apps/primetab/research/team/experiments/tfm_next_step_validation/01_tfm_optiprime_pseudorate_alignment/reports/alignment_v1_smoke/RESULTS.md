# TFM–OptiPrime 伪速率对应实验

有效配对数：48；细胞：A549；OptiPrime 发布权重：5 个。

OptiPrime 的每个输入都由原始 spacer、PBS、RTT 和 74 nt 靶序列重建。TFM 的 73 维特征向量没有进入 OptiPrime。

主汇总包含 A549、HeLa 和 K562，这些细胞在官方发布权重中有精确条件。小鼠肝细胞使用 HeLa 默认条件，结果保留在逐细胞和 all_context 表中。

## 两个模型的效率差值对应（精确条件）

| group | n | spearman | spearman_ci_low | spearman_ci_high | sign_agreement |
| --- | --- | --- | --- | --- | --- |
| design_geometry | 16 | 0.703 | 0.201 | 0.967 | 0.812 |
| extension_composition | 16 | 0.174 | -0.481 | 0.780 | 0.562 |
| spacer_and_local_sequence | 16 | 0.632 | 0.121 | 0.935 | 0.938 |

Spearman 表示排序一致程度；区间按 query 靶位点成组重采样得到。sign_agreement 表示两个效率差值方向相同的比例。

## 每个特征组对应最强的三个 OptiPrime 过程（精确条件）

| group | rate | n | spearman | spearman_ci_low | spearman_ci_high | spearman_q |
| --- | --- | --- | --- | --- | --- | --- |
| design_geometry | muts_off | 16 | -0.653 | -0.876 | -0.202 | 0.093 |
| design_geometry | rep_e | 16 | 0.521 | 0.056 | 0.767 | 0.226 |
| design_geometry | rep_u | 16 | 0.497 | 0.005 | 0.856 | 0.226 |
| extension_composition | pe_on | 16 | 0.371 | -0.103 | 0.701 | 0.368 |
| extension_composition | syn | 16 | -0.365 | -0.828 | 0.100 | 0.368 |
| extension_composition | mmr | 16 | -0.268 | -0.665 | 0.209 | 0.518 |
| spacer_and_local_sequence | pe_on | 16 | 0.621 | 0.250 | 0.848 | 0.093 |
| spacer_and_local_sequence | mmr | 16 | 0.353 | -0.057 | 0.748 | 0.368 |
| spacer_and_local_sequence | rep_e | 16 | 0.176 | -0.341 | 0.803 | 0.711 |

伪速率取 query 与 donor 的对数差。正相关和负相关都可能有机制意义，方向需结合该过程通向编辑态或未编辑态来解释。spearman_q 是对本表全部组–过程检验校正后的数值。

## 解释范围

TFM 端只替换目标特征组。OptiPrime 端比较两条完整的真实序列；匹配程序让其余特征尽量接近，仍会保留少量差异。因此本实验用于发现跨模型对应线索，因果验证交给后续同位点真实序列实验。

逐细胞、逐发布权重及逐数值特征的完整小表保存在本目录的 CSV 文件中。逐配对明细保存在被 Git 忽略的 `runs/` 目录。
