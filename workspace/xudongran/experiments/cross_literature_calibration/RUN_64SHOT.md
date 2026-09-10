# 64 样本扩展实验

沿用 2026-09-09 完整实验的 DeepPrime HEK293T PE2 → PRIDICT2 HEK293T PE2 设置，固定源池、目标划分和种子 42–46。本次只计算 k=64，全部 18,199 个评估样本，四种比较方法；共 20 组指标。前 32 个校准样本需与上次每个种子的名单逐项一致。

物理 GPU 0–6，GPU 7 保持空闲；批量 16；上下文预算 1,000；单模型配置。输出目录 `results/real_batched_64shot_7gpu_20260910`。在独立工作目录运行 `bash workspace/xudongran/experiments/cross_literature_calibration/launch.sh`。

原先 k=0–32 的结果保留在已发布分支 `codex/cross-literature-results-20260910`。汇总程序支持不含 k=0 的运行，散点图自动选择 64 样本配置。
