# 跨文献动态标定实验

检验冻结的 TabPFN3 在加入少量目标文献实测样本后，预测效率的尺度和偏移是否改善。正式设置为 **DeepPrime HEK293T PE2 → PRIDICT2 HEK293T PE2**。

## 数据与比较方法

- 使用登记的 73 列序列特征，经共享编码器转换为 107 列数值输入。编码器的缺失值填补和标准化仅在源样本池拟合。
- 排除与目标域共享靶位点的全部源记录，再按源效率分布选取固定的 20,000 行候选池。所有比较方法共享这一候选池。
- 目标域共 22,731 条有效记录。预先按靶位点划分约 20% 校准池和 80% 评估集；正式评估集含 18,199 行，始终固定。
- 不读取目标标签来选择校准样本。每个种子挑选不同的目标位点，k=0/2/4/8/16/32 使用嵌套的样本前缀；随机种子为 42—46。
- DLD1 保持封存。真实数据或权重缺失会报错；合成数据仅通过 `--dry-run` 启用。

比较方法：

| 方法 | 输入与处理 |
|---|---|
| 零样本 TabPFN | 1,000 行源上下文；固定模型种子，计算一次 |
| 上下文标定 | 固定 1,000 行预算：目标样本、覆盖源效率范围的样本、查询邻居、目标样本的特征邻居 |
| 目标样本独立预测 | TabPFN 仅使用 k 个目标样本 |
| 线性标定 | 源域 Ridge 回归模型，再用目标样本拟合预测值到实测值的线性校准 |
| 神经网络微调 | 源域小型 MLP；每个 k 都恢复同一源域训练状态，再微调 20 次迭代 |

主实验沿用现有跨细胞流程的 **1 个模型配置**，固定模型种子 42，使用自动混合精度。5 个实验种子控制校准样本选择。排序相关性、绝对误差、标定斜率和截距共同用于评价；报告按实际数值生成。

## 批量推理与性能

复用 `experiments/hek293t_cross_cell_adaptation/tfm/tabpfn3_batch.py` 的独立 context-query 对推理实现。每组上下文保留独立的预处理与标签，多个组沿模型的批量维度一起前向。

- 源特征邻居排序一次计算，跨 k 和随机种子复用。
- 已编码的有限数值数组使用与官方类别编码等价的快速清理路径；不改动安装的 TabPFN 包，也不替换进程全局函数。
- 本实验在显存验证后关闭多余的模型内部分块；旧流程保留原有默认行为。
- GPU 3、4、5 各处理固定评估集的三分之一，覆盖全部种子。各卡独立写出预测分片，汇总时核查评估集恰好覆盖一次。
- 每批预测原子保存到 `.npy`。重启同一命令可继续未完成的预测。配置或计算代码变化会拒绝混用旧断点。

本次 V100 测试中，单卡吞吐约 5.9 组/秒，批量 16 的峰值显存约 8 GB；批量 32 约 15.8 GB。性能明细与逐组预测一致性记录在运行目录的 `profile_*.json` 中。此吞吐对应 1,000 行上下文、107 列编码特征和单模型配置。

## 服务器运行

工作目录：`/home/z/Projects/TFM-Project-cross-literature`。复用虚拟环境 `/home/z/Projects/TFM-Project/.venv`；数据与权重路径在 `configs/default.json` 中配置。

```bash
cd /home/z/Projects/TFM-Project-cross-literature
bash workspace/xudongran/experiments/cross_literature_calibration/launch.sh
```

只使用物理 GPU 3、4、5。`BATCH_SIZE` 默认 16。完整运行默认覆盖全部固定评估样本；小规模真实验证可指定 `EVAL_LIMIT` 并使用独立输出目录：

```bash
EVAL_LIMIT=192 BATCH_SIZE=16 bash workspace/xudongran/experiments/cross_literature_calibration/launch.sh \
  workspace/xudongran/experiments/cross_literature_calibration/results/pilot_192
```

单独实测批量大小：

```bash
/home/z/Projects/TFM-Project/.venv/bin/python \
  workspace/xudongran/experiments/cross_literature_calibration/run_calibration.py \
  --stage profile --device cuda:5 \
  --output-dir <已完成prepare的运行目录> --candidates 1 4 8 16 32
```

`TFM_PYTHON` 可指定另一虚拟环境。`BARK_ENDPOINT` 可通过环境变量提供个人通知地址；任务结束或失败时发送提醒，地址不保存在代码里。

## 输出与核查

- `manifest.json`：数据来源、编码特征、划分规模和准备配置。
- `prepared.npz`：固定源样本池、评估行、校准顺序和缓存的邻居索引。
- `seed_<seed>/shard_<0|1|2>/`：预测断点、逐行预测、运行代码哈希、指标和耗时。
- `gpu3.log`、`gpu4.log`、`gpu5.log`：各卡进度。
- `calibration_metrics.csv`、`reports/`：全部分片完成后的汇总结果与图表。
- `complete.json` 和 `exit_code`：完成状态。存在部分预测文件不能视为实验完成。

轻量测试：

```bash
/home/z/Projects/TFM-Project/.venv/bin/python -m pytest \
  workspace/xudongran/experiments/cross_literature_calibration/tests -q
```

合成数据只用于验证程序能否跑通，不用于支持跨文献标定结论。历史提交中的 `reports/CALIBRATION_REPORT.md` 是旧版演示产物；本次结果统一保存在各自运行目录。
