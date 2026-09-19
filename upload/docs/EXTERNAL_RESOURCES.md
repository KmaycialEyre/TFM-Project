# 重新训练与推理所需的外部资源

当前提交包面向代码审阅、保存结果复算和候选结果查看。模型权重、完整训练输入和推理缓存由运行者另行准备；结果复算直接使用随包标签和预测。

| 计算任务 | 需准备的资源 | 代码或来源记录 |
|---|---|---|
| 五个自训练基线的新推理 | 对应来源与目标适配权重、训练特征与变换参数 | `src/models/`、`configs/`、`logs/training/` |
| prism的新推理 | TabPFNv3固定权重、完整来源输入、参考样本与特征转换器 | [TabPFNv3模型卡](model_cards/TabPFNv3.md)、`configs/experiment.yaml` |
| 官方模型的新推理 | 固定版本DeepPrime、PRIDICT2、OPED权重及原始输入表 | `third_party/sources.json`、`configs/official_weights.yaml` |
| OptiPrime的新推理 | 固定版本上游仓库的五组发布权重与JAX环境 | [第三方来源](../third_party/NOTICE.md)、`requirements-optiprime.txt` |
| HeLa候选的新评分 | TabPFNv3权重、HeLa与HEK293T参考输入、检索与特征转换资源 | `research/team/experiments/pe2_hela_localshot_policy/` |

公开模型的固定版本、文件名与历史指纹已保留。自训练基线可按保存的配置与划分重新训练。完整数据的原始来源和工作簿指纹位于`data/sources.json`，清洗及特征计算代码位于`src/unified_data/`。原训练环境的全部版本记录在`requirements.txt`。

训练和新推理入口沿用实验配置中的资源位置。使用前将外部资源放入相应路径，或修改配置指向本机资源。历史资源指纹用于追溯实验来源；根目录`SHA256SUMS.json`仅列出当前提交包实际提供的文件。
