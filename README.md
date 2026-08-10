# TFM Prime Editing 项目

本目录用于准备一个可复现的 pegRNA 编辑效率预测项目：候选序列沿用成熟生成器，项目重点是统一数据、可迁移的打分器，以及严格的跨细胞验证。

## 固定的数据规则

主实验只比较同一编辑系统 `PE2max`：

- 训练：`HEK293T + A549`
- 跨细胞验证/方案选择：`HeLa`
- 最终密封测试：`DLD1`
- 训练集内部：按 `target_locus_id` 做 5 折分组交叉验证

所有需要拟合的步骤都只在训练集上学习，包括缺失值处理、编码、缩放、特征筛选、超参数选择和模型训练。HeLa 不进入主模型训练；DLD1 在技术路线冻结前不查看模型结果。少样本微调是单独实验：只允许用 HeLa 适配，仍以 DLD1 为最终测试。

规则的唯一机器可读来源是 [`configs/splits.yaml`](configs/splits.yaml)。

## 计划模型

- 主 TFM：TabICL v2 回归器
- 备选 TFM：TabPFN-3 回归器
- 同切分重训基线：ElasticNet、随机森林、XGBoost、小型 MLP
- 外部专业参考：PRIDICT2、DeepPrime

专业参考模型使用官方预训练权重时，会单独标记为“外部冻结参考”，不会与完全看不到 HeLa/DLD1 的重训模型混为一类。

## 目录

- `configs/`：数据切分、特征与模型规则
- `data/manifests/`：来源、许可证、校验值与准备状态
- `data/raw/`：原始公开数据，不手工修改
- `data/interim/`：统一字段后的中间表
- `data/processed/`：冻结切分后的训练输入
- `external/`：官方模型代码快照
- `models/checkpoints/`：公开权重或下载缓存
- `src/tfm_pe/`：本项目的数据防泄漏和训练代码
- `reports/smoke/`：安装与最小运行测试

> GitHub 仓库保存的是可复现的项目源码、配置、清单和必要文档，并不是本机
> 5.9 GB 工作目录的逐字节备份。各目录中哪些内容已经上传、哪些内容只保留在
> 本机，请查看 [`SYNC_SCOPE.md`](SYNC_SCOPE.md)。

新加入的合作者请先阅读 [`COLLABORATOR_GUIDE.md`](COLLABORATOR_GUIDE.md)：其中包含项目背景、环境复现、数据集与模型权重获取、实验边界、协作流程和后续研究路线。

## 环境

```bash
UV_CACHE_DIR=.uv-cache uv sync --extra dev
UV_CACHE_DIR=.uv-cache uv sync --extra dev --extra tfm
```

第二条会安装 TFM。TabPFN 权重受单独许可证约束，首次下载可能需要接受条款或登录；代码环境和权重状态会分别记录。

## 当前准备顺序

1. 下载并核验 PRIDICT2、DeepPrime、PRIDICT 的官方代码和公开表格。
2. 统计 HEK293T、A549、HeLa、DLD1 在 `PE2max` 条件下的样本量与靶点数。
3. 统一字段，执行泄漏审计，再生成固定 split manifest。
4. 验证传统基线、TabICL、TabPFN 和专业参考模型能否运行。
