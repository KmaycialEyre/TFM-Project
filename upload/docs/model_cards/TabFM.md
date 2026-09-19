# TabFM 模型卡

核对日期：2026-09-19。状态：本提交包已收录统一适配接口、模型说明与接入方式，本任务正式性能待评测。

## 模型与用途

本卡对应 Google Research 的 **TabFM 1.0.0 PyTorch**。TabFM 使用预训练模型，根据表格中的已知样本完成新样本预测。作为 prism 的可替换预测模型，TabFM 的扩展用途为编辑效率回归：复用设计特征、参考样本检索和结果排序，将预测步骤接入 TabFM。

| 项目 | 已核对的版本或设置 |
|---|---|
| 官方模型标识 | `google/tabfm-1.0.0-pytorch` |
| 源码版本 | `b15593e4c1111ddb5f4f30dd2957df2edbaa04ca` |
| 权重仓库版本 | `77cb9cc1b4fd3a9c77fbb9552c218200bb4dab83` |
| 本任务使用的模型类型 | `regression` |
| 官方回归接口 | `TabFMRegressor.fit(X, y)`、`TabFMRegressor.predict(X)` |
| 项目已有适配设置 | `float32`，`use_amp=False`，通过配置指定源码及权重目录 |

来源：[官方代码](https://github.com/google-research/tabfm)、[固定源码版本](https://github.com/google-research/tabfm/tree/b15593e4c1111ddb5f4f30dd2957df2edbaa04ca)、[固定权重版本](https://huggingface.co/google/tabfm-1.0.0-pytorch/tree/77cb9cc1b4fd3a9c77fbb9552c218200bb4dab83)。

## 输入输出与接入方式

接入 prism 时采用 [统一接口约定](README.md)：参考样本与待预测候选均为 107 列数值特征，参考标签为 0–1 比例尺度的实测编辑效率。每条候选得到一个预测分数，候选编号和序列由系统保留并用于结果输出。

项目已有适配接口将 `fit` 和 `predict` 转交给官方回归器。下面展示官方接口如何接收同一组数据；使用前需安装指定源码并准备相应权重。`X_context`、`y_context` 和 `X_query` 由数据及检索流程提供。

```python
import torch
from tabfm import TabFMRegressor, tabfm_v1_0_0_pytorch

model = tabfm_v1_0_0_pytorch.load(
    model_type="regression",
    checkpoint_path="/path/to/tabfm-1.0.0-pytorch",
    device="cuda:0",
    dtype=torch.float32,
)
backend = TabFMRegressor(model=model, use_amp=False)
backend.fit(X_context, y_context)
prediction = backend.predict(X_query)
```

对不同候选使用各自的参考样本时，应为每组参考样本更新回归器，再预测对应候选。接入记录需保留参考样本编号、目标细胞、随机种子和 TabFM 配置。

## 环境与文件

固定源码要求 Python 3.11 或更新版本，PyTorch 后端使用官方 `pytorch` 依赖选项。该版本限制 `jaxtyping<0.3`、`typeguard<3`。项目已有接口还包含缺少 JAX 时的类型注解兼容处理；直接使用官方接口时应核对完整安装环境。

现有适配配置使用 32 位浮点数并关闭自动混合精度。权重目录需保持官方布局，包含回归权重及其配置。TabFM 的项目适配代码已纳入本包；官方源码、权重和独立运行环境需按本卡准备。`main.py` 尚未提供 `tabfm` 选项；本包的 `requirements.txt` 记录正式实验环境。

## 验证状态与限制

本卡已核对项目已有接口实现、模型来源、固定版本及配置。当前提交包的两组实验结果尚未包含 TabFM。在同一冻结拆分上完成评测后，可报告其跨细胞误差、候选排序质量和运行资源需求。

TabFM 的通用表格能力为扩展接入提供基础。编辑效率任务中的效果仍取决于特征覆盖、参考样本质量、细胞类型及实验条件。单个候选的预测分数与不确定性需在该任务中检验。

## 项目贡献与许可

Google Research 提供预训练模型及官方实现；本项目负责统一输入输出适配、编辑设计特征处理、参考样本检索及任务评测。

官方源码标注 Apache-2.0；权重模型页标注 **TabFM Non-Commercial License v1.0**。使用及再分发时应保留官方署名，并按 [官方模型页](https://huggingface.co/google/tabfm-1.0.0-pytorch) 所链接的权重许可核对使用范围。

本次归档包含原统一适配器`research/team/tfm_interfaces/tabfm.py`。TabFM源码、权重及其独立运行依赖需按本卡另行准备；当前包没有TabFM正式性能实验。
