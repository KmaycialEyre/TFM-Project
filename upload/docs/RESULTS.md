# 跨细胞编辑效率预测实验结果

Built with PriorLabs-TabPFN

本实验评估逐查询检索能否帮助TabPFN使用来源细胞数据和少量目标细胞实测值进行预测。主实验覆盖九个目标细胞和五个随机种子；公开权重实验在与各个权重训练经历相匹配的测试子集上进行。

## 自训练基线对比

来源数据为360,809条HEK293T记录。XGBoost、MLP、OPED适配版、DeepPrime-F1和PRIDICT2-74bp-F1从头训练，并通过少量目标细胞样本适配。TabPFN采用预训练权重及上下文学习。通常使用64个目标样本，HepG2使用12个；每个条件的测试集最多3,000条。

七条路线、九个细胞、五个种子42–46，共315次运行，保存842,380条测试预测。主榜先对每个细胞的五个种子取均值，再对除HepG2之外的八个细胞等权平均。HepG2因样本量小而单列在逐细胞结果表。

| 模型 | 排序相关系数 Spearman | 平均绝对误差 |
|---|---:|---:|
| tabpfn3_policy_per_query_ctx1000 | 0.756545 | 0.099367 |
| xgboost | 0.698292 | 0.094230 |
| deepprime | 0.690382 | 0.093039 |
| pridict2_74bp | 0.681163 | 0.070155 |
| mlp | 0.664207 | 0.078860 |
| tabpfn3_random | 0.648051 | 0.083280 |
| oped | 0.620937 | 0.092299 |

逐查询PolicyContext的平均排序相关系数为0.756545，XGBoost为0.698292，相差0.058253。PRIDICT2-74bp-F1的平均绝对误差最低，为0.070155。排序一致性和预测误差体现不同方面的性能，应依据下游任务选择指标。

随机上下文使用8,023条记录，逐查询PolicyContext使用1,000条记录。检索路线的上下文包含按来源标签分层选取的样本、查询近邻、目标样本的特征及标签联合近邻，以及目标适配样本。每条测试设计独立检索。两条TabPFN路线的上下文预算不同，当前对照包含预算和选择策略的共同影响。

目标适配集与测试集按靶位点互斥；来源训练与来源验证同样按靶位点划分。来源HEK293T与目标细胞之间可以出现相同靶位点，本实验对应跨细胞预测。`per_run_metrics.csv`另外提供目标位点在来源数据中已出现或未出现时的指标。DLD1未进入本实验。

逐细胞表中同时记录五个种子的标准差和均值区间，区间计算为`均值 ± 1.96 × 标准差 / sqrt(5)`。这是针对拆分重复的近似汇总；不同拆分可能包含重叠样本。

## 公开权重在合适子集上的评测

本组逐个核对公开权重的训练信息。DeepPrime匹配权重使用作者标记的Test行，并排除与公开训练部分输入相同的记录；PRIDICT2使用当前权重对应的作者留出折，并检查公开预训练数据重叠；OPED检查完整模型输入与公开训练集合的完全相同重叠。PRIDICT2模型B的预训练数据格式不同，采用保守组合键排除可疑重合。

每个权重与PolicyContext使用完全相同的细胞、随机种子和测试行计算配对指标。结果包含186个权重或输出头、254个权重与细胞组合、1,270个配对条件。通过筛选的权重与样本预测记录共406,481条；同一观测可对应多个权重。

下表先按种子、再按各权重支持的细胞汇总，最后在同一公开权重组内取均值。各组支持的测试子集不同。

| 公开权重组 | 权重或输出头数 | 官方模型 Spearman | 同样本 PolicyContext |
|---|---:|---:|---:|
| deepprime_base | 5 | 0.478415 | 0.746391 |
| deepprime_matched | 160 | 0.665939 | 0.715493 |
| oped_official | 1 | 0.328551 | 0.715641 |
| pridict2_model_a_library1_hek | 5 | 0.730359 | 0.774286 |
| pridict2_model_a_library1_k562 | 5 | 0.772992 | 0.774286 |
| pridict2_model_b_library1_clinvar_hek | 5 | 0.720684 | 0.774279 |
| pridict2_model_b_library1_clinvar_k562 | 5 | 0.765230 | 0.774279 |

PRIDICT2模型A的K562输出头与PolicyContext的组内均值相近，相差约0.001294。各个权重与细胞的结果见`pairwise_per_weight.csv`和`pairwise_per_cell.csv`，逐种子结果见`pairwise_per_run.csv`。这些比较包含不同模型的训练数据、输入特征和适配方式，结论限定于表中各自匹配的测试子集。

公开训练数据的完全相同输入检查无法覆盖未公开训练数据，也无法排除相似序列或相同基因位点产生的关联。审计计数和每条预测的筛选原因随结果提供。

## 结果文件

- `results/main/predictions/`：315次运行的逐条预测，含样本标识和预测值。
- `results/main/per_run_metrics.csv`：每个模型、细胞、种子的指标。
- `results/main/per_cell_metrics.csv`：逐细胞均值、标准差和近似区间。
- `results/main/ranking.csv`：八细胞主榜。
- `results/official/predictions.parquet`：406,481条通过筛选的逐权重预测，保留检查原因。
- `results/official/pairwise_per_run.csv`、`pairwise_per_cell.csv`、`pairwise_per_weight.csv`：不同汇总层级的配对结果。
- `results/official/audit/all_checkpoint_predictions.parquet`：1,379,497条筛选前的权重预测及`strictly_clean`标记，用于核对排除过程。指标仅使用标记为真的行。
- `results/official/audit_summary.json`：各组训练数据重叠、排除计数及覆盖信息。

效率与误差采用0–1比例尺度，乘100可转换为百分数或百分点。Spearman与Pearson相关系数无单位。候选分数用于排序；这些实验没有为单个候选提供经校准的置信区间。
