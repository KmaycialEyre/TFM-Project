# 从编辑任务生成候选

统一入口接受CSV编辑任务，生成pegRNA、设计特征和测序引物。CPU生成需安装`requirements.txt`中的生成器依赖；`requirements-verify.txt`仅用于保存结果复算。默认评分复用已归档的HeLa prism方案：对每条候选选择16条HeLa实测记录，并从HEK293T选择984条参考记录，共1000条；检索排除相同靶位点。当前评分模型为TabPFNv3。

## 输入与运行

[四任务示例](../research/team/experiments/pe2_hela_localshot_policy/inputs/pe2_generator_tasks.csv)列出编辑序列和每项任务的设计参数。[输入格式与约束](../research/team/pipelines/generator_ranker/README.md)说明必填字段、编辑标记及参数范围。用户可复制示例并修改目标序列，输入文件为UTF-8编码CSV。

只生成候选和检查序列约束，在CPU上执行：

```bash
python main.py design \
  --input research/team/experiments/pe2_hela_localshot_policy/inputs/pe2_generator_tasks.csv \
  --generate-only --output outputs/design_generation
```

准备[外部模型与输入资源](EXTERNAL_RESOURCES.md)后，生成候选并重新评分：

```bash
python main.py design \
  --input research/team/experiments/pe2_hela_localshot_policy/inputs/pe2_generator_tasks.csv \
  --resources external_resources --device cuda:0 --pair-batch-size 16 --output outputs/design_scored
```

使用空输出目录。显存不足时可降低`--pair-batch-size`。重新评分所需的参考样本、检索缓存和特征转换器按外部资源说明准备。首批4个任务的CPU重建生成2844条候选、0条错误，候选编号与归档记录一致；[验证范围](validation/design_generation.json)记录本次实际检查。评分端保留原实验实现和已保存的逐条预测，2026-09-19 的 CPU 重建未重新加载模型评分。2026-09-28 已通过当前 WebUI 对 HEK4 G>T 示例的 1,377 条候选执行完整评分，最高预测 40.46%，中位数 5.39%；[运行记录与逐条输出](../results/demo_hek4_20260928/README.md)已归档。

## 输出

`results.csv`和`results.parquet`提供候选编号、赛道、目标任务、序列及设计信息、模型与运行版本。评分模式附带预测效率和任务内排名；效率使用0–1比例尺度。`uncertainty_status=not_estimated`明确当前入口未计算统计不确定性。`errors.csv`记录输入或生成错误，任一任务失败时命令返回非零状态。

`generation/`保留逐任务候选、特征、请求、nicking guide和测序引物。`scored/`保存逐候选检索检查、选中的HeLa记录、排名及运行清单。预测分数用于候选优先级，实测编辑效率来自后续细胞实验。

原始两批设计的完整结果及实验清单位于`research/team/experiments/pe2_hela_localshot_policy/`。普通1000近邻对照位于`research/team/experiments/pe2_generator_tabpfn3_knn_per_query/`。
