# PrimeTab 实验与评审材料索引

PrimeTab 是 pegRNA 自动设计系统，prism 是其中的参考样本检索方法。系统把目标编辑任务转换为候选序列，并利用表格基础模型预测编辑效率、生成任务内排名。本提交包覆盖性能评测、跨来源适配、模型响应分析和实验候选设计。下表把各项结果连接到随包保存的代码、标签、划分与输出。重新运行模型所需资源见[外部资源说明](EXTERNAL_RESOURCES.md)。

| 研究内容 | 结果与统计范围 | 包内材料 |
|---|---|---|
| 自训练基线对照 | 9种目标细胞、5个种子、7条路线，共315次运行；主要8种细胞的prism宏平均Spearman为0.7565 | [主表](../results/main/ranking.csv)、[方法与范围](RESULTS.md)、`src/`、`configs/` |
| 官方权重配对子集对照 | DeepPrime、PRIDICT2、OPED；186个权重或输出头，1270个配对条件；每个条件在同一测试子集上比较 | [汇总](../results/official/group_summary.csv)、`results/official/`、`third_party/` |
| OptiPrime官方权重对照 | 种子42、43阶段版：prism 0.7646、OptiPrime 0.6468；种子42–46完整版：0.7595、0.6412。均为严格留出子集的逐细胞宏平均 | [实验目录](../research/team/experiments/optiprime_eval/README.md)、`runs/corrected_v2_seedwise/results/through_seed_43/`和`through_seed_46/`、`third_party/OptiPrime/`源码 |
| 早期HeLa共享上下文对照 | 24项特征、812条HeLa校准记录、3238条测试记录、8023条共享参考样本；均衡抽样0.7265，普通分层抽样0.7113 | [报告](../research/team/reports/cross_cell_context/RESULT.md)、[代码](../research/team/experiments/cross_cell_context/README.md)、`research/team/logs/experiments/cross_cell_context/` |
| 跨文献迁移 | DeepPrime HEK293T PE2 → PRIDICT2 HEK293T PE2；64条目标记录：仅目标MAE 0.1586、Spearman 0.7407；源与目标混合MAE 0.1975、Spearman 0.6785，均为5种子的均值 | [64条目标记录报告](../research/team/experiments/cross_literature_calibration/results/real_batched_64shot_7gpu_20260910/RESULTS.md)、[实验代码](../research/team/experiments/cross_literature_calibration/README.md)；同时保留0–32条目标记录的实验 |
| OptiPrime配对数据少样本适配 | 8672条配对实测记录；1、2、4、8、16条目标样本，3个种子，9种方法，135项评估；直接拼接在16条目标样本时MAE为11.328个百分点 | [结果及局限](../reports/optiprime_nextgen_20260915/README.md)、[协议](../reports/optiprime_nextgen_20260915/protocol.md)、`projects/unify_tfm/`、`data/optiprime/` |
| 特征扰动与交互 | 4种细胞、1536条查询；编辑几何平均绝对预测变化10.123个百分点；编辑几何与局部序列的非加性响应4.260个百分点 | [结果](../research/team/experiments/tabpfn_feature_mechanism/reports/exploration_v1/RESULTS.md)、[代码与设置](../research/team/experiments/tabpfn_feature_mechanism/README.md) |
| 跨模型响应对齐 | 4097个有效配对；主要汇总使用3种细胞的3027个精确发布条件配对。局部序列、延伸组成、编辑几何Spearman分别为0.461、0.283、0.222 | [配对结果](../research/team/experiments/tfm_next_step_validation/01_tfm_optiprime_pseudorate_alignment/reports/alignment_v1/RESULTS.md)、[后续计算分析](../research/team/experiments/tfm_next_step_validation/README.md) |
| 自动设计与HeLa候选 | 两批2844条和2907条候选；HeLa逐位点留出验证4050条记录，选中16条HeLa参考样本，Spearman 0.668620 | [设计方案](../research/team/experiments/pe2_hela_localshot_policy/README.md)、[第二批结果](../research/team/experiments/pe2_hela_localshot_policy/runs/runx1_replacement_validated_v2/README.md)、[统一设计入口](DESIGN.md) |
| HeLa实验材料 | 候选、寡核苷酸序列、测序引物和后续实验建议已归档；细胞实测结果待归档 | [材料及进度](WET_LAB_STATUS.md) |

## 比较条件与结论范围

早期HeLa实验使用同一组共享参考样本；其验证选中的均衡抽样比例为1.0。该结果说明参考样本选择会影响预测，正式逐候选检索路线的评价见主实验。两组实验的特征、样本数和上下文构造均有差异。

OptiPrime仅将原论文DeepPrime来源中标为Test的记录列入严格留出比较。来源训练集重叠、交叉验证折无法对应及其他状态的记录保留独立标签。不同模型的适用数据子集按各自发布信息确定，跨子集的绝对指标不构成统一排名。

跨文献结果显示当前混合来源配置存在负迁移。OptiPrime少样本实验中，完整组合方法在五档设置的平均误差均高于直接拼接，部分方法仅在特定样本数量下改善。基础模型参数保持固定，因此目标适配可通过更新参考输入实现；统一计算成本排名与持续更新收益尚无专门实验结果。

特征扰动和跨模型响应用于发现模型敏感性及候选机制线索。后续细胞实验将检验这些线索与真实编辑效率的关系。

## CPU复核

```bash
python main.py verify --output outputs/verification
# 也可单独复核扩展实验
python verify_extended.py --output outputs/extended_verification
```

扩展复核从逐条预测重算OptiPrime两个版本、HeLa独立对照、131组跨文献指标、6个特征组及15个交互效应、跨模型相关性、5档HeLa验证和候选排名，并执行OptiPrime少样本实验的135条件完整检查。打包复核结果见[机器可读记录](validation/extended_results.json)。

修订后的[项目评审表](review_form_revised.docx)已按本索引说明实验范围、归档结果和细胞实验进度。
