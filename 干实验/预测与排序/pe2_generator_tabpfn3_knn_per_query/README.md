# 四个 PE2 RNA 的 TabPFN3 kNN per-query 基线

本目录保存 2026-08-21 的正式生成与排序结果。候选由项目的
`pipelines.generator_ranker` 生成，排序使用 **TabPFN3 kNN per-query**：每条候选都从
360,809 条来源训练记录中独立检索 1,000 个最近邻，再把这 1,000 条记录作为该候选自己的
TabPFN3 上下文。这里没有使用所有候选共享同一上下文的近似方案。

## 运行配置

- 代码提交：`38b4a580ca16e150984060bfc1061147819e2e4d`
- GPU：物理卡 0、1、2、3；每卡一个 RNA 任务
- kNN：精确欧氏距离，来源标准化后的 107 维 F1 序列特征，`k=1000`
- TabPFN3：随机种子 42，`n_estimators=1`
- 查询检索批量：512
- 独立上下文—查询对批量：56；运行中未触发显存不足降批
- 输入 CSV SHA-256：`7d9f31f4a9eea33f17953f03ed0e00a9b066f12c03bfcad6edda79bce75e5f34`

## 结果

| 任务行 | 编辑 | 候选数 | 不同 spacer 数 | 最高预测分数 | 最高分 spacer | 方向 |
|---:|---|---:|---:|---:|---|---|
| 1 | A→C | 612 | 4 | 0.699622 | `GGAATCCCTTCTGCAGCACC` | Rv |
| 2 | A→T | 459 | 3 | 0.574501 | `GCATTTTCAGGAGGAAGCGA` | Rv |
| 3 | A→G | 918 | 6 | 0.681910 | `CAGTGCATGTTGGGGATTCC` | Fw |
| 4 | T→G | 855 | 5 | 0.675869 | `TGCCATCTGGAGCCCTCATC` | Rv |

共 2,844 条候选，4 组 NGS 引物，0 条错误。预测分数用于同一任务内部排序，不能替代实验
测得的编辑效率。

## 目录

- `inputs/pe2_generator_tasks.csv`：从原始工作簿规范化得到的四行任务。
- `scripts/run_knn_per_query_task.py`：单任务精确 kNN 检索与 TabPFN3 独立上下文评分。
- `scripts/run_knn_gpu_shards.sh`：把四个任务分配到 GPU 0–3。
- `scripts/consolidate_knn_results.py`：合并四个分片并执行正式质量检查。
- `results/ranked_candidates_all.parquet` 和 `.csv`：全部候选与分数。
- `results/shortlist_top3_unique_spacers.csv`：每个任务先按 spacer 去重，再取前三。
- `results/top10_candidates.csv`、`task_summary.csv`、`primers.csv`：常用汇总表。
- `results/qc.json`：候选数、近邻数量、批量大小和输入文件校验值。
- `reports/pe2_tabpfn3_knn_per_query_results.xlsx`：便于人工查看的整理版工作簿。

## 复现

先用 `pipelines.generator_ranker --generate-only` 为每个输入行生成独立目录，目录名依次为
`task_000001` 到 `task_000004`。然后设置生成目录和新运行目录：

```bash
GENERATION_ROOT=/path/to/generated/tasks \
RUN_ROOT=/path/to/new/run \
bash scripts/run_knn_gpu_shards.sh

python scripts/consolidate_knn_results.py /path/to/new/run
```

脚本默认读取正式 HEK293T 跨细胞适配实验的来源矩阵与特征转换器。可通过
`PROJECT_ROOT`、`PYTHON_BIN`、`FORMAL_EXPERIMENT_ROOT` 和 `TABPFN_MODEL_PATH` 覆盖环境路径。
