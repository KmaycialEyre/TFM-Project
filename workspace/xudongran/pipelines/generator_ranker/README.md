# 生成器—排序器流水线

本目录将 PE2-NGG 候选生成和编辑效率排序接成一条可替换组件的流水线：

```text
带括号标记的目标编辑
    -> PRIDICT2 兼容候选生成器
    -> 冻结的 73 项 F1 序列特征
    -> 排序器
    -> 每个编辑请求内的候选排名
```

## 生成器来源

`generator/` 是共享实现 `src/tfm_pe/generation/pridict2/` 在提交
`f071698b641f270fbd3a63e84b4dc1021b155017` 的工作区快照。候选枚举和输入解析保存在
本目录；73 项特征仍调用团队共享的统一特征实现，避免产生第二套特征定义。原文件校验值和
本地改动记录见 `generator/PROVENANCE.json`，第三方许可说明见 `generator/NOTICE`。

生成器不加载 PRIDICT2、DeepCas9 或其他预测模型，输出 PE2 候选、可选 PE3/PE3b guide、
NGS 引物和结构化错误。每个请求独立提交，一个无效输入不会中断同批其他请求。

## 排序器接口

`CandidateRanker.score(candidates, features)` 是组件边界。输入为候选元数据和按
`design_id` 索引的 73 项特征，输出为同样按 `design_id` 索引的分数。流水线随后在每个
编辑请求内部按分数降序排列，并用 `design_id` 稳定处理同分候选。

当前内置的 `SharedContextTFMRanker`：

- 接收一张已经选好的有标签上下文表；
- 把 73 项原始特征按正式实验规则编码为 107 个数值通道；
- 在来源参考数据上拟合缺失值填充和标准化；
- 可调用 TabPFN3、TabFM、LimiX-16M 或轻量调试后端完成回归评分。

上下文选择会直接影响排序结果。命令行不会从大表中静默抽样；超过预算时会停止，要求调用者
显式提供已选上下文。正式实验使用的逐候选 PolicyContext 检索可以作为新的
`CandidateRanker` 实现接入，不需要改动生成器和主流水线。

## CSV任务接口

输入必须是CSV，每行是一个独立任务。唯一必填列为 `editseq`；程序按CSV行号自动生成内部
任务名。`editseq` 使用PRIDICT2标记方式，例如 `(A/G)`、`(+AC)` 或 `(-TT)`，编辑两侧
各提供至少99 nt。

| 列 | 必填 | 空值默认值 | 格式 |
|---|---|---|---|
| `editseq` | 是 | 无 | 带括号编辑标记的DNA序列 |
| `pbs_lengths` | 否 | `7-15` | 闭区间 `7-15` 或列表 `7;9;11` |
| `rt_overhang_lengths` | 否 | `3-19` | 闭区间或分号列表 |
| `max_edit_distance` | 否 | `25` | 正整数 |
| `max_edit_length` | 否 | `40` | 正整数 |
| `include_nicking` | 否 | `false` | `true`/`false`；纯PE2设为`false` |
| `include_ngs_primers` | 否 | `false` | `true`/`false` |

完整示例见
`projects/prime-editing-tfm/examples/pe2_generator_tasks_example.csv`。只运行生成器：

```bash
PYTHONPATH=workspace/xudongran .venv/bin/python -m pipelines.generator_ranker \
  --input projects/prime-editing-tfm/examples/pe2_generator_tasks_example.csv \
  --generate-only \
  --format csv \
  --output-dir workspace/xudongran/logs/generator_ranker/generate_example
```

输出的每张表都增加 `task_row`，可直接对应输入CSV的行号；规范化后的逐任务参数另写入
`task_parameters.csv`。

## 生成并排序

上下文表需要包含 `F1_sequence_v1` 的全部 73 列及
`editing_efficiency_fraction` 标签。建议另传只含来源训练数据的预处理参考表。

```bash
PYTHONPATH=workspace/xudongran .venv/bin/python -m pipelines.generator_ranker \
  --input projects/prime-editing-tfm/examples/pe2_generator_tasks_example.csv \
  --context /path/to/preselected_context.parquet \
  --preprocessing-reference /path/to/source_reference.parquet \
  --backend tabpfn3 \
  --device cuda:4 \
  --context-budget 1000 \
  --output-dir workspace/xudongran/logs/generator_ranker/example
```

输出包括逐任务规范化参数、完整候选、73项特征、排序结果、可选guide/引物、错误表和记录
输入校验值与运行配置的 `manifest.json`。非空输出目录不会被覆盖。

## Python 调用

```python
from pipelines.generator_ranker import (
    EditRequest,
    GeneratorRankerPipeline,
    SharedContextTFMRanker,
)

ranker = SharedContextTFMRanker("tabpfn3", backend_kwargs={"device": "cuda:4"})
ranker.fit(context_features, context_labels, preprocessing_reference=source_features)

pipeline = GeneratorRankerPipeline(ranker)
result = pipeline.run([EditRequest("example", editseq)])
ranked = result.ranked_candidates
```

## 测试

```bash
PYTHONPATH=workspace/xudongran .venv/bin/python -m pytest -q \
  workspace/xudongran/pipelines/generator_ranker/tests
```
