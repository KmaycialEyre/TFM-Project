# TabPFNv3 模型卡

Built with PriorLabs-TabPFN

核对日期：2026-09-19。状态：已接入本提交包，已完成正式实验与保存结果复算。

## 模型与用途

TabPFNv3 是 Prior Labs 发布的表格基础模型。本项目使用其预训练回归权重，输入参考样本的设计特征与实测效率，对待预测设计输出编辑效率分数。模型用于跨细胞效率预测及同一条件下的候选排序。

| 项目 | 固定版本或设置 |
|---|---|
| Python 包 | `tabpfn==8.2.0` |
| 权重 | `tabpfn-v3-regressor-v3_default.ckpt`，随包保存在 `models/` |
| 权重大小 | 233,289,807 字节 |
| 权重 SHA-256 | `311ce18d97e9533d8585eaadafe040fbdd8070533209ed8696641dadc97a7301` |
| 已核对的上游权重版本 | `e923ba9be85784206c9e2f43b0035c84d5fd5747`，该版本文件校验值与包内权重一致 |
| 项目使用方式 | 固定预训练参数，通过参考样本进行预测 |
| 每次预测的集成成员数 | 1；随机种子及其他设置见实验配置 |

来源：[官方代码](https://github.com/PriorLabs/TabPFN)、[官方模型卡](https://huggingface.co/Prior-Labs/tabpfn_3)、[固定版本权重及校验值](https://huggingface.co/Prior-Labs/tabpfn_3/blob/e923ba9be85784206c9e2f43b0035c84d5fd5747/tabpfn-v3-regressor-v3_default.ckpt)。

## 输入、输出与参考样本

输入采用 [统一接口约定](README.md)：107 列数值特征、已知参考样本的编辑效率，以及待预测候选特征。输出为每条候选的编辑效率预测，使用 0–1 比例尺度。流程保留模型原始数值，个别预测可能超出该区间。

主方法 `tabpfn3_policy_per_query_ctx1000` 为每条候选从 HEK293T 来源记录中选择至多 1,000 条参考样本，再加入已知目标细胞测量。目标样本数通常为 64，HepG2 为 12。随机参考路线 `tabpfn3_random` 使用 8,023 条来源样本。完整来源参考池含 360,809 条记录；上下文选择规则与两条路线的预算固定在 [实验配置](../../configs/experiment.yaml)。

测试效率仅用于预测后的评分。两条路线的数据拆分、目标适配样本及测试样本均保存在 [冻结拆分目录](../../data/splits/)。

## 接入与运行

包内 [基本接口](../../src/tfm/tabpfn3.py) 提供 `fit`、`predict` 和资源释放方法；[独立上下文批量接口](../../src/tfm/tabpfn3_batch.py) 支持在同一批次处理多个候选各自的参考样本。模型权重路径可通过 `TABPFN3_REGRESSOR_WEIGHT` 覆盖。

在提交包根目录完成 [环境安装](../../README.md) 后，可运行以下小规模推理命令：

```bash
.venv/bin/python main.py predict \
  --models tabpfn3_policy_per_query_ctx1000 \
  --cells A549 --seeds 42 --limit 16 \
  --device cuda:0 --output outputs/tabpfn3_example
```

正式记录使用 Linux、Python 3.11、PyTorch 2.8.0 和 32 GB Tesla V100。批量大小可通过 `--pair-batch-size` 调整。完整依赖见 [requirements.txt](../../requirements.txt)，提交包安装及验证记录见 [VALIDATION.md](../VALIDATION.md)。

## 已有结果与适用范围

主榜将五个随机种子的结果按细胞汇总，再对八个主要目标细胞取平均。逐候选检索路线的 Spearman 排序相关系数为 **0.7565**，平均绝对误差为 **0.0994**，约合 **9.94 个百分点**。随机参考路线的排序相关系数为 **0.6481**。完整指标见 [主榜](../../results/main/ranking.csv) 和 [逐细胞结果](../../results/main/per_cell_metrics.csv)。HepG2 的小样本结果单列。

这些结果对应所列细胞、编辑器和来源数据。来源与目标中可能存在共享靶位点，新的靶位点、细胞或实验条件需要额外评测。单个候选分数尚无经过校准的置信区间。2026-09-17 的提交包验证复算了保存预测；其训练与新推理执行范围见验证记录。

## 项目贡献与许可

本项目提供统一特征处理、逐候选参考样本选择、独立上下文批量计算、跨细胞评测及候选排序。TabPFNv3 的预训练权重来自 Prior Labs。

Python 发行包所附许可见 [Prior Labs License 1.2](../../third_party/TabPFN/LICENSE)。v3 权重使用 [TABPFN-3 License v1.0](../../third_party/TabPFN/WEIGHTS_LICENSE)，相关署名见 [第三方来源说明](../../third_party/NOTICE.md)；使用范围及再分发条件以许可原文为准。
