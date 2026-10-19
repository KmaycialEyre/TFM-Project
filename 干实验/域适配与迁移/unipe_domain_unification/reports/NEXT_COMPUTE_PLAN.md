# 下一阶段计算计划（不是已跑结果）

本文件只列出未跑矩阵和恢复命令。其中没有任何实验被标成已完成。

## 未跑的正式 TFM 矩阵

优先配对：DeepPrime HEK293T PE2 → PRIDICT2 HEK293T PE2，复用已有 split（发现集，需另冻确认 split 才能当确认）。
对照：非封存跨细胞开发任务（HeLa），同样已经用于开发。

需要独立控制的轴（不要一次笛卡尔积）：

1. 固定 N=20000，改 B ∈ {64,256,1000}。
2. 固定 B=1000，改 N ∈ {200,1000,20000}。
3. k ∈ {0,4,16,32,64} 嵌套。
4. 来源组成：仅 DeepPrime；若有第二真实来源再做加入/LOS。当前不要虚构第三域。
5. 选择：random、balanced、PolicyContext、target-only、本目录 full。

后端必须是真实 TabPFN3。本机 ExtraTrees 不得写入该矩阵的科学结论栏。

## 资源估计（待批准，不自动启动）

跨文献 64-shot 历史运行使用多张 GPU，单卡约 5.9 组/秒、B=1000、18,199 条评估。完整 k×B×N×方法扩展很可能是数小时到数日 GPU。本机无宽表、无批准的 GPU 作业。

## 待批准后的启动 / 恢复

```bash
# 1) 确认宽表与权重存在，且过滤 DLD1
# 2) 复用 cross_literature_calibration 的 prepared split，不要重看测试标签选超参
# 3) 新输出目录，禁止覆盖 real_batched_64shot_7gpu_20260910

PYTHONPATH=workspace/sunxiran/experiments/unipe_domain_unification \
  /Users/sunxiran/bin/aipy workspace/sunxiran/experiments/unipe_domain_unification/scripts/run_pilot.py \
  --config workspace/sunxiran/experiments/unipe_domain_unification/configs/runner_full.yaml \
  --estimate-only
```

`runner_full.yaml` 带 `do_not_run_from_this_file: true`。真正 GPU 作业需要用户明确批准。

## 应用数据缺口

合格的大候选、同 intended edit、便宜/贵配对面板仍然不足。OptiPrime 179 组混合编辑类型。A549 每编辑 4 条。Sousa 真实回放是单任务 16 条件且细胞+递送联合变化。不要把人工聚类叫做独立编辑任务。
