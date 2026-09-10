# 同编辑 HEK293T → A549 历史数据回放

固定 DeepPrime、PE2max，用 HEK293T 的已测设计作为先验，在 A549 中每轮选择一条候选，共三轮。正式面板有 12 种编辑，每种有 4 条不同设计，共 48 条 A549 候选；源库有 3,868 条设计。五个种子 42–46。每种策略在同一个面板使用相同的三次测量预算。

比较一次选完、随机选择、特征几何规则、多轮模型选点四种策略。规则对照沿用已有回放程序的特征中心距离规则。多轮选点复用原来的标准化均值 + 不确定性 + 0.5 × 多样性评分，固定不确定性权重为 1。

## 配对与标签访问

将原始 RTT 反向互补后唯一匹配到原始 74 碱基窗口，再用编辑后 RTT 替换该区域。原始窗口与编辑后窗口共同标识同一种编辑。无法唯一映射的行不参与配对。它限定了相同序列窗口与同一种修改，可保守地保留配对证据。HEK293T 与 A549 同一设计的重复观测在各自细胞内取均值。

面板选择只根据是否跨细胞配对以及候选数量，不根据编辑效率。所有可用源行都可进入背景上下文，同编辑源行优先保留。上下文总预算 1,000；A549 标签仅在该设计被选中后进入后续轮次。用于评分的不确定性为 TabPFN 预测分布中央 80% 区间的半宽。模型固定单配置、种子 42、float32 推理。

使用逐条与批量推理检查预测均值和区间半宽，同时检查尚未揭示的 A549 标签不参与上下文构造。GPU 7 用于真实数据试运行；正式使用 GPU 0、1，每卡六种编辑。与跨文献实验共享的代码位于独立工作目录。

## 评价与输出

完成每次选择后记录已测设计中的最高效率。阈值为每种编辑全部四条历史效率的 75% 分位数，仅在选点循环结束后用于评价。指标包括第 1–3 次测量后的命中比例、最高效率，以及与该编辑最佳候选的效率差。它是历史数据回放，结果用于这 12 种编辑的有限候选集合。三次预算覆盖四条候选中的三条。

`manifest.json` 冻结数据、协议和代码摘要；`pairing_audit.csv` 记录配对数量；`source_candidates.csv` 和 `target_candidates.csv` 记录候选标识与效率；`pilot_gpu7/validation.json` 记录试运行验证；`shard_0/` 与 `shard_1/` 每完成一个编辑/种子/策略就原子保存；`selections.parquet`、`summary.csv` 和 `complete.json` 在两卡完成后汇总。

服务器目录：`/home/z/Projects/TFM-Project-a549-replay`，环境复用 `/home/z/Projects/TFM-Project/.venv/bin/python`。

```bash
python workspace/xudongran/experiments/cheap_to_expensive_replay/run.py prepare --output <新目录>
python workspace/xudongran/experiments/cheap_to_expensive_replay/run.py pilot --device cuda:7 --output <目录>
python workspace/xudongran/experiments/cheap_to_expensive_replay/run.py run --device cuda:0 --shard 0 --output <目录>
python workspace/xudongran/experiments/cheap_to_expensive_replay/run.py run --device cuda:1 --shard 1 --output <目录>
python workspace/xudongran/experiments/cheap_to_expensive_replay/run.py collect --output <目录>
```

已完成结果：[A549 回放结果与分析](results/a549_pe2max_interval_20260910/RESULTS.md)。逐轮记录、候选表和核查结果均在该目录。
