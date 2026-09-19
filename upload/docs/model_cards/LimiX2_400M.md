# LimiX-2 400M 模型卡

核对日期：2026-09-19。状态：权重及独立环境已准备，官方接口已有 CPU 功能检查记录；本系统适配及编辑效率评测待完成。

## 模型与用途

本卡对应 2026-09-16 发布的 **LimiX-2 400M**，约 4 亿参数，已有检查记录的参数总数为 **406,222,100**。模型官方支持分类、回归和缺失值填补；prism 计划使用其回归功能，输入已知参考样本，对候选编辑设计预测效率。

| 项目 | 固定版本或设置 |
|---|---|
| 官方模型标识 | `stable-ai/LimiX-2` |
| 源码版本 | `b1af387096585c360f774499cda4d4422cc5df79` |
| 权重仓库版本 | `20c07a07801973a0aec57c31062bdb2ea1cda2b2` |
| 权重文件 | `LimiX-2.ckpt`，1,625,774,719 字节 |
| 权重 SHA-256 | `ed01f7a0a18d25451bc9d1058b479ba6b68048aa1ebde06156c8fcfaf8b8fe81` |
| 官方 Python 包版本 | `LimiX==2.0.0` |
| 推理实现 | 官方统一入口根据权重版本选择 `inference.v2_0.predictor` |

来源：[官方代码](https://github.com/limix-ldm-ai/LimiX)、[固定源码版本](https://github.com/limix-ldm-ai/LimiX/tree/b1af387096585c360f774499cda4d4422cc5df79)、[固定权重版本](https://huggingface.co/stable-ai/LimiX-2/tree/20c07a07801973a0aec57c31062bdb2ea1cda2b2)、[技术报告](https://arxiv.org/abs/2609.17488)。

## 输入输出与接入方式

prism 的接入约定使用 107 列数值特征，参考标签为 0–1 比例尺度的实测编辑效率。官方 `predict` 方法同时接收参考特征、参考标签和待预测特征，回归结果按输入标签的原始尺度返回。

下面展示对应的官方调用方式。变量 `X_context`、`y_context` 和 `X_query` 由系统数据流程提供；使用前需安装指定源码并准备权重及 v2 配置。

```python
import torch
from inference.predictor import LimiXPredictor

predictor = LimiXPredictor(
    device=torch.device("cuda:0"),
    model_path="/path/to/LimiX-2.ckpt",
    inference_config="/path/to/LimiX/config/reg_default_noretrieval_v2.json",
    mix_precision=False,
    seed=42,
)
prediction = predictor.predict(
    X_context, y_context, X_query, task_type="Regression"
)
```

适配为统一 `fit` / `predict` 约定时，`fit` 可保存参考样本，`predict` 再将参考样本及候选特征传给官方入口。标签直接使用编辑效率比例；v2 回归器负责返回原始标签尺度。选择关闭模型内部检索的 v2 配置，可明确保留由 prism 提供的参考样本选择规则。配置中的预处理、子采样及集成设置仍需随评测一并记录。

## 环境与已有功能检查

固定源码要求 Python 3.12 或更新版本，依赖 PyTorch 2.9.1。已有独立环境记录为 Python 3.12.13、PyTorch 2.9.1、CUDA 构建版本 12.8，依赖兼容性检查通过。

2026-09-16 的既有记录完成一次 **CPU 合成数据回归功能检查**：

| 项目 | 已记录内容 |
|---|---|
| 输入规模 | 64 条参考样本、4 条查询、8 个特征 |
| 随机种子 | 42 |
| 推理配置 | 官方无内部检索 v2 回归配置的第一个预处理成员 |
| 输出 | 4 个有限数值预测，检查通过 |
| GPU 检查 | 未执行 |
| 本任务评测 | 待完成 |

摘要见 [验证记录](verification_records.json)。该检查表明指定权重能够通过官方 CPU 回归入口运行，其规模与本任务正式实验不同。GPU 显存需求、逐候选检索性能及编辑效率预测质量需要在接入后测量。

## 提交内容与适用范围

当前提交包包含本模型卡、版本信息和既有功能检查摘要。LimiX-2 的源码、权重、独立环境及统一接口适配尚未随包提供，`main.py` 尚未提供该模型选项。现有 16M 版本接口需要按 LimiX-2 的 v2 配置、标签尺度和依赖要求更新后，再完成本系统验证。

应用范围为候选设计的计算预测与排序。实际效能取决于细胞、编辑器、参考样本和特征覆盖，后续比较应复用 [冻结拆分](../../data/splits/) 和相同测试候选。

## 项目贡献与许可

模型作者提供预训练权重和官方推理代码。本系统的扩展工作包括模型接口适配、参考样本检索、编辑效率评测与结果输出。

LimiX-2 权重模型页标注 **StableAI LimiX Non-Commercial License**。使用及再分发范围以 [官方模型页](https://huggingface.co/stable-ai/LimiX-2) 所链接的许可原文为准。
