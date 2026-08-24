# TFM–OptiPrime 伪速率对应实验

有效配对数：4097；细胞：A549, HeLa, K562, mouse_hepatocyte_in_vivo；OptiPrime 发布权重：5 个。

OptiPrime 的每个输入都由原始 spacer、PBS、RTT 和 74 nt 靶序列重建。TFM 的 73 维特征向量没有进入 OptiPrime。

主汇总包含 A549、HeLa 和 K562，这些细胞在官方发布权重中有精确条件。小鼠肝细胞使用 HeLa 默认条件，结果保留在逐细胞和 all_context 表中。

## 主要结论

三个特征组的 TFM 差值都与 OptiPrime 效率差值呈正相关：spacer 与局部序列最强（Spearman=0.461），其次是延伸序列组成（0.283）和设计几何（0.222）。五组官方权重中的方向一致。

spacer 与局部序列最明确地对应 OptiPrime 的结合过程 pe_on（Spearman=0.436）。设计几何主要对应已编辑链修复 rep_e（0.235）、未编辑方向突变过程 muts_off（-0.231）和错配修复 mmr（-0.191）。

延伸序列组成与预先指定的合成过程 syn 对应很弱（Spearman=-0.004），当前最强信号来自 pe_on（0.239）。这一结果需要在 02 号同位点真实序列实验中复核。

pe_off、u_fen1 和 muts_on 在同一细胞与同一权重内为固定值，query–donor 差值恒为零，因此本实验不能判断这三个过程。共校正 12/21675 个概率边界舍入值；最大偏差为 1.53e-07，未截断值保存在逐样本输出中。

## 两个模型的效率差值对应（精确条件）

| group | n | spearman | spearman_ci_low | spearman_ci_high | sign_agreement |
| --- | --- | --- | --- | --- | --- |
| design_geometry | 875 | 0.222 | 0.149 | 0.292 | 0.569 |
| extension_composition | 1029 | 0.283 | 0.218 | 0.348 | 0.613 |
| spacer_and_local_sequence | 1123 | 0.461 | 0.402 | 0.515 | 0.677 |

Spearman 表示排序一致程度；区间按 query 靶位点成组重采样得到。sign_agreement 表示两个效率差值方向相同的比例。

## 每个特征组对应最强的三个 OptiPrime 过程（精确条件）

| group | rate | n | spearman | spearman_ci_low | spearman_ci_high | spearman_q |
| --- | --- | --- | --- | --- | --- | --- |
| design_geometry | rep_e | 875 | 0.235 | 0.167 | 0.292 | 1.05e-11 |
| design_geometry | muts_off | 875 | -0.231 | -0.293 | -0.166 | 1.87e-11 |
| design_geometry | mmr | 875 | -0.191 | -0.247 | -0.129 | 4.68e-08 |
| extension_composition | pe_on | 1029 | 0.239 | 0.189 | 0.287 | 6.30e-14 |
| extension_composition | rep_e | 1029 | 0.164 | 0.104 | 0.220 | 3.07e-07 |
| extension_composition | rep_u | 1029 | -0.064 | -0.131 | -0.005 | 0.060 |
| spacer_and_local_sequence | pe_on | 1123 | 0.436 | 0.392 | 0.478 | 4.76e-52 |
| spacer_and_local_sequence | rep_e | 1123 | 0.157 | 0.102 | 0.218 | 3.07e-07 |
| spacer_and_local_sequence | syn | 1123 | -0.081 | -0.138 | -0.022 | 0.012 |

伪速率取 query 与 donor 的对数差。正相关和负相关都可能有机制意义，方向需结合该过程通向编辑态或未编辑态来解释。spearman_q 是对本表全部组–过程检验校正后的数值。

## 解释范围

TFM 端只替换目标特征组。OptiPrime 端比较两条完整的真实序列；匹配程序让其余特征尽量接近，仍会保留少量差异。因此本实验用于发现跨模型对应线索，因果验证交给后续同位点真实序列实验。

逐细胞、逐发布权重及逐数值特征的完整小表保存在本目录的 CSV 文件中。逐配对明细保存在被 Git 忽略的 `runs/` 目录。
