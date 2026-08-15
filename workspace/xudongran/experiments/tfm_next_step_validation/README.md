# TFM 后续验证实验

本目录承接 `workspace/wangheyi/reports/TFM下一步研究计划_2026-08-14.md` 中提出的后续工作。每个编号目录对应一个独立实验包；代码、配置和小型结果报告可提交到 Git，大型输入、模型输出和缓存写入各自的 `runs/` 并由根目录 `.gitignore` 排除。

## 实验目录

| 编号 | 目录 | 目标 | 当前状态 |
|---:|---|---|---|
| 00 | `00_main_result_freeze/` | 冻结跨细胞主榜、统计口径、图表和结论边界 | 已有结果，待统一图表 |
| 01 | `01_tfm_optiprime_pseudorate_alignment/` | 用真实序列检查 TFM 扰动信号与 OptiPrime 伪速率的对应关系 | **已完成**；见 `reports/alignment_v1/RESULTS.md` |
| 02 | `02_real_sequence_pair_design/` | 在同一编辑位点内生成并匹配可实验的真实序列 | 待开始 |
| 03 | `03_wetlab_candidate_panel/` | 冻结高分组、特征匹配组和实际基准组 | 待开始 |
| 04 | `04_context_source_ablation/` | 比较 HEK293T、目标细胞 K-shot 和联合上下文 | 待开始 |
| 05 | `05_unseen_locus_generalization/` | 扩大 HEK293T 未见位点分析 | 待开始 |
| 06 | `06_conditional_feature_perturbation/` | 用条件扰动或残差化减少相关特征混杂 | 待开始 |
| 07 | `07_groupwise_orthogonalization/` | 在生物学特征组内做正交化稳健性检查 | 待开始 |
| 08 | `08_pathway_interaction_timecourse/` | 设计 PE2/PE4、MLH1dn 和时间序列交互验证 | 待开始 |
| 09 | `09_mechanism_collaboration/` | 保存长期生化、结构或局部分子模拟合作协议 | 长期 |

Shot 梯度不列入当前主动实验序列。既有单种子产物保留在原正式实验的忽略目录中，不参与本目录的分析。

## 当前实验的证据边界

01 号实验使用既有扰动实验中的 query–donor 匹配关系。TFM 端比较原始 query 与“只替换一个特征组”的预测差异；OptiPrime 端分别输入 query 和 donor 的完整真实序列。因为两条真实序列仍可能在目标特征组以外存在差异，01 号实验属于跨模型对应分析。它用于筛选可能对应的动力学步骤，不用于证明因果关系。严格的同位点真实序列配对由 02 和 03 号实验完成。
