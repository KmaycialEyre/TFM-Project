# 徐东冉工作区：实验与结果简要总结

审阅对象：GitHub 分支 `agent/refactor-collaboration-layout`，提交 [`e681bb6`](https://github.com/KmaycialEyre/TFM-Project/commit/e681bb64849361d27c42cd295918166551a3ca1d)，目录 [`workspace/xudongran`](https://github.com/KmaycialEyre/TFM-Project/tree/e681bb64849361d27c42cd295918166551a3ca1d/workspace/xudongran)。审阅日期：2026-08-14。目录实际拼写为 `xudongran`。

## 总体结论

徐东冉的工作集中在**跨细胞 prime editing 效率预测**：研究如何选择上下文样本、如何用少量目标细胞数据适配模型、官方模型在严格留出数据上的表现，以及 TabPFN 主要利用哪些特征。当前反复出现的结果是：**PolicyContext 在多项跨细胞排序任务中表现较强；现有 TL-ANDI 配置没有超过更简单的上下文方案；TabPFN 对编辑设计几何和局部序列最敏感。**

## 实验与结果

| 实验 | 做法 | 主要结果 | 状态 |
|---|---|---|---|
| HeLa 跨细胞上下文比较 | 按靶位点将 HeLa 分为 20% 校准集与 80% 查询集；统一使用 20,000 行源候选池和最多 8,023 行上下文 | Spearman：PolicyContext **0.7265**，分层随机上下文 **0.7113**，TL-ANDI **0.4853**，仅 HeLa 少量标签 **0.5206**。按验证集 Spearman 调参后，纯 TL-ANDI 升至 **0.5237**，仍低于前两者 | 已完成；[`结果`](https://github.com/KmaycialEyre/TFM-Project/blob/e681bb64849361d27c42cd295918166551a3ca1d/workspace/xudongran/reports/cross_cell_context/RESULT.md) |
| HEK293T 跨细胞少样本适配 | 以 360,809 行 HEK293T 为源数据，评测 9 个目标细胞、5 个种子；通常 64-shot，HepG2 为 12-shot；比较 XGBoost、MLP、OPED、DeepPrime、PRIDICT2 与两种 TabPFN 上下文方案 | 已提交的官方参考报告引用：8 个主要目标细胞上，逐查询 PolicyContext 宏平均 Spearman **0.7565**，自行训练并适配的 OPED 为 **0.6209**。GitHub 中没有提交完整主榜和逐种子结果，因此其余模型无法从当前快照完整核对 | 主实验有结果引用；完整主榜未提交 |
| 官方权重参考与污染审计 | 在同一冻结测试拆分上运行 DeepPrime、PRIDICT2、OPED 官方权重，并逐权重排除可识别的训练重合 | 默认集合结果：DeepPrime matched **0.7838**（5 个匹配细胞）、PRIDICT2 K562 OOF **0.7809**（3 个主要细胞）、DeepPrime base **0.4820**、OPED **0.3599**。严格逐权重配对后，各组平均均未超过 PolicyContext；最接近的是 PRIDICT2 A/K562：**0.7730 vs 0.7743**。审计还发现 DeepPrime matched 的 8 张表各有 11 行训练/测试完整输入重复，共 88 行，已排除 | 已完成；[`参考结果`](https://github.com/KmaycialEyre/TFM-Project/blob/e681bb64849361d27c42cd295918166551a3ca1d/workspace/xudongran/experiments/hek293t_cross_cell_adaptation/official_reference/RESULTS.md)、[`污染审计`](https://github.com/KmaycialEyre/TFM-Project/blob/e681bb64849361d27c42cd295918166551a3ca1d/workspace/xudongran/experiments/hek293t_cross_cell_adaptation/official_reference/CONTAMINATION_AUDIT.md) |
| OptiPrime 官方权重评测 | 修正实验条件映射后，在相同冻结拆分上平均 5 个发布模型；按来源证据区分严格留出、训练来源重合和重合未知数据 | 种子 42–43 的严格留出宏平均：OptiPrime Spearman **0.6468**，PolicyContext **0.7646**；MAE 分别为 **0.0325** 与 **0.0415**。OptiPrime 的数值误差更小，PolicyContext 的排序更好 | 阶段性完成：计划 5 个种子，目前完成 42、43；[`结果`](https://github.com/KmaycialEyre/TFM-Project/blob/e681bb64849361d27c42cd295918166551a3ca1d/workspace/xudongran/experiments/optiprime_eval/README.md) |
| TabPFN 特征机制探索 | 在 4 个细胞的 1,536 条查询上冻结检索上下文，分别替换 6 类特征及 15 种特征对，共评估 98,304 个逻辑预测状态 | 最敏感通道为**编辑设计几何**：平均改变预测 **10.12 个百分点**，平均造成 Spearman 下降 **0.1885**；最强交互为“编辑设计几何 × spacer/局部序列”，非加性效应 **4.26 个百分点** | 已完成；[`结果`](https://github.com/KmaycialEyre/TFM-Project/blob/e681bb64849361d27c42cd295918166551a3ca1d/workspace/xudongran/experiments/tabpfn_feature_mechanism/reports/exploration_v1/RESULTS.md) |
| PolicyContext shot sweep | 固定测试查询，普通细胞比较 4/8/16/32/64-shot，HepG2 比较 2/4/8/12-shot | 当前提交只有运行、恢复和测试代码，未提交数值结果 | 已实现，尚无 GitHub 结果 |

## 解读边界

- 历史的原始 8,023 行上下文在 HeLa 上达到 Spearman **0.7340**，但候选池与统一比较不同，只能作为历史参考。
- 官方 matched 权重可能使用过目标条件数据；其高分不能直接当作 HEK293T-only 跨细胞能力。污染审计只能识别公开数据中的完全相同输入，无法排除相似序列或未公开训练数据。
- TabPFN 特征替换实验揭示的是模型预测依赖，可用于提出机制假设；它尚未证明真实生物因果关系。
- `runs/` 中的大型预测、完整主榜和部分中间产物被 Git 忽略。本总结只采用 GitHub 已提交的报告、JSON/CSV 指标与配置；关键汇总值已在机器可读文件中交叉核对。

## 最简判断

目前最清楚的研究信号有三点：

1. PolicyContext 是现有跨细胞排序任务中最稳定的强基线之一。
2. 当前 TL-ANDI 方案表现偏弱，调参后仍没有追上简单上下文方法。
3. 后续最值得继续验证的是编辑设计几何、局部序列及两者交互，同时补齐 shot sweep、OptiPrime 剩余 3 个种子和 HEK293T 主实验完整榜单。
