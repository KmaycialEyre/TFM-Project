# 官方权重测试集污染审计

运行日期：2026-08-12。该审计回答一个严格限定的问题：对每个官方权重，哪些评测行可以证明没有出现在该权重可获得的训练数据中；随后只在这些行上，与 PolicyContext 做逐行配对比较。

## 判定标准

一行数据只有同时满足以下条件才记为“严格干净”：

1. 如果作者发布了训练折和测试折，该行必须属于当前权重对应的作者测试折；
2. 该行的完整模型输入不能与当前权重的公开训练数据完全相同；
3. PolicyContext 必须对同一个 `observation_id`、细胞和随机种子有预测。两种方法使用完全相同的标签和样本行计算指标。

这里定位的是**完全相同输入造成的污染**。它不能排除序列高度相似、同一基因位点或未公开私有训练数据造成的间接污染。PRIDICT2 的 ClinVar 预训练表与 Library-Diverse 的字段格式不同，因此采用更保守的组合键；可疑行直接排除，不把它们误判为干净。

## 定位结果

### DeepPrime

- 5 个基础权重的公开训练部分有 259,910 行。五个可输入的目标细胞合计 26,073 个唯一评测 observation 中，没有发现与基础训练集完全相同的模型输入，因此这些行可用于零样本参考。
- 8 个细胞/编辑器匹配数据表各有 20 个权重，共 160 个。每个权重只在作者标为 `Test` 的行上评测。
- 每张表的 `Test` 部分都发现 11 行，其完整输入也出现在该表训练部分；8 张表共 88 行，已全部排除。各表排除后分别保留 609、660、651、617、608、653、639 和 640 行。保留行与基础训练集也没有完全相同的输入。

DeepPrime 的匹配权重针对相应细胞/编辑器训练，因此普通训练行本身不适合作为该权重的测试集。作者公共 `Test` 行减去上述重复输入，才是本审计采用的干净子集。

### PRIDICT2

- 模型 A 先在 PRIDICT Library 1 的 92,423 行上训练，再在 Library-Diverse 上做五折训练；模型 B 还使用了 DeepPrime Library-ClinVar 的 288,793 行。
- Library-Diverse 共 29,803 行，其中 25,825 行带有作者折号。每个 `run_k` 权重只评测 `testset_fold == k` 的行；没有折号的外部行不用于逐权重结论。
- Library-Diverse 与 Library 1 的 `(spacer, PBS, RTT)` 完整设计没有重复，也没有发现一个完整设计被分到不同折。
- 对模型 B，跨表格式只能比较 spacer、PBS/RTT 长度、编辑长度和编辑类型。发现 4 个保守候选重合，全部排除；这 4 行是“可能污染”，不宣称已经证明为完整输入相同。
- 独立运行 2 个模型族 × 5 个折 × 2 个输出头后，再将两个模型族取均值，可复现作者补充表；最大绝对误差为 `4.62e-7`，说明加载的权重、折号和输出尺度一致。

### OPED

- 官方论文说明其权重使用 DeepPE 的 HT-training、Type-training 和 Position-training。公开表中分别得到 38,692、3,775 和 1,774 行，共 44,241 个唯一完整模型输入。
- 按 OPED 官方代码的方向重新构造 `(47 nt target, PBS, RTT)` 后，59,672 个可评测 observation 与这 44,241 个训练输入的完全相同重合数为 0。因此当前统一数据表中的全部 OPED 可输入行都通过了严格的公开训练集检查。

论文与代码来源：[DeepPrime](https://www.sciencedirect.com/science/article/pii/S0092867423003318)、[PRIDICT2](https://pmc.ncbi.nlm.nih.gov/articles/PMC7617539/)、[PRIDICT2 官方仓库](https://github.com/uzh-dqbm-cmi/PRIDICT2)、[OPED](https://www.nature.com/articles/s42256-023-00739-w)。

## 与 PolicyContext 的配对结果

主指标为 Spearman 相关系数，即预测排序与真实效率排序的一致程度。表中每个数都先对五个随机种子求平均，再对该权重支持的细胞做等权平均。“胜出权重”表示官方权重的宏平均高于同样本上的 PolicyContext；DeepPrime matched 的一个权重只对应一种来源条件。

| 官方权重组 | 独立权重/输出数 | 官方 Spearman 均值 | PolicyContext | 官方减 Policy | 胜出权重 |
|---|---:|---:|---:|---:|---:|
| DeepPrime base | 5 | 0.4784 | 0.7464 | -0.2680 | 0 / 5 |
| DeepPrime matched | 160 | 0.6659 | 0.7155 | -0.0496 | 15 / 160 |
| PRIDICT2 A，HEK 输出 | 5 | 0.7304 | 0.7743 | -0.0439 | 0 / 5 |
| PRIDICT2 A，K562 输出 | 5 | 0.7730 | 0.7743 | -0.0013 | 2 / 5 |
| PRIDICT2 B，HEK 输出 | 5 | 0.7207 | 0.7743 | -0.0536 | 0 / 5 |
| PRIDICT2 B，K562 输出 | 5 | 0.7652 | 0.7743 | -0.0090 | 1 / 5 |
| OPED | 1 | 0.3286 | 0.7156 | -0.3871 | 0 / 1 |

最接近的是 PRIDICT2 模型 A 的 K562 输出头：五个折的平均只比 PolicyContext 低 0.0013。它在 K562 和小鼠肝细胞上更高，但 PolicyContext 在 K562-MLH1dn 上明显更高，因此三个细胞的等权平均接近持平。其余权重组的平均结果均低于 PolicyContext。

此前 `RESULTS.md` 中的集合预测会先平均多个权重，适合展示官方默认用法，但不能回答“每个权重是否只在自己未见数据上评测”。集合结果与本表不能直接相减来估计污染影响，因为模型平均本身也会改变精度。

## 可复现文件

- 完整 186 行逐权重结果：`reports/contamination_audit_2026-08-12/pairwise_per_weight.csv`
- 污染计数与覆盖摘要：`reports/contamination_audit_2026-08-12/audit_summary.json`
- Git 可追踪的逐权重、逐细胞和逐随机种子全表：`../reports/formal_v1/official_weights/contamination_audit/`
- 逐细胞和逐随机种子的运行产物：`runs/formal_v1/official_reference/contamination_audit/`
- 审计实现：`contamination.py`、`contamination_audit.py`
- 配置：`../configs/official_weights.yaml`

运行命令：

```bash
PYTHONPATH=workspace/xudongran/experiments/hek293t_cross_cell_adaptation \
  .venv/bin/python -m official_reference.run contamination_audit
```

完整实验测试结果为 `41 passed`。`runs/`、下载的仓库和官方权重继续由根目录 `.gitignore` 排除；Git 只保留实现、测试以及较小的最终汇总。
