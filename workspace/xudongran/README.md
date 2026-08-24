# xudongran 工作区

这里是徐东冉负责的数据准备、模型接口、可复用流水线与实验工作区。共享原始数据只读；本工作区生成的数据和运行记录留在本目录并由 Git 忽略。

## 当前入口

- `tfm_interfaces/`：TabPFN3、TabFM、LimiX-16M 的统一分类/回归接口。
- `pegrna_baselines/`：DeepPrime、OPED、PRIDICT2 适配版和树模型的从头训练、推理、能力检查与公平数据划分；不使用官方权重。
- `modules/`：模型工厂、迁移学习计算等跨流水线共享模块。
- `pipelines/`：可被多个实验调用的完整流水线；当前包含 TL-ANDI。
- `pipelines/generator_ranker/`：PRIDICT2 兼容候选生成器与可替换排序器组成的端到端流水线。
- `pipelines/unified_data/`：DeepPrime + PRIDICT2 v1.1 的工作区内自包含副本，并生成可直接建模的统一宽表。
- `experiments/`：按研究问题拆分的数据生成、运行配置和评估入口。
- `configs/tfm_backends.json`：三种模型的源码、权重、设备和镜像索引。
- `scripts/download_datasets.py`：关闭代理后下载项目数据；GitHub 文件通过镜像获取。
- `dataset_manifest.json`：下载地址、目标路径、已知文件大小和校验值。
- `tests/`：不加载大模型的接口单元测试。

## 下载数据

在项目根目录执行：

```bash
env -u http_proxy -u https_proxy -u all_proxy \
    -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
    .venv/bin/python workspace/xudongran/scripts/download_datasets.py
```

脚本并行下载，支持断点续传。GitHub 归档使用 `ghfast.top` 镜像；论文出版方提供的补充表没有等价公开镜像，脚本会关闭代理后直接从出版方下载。下载状态写入被 Git 忽略的 `workspace/xudongran/logs/data_download_status.json`。

## 统一模型接口

```python
from tfm_interfaces import create_tfm

model = create_tfm("tabpfn3", task="regression")
model.fit(X_train, y_train)
y_pred = model.predict(X_test)
```

支持的名称是 `tabpfn3`、`tabfm` 和 `limix16m`。三个实现都提供 `fit(X, y)` 与 `predict(X)`；分类任务还提供 `predict_proba(X)`。

默认配置复用服务器资源：

- TabPFN3：`/home/z/Projects/TabPFN/weights/`
- LimiX：`/home/z/Projects/LimiX/` 与其中的 `checkpoints/LimiX-16M.ckpt`
- TabFM：`/home/z/Projects/TabFM/`，其中包含官方源码、分类与回归权重和局部依赖

LimiX 默认使用“不检索样本”的配置，更适合服务器上的 V100。回归接口会在内部标准化训练标签，并把预测值还原到原始尺度。
LimiX 缺少的少量 Python 依赖安装在 `workspace/xudongran/external/python_packages/`，没有修改项目根环境。
TabFM 在 V100 上默认使用 32 位浮点数，并关闭自动半精度。实测半精度会产生无效预测值；32 位精度已经通过真实权重推理，32 GB 的 V100 显存也足够。

接口代码没有写死模型目录。共享给其他人时，可以直接修改 `configs/tfm_backends.json`，也可以通过环境变量切换另一份配置：

```bash
export TFM_BACKENDS_CONFIG=/path/to/tfm_backends.json
```

运行单元测试：

```bash
PYTHONPATH=workspace/xudongran \
    .venv/bin/python -m pytest -q workspace/xudongran/tests
```

## pegRNA 模型基线

`pegrna_baselines/` 提供统一的 `fit`、`predict`、`save` 和 `load` 实现，并固定使用
8,023 行训练上下文。官方仓库只作为结构和特征定义的参考，评测检查点全部从随机参数开始训练。
现有补充表可以直接训练 DeepPrime、OPED、74 bp PRIDICT2 适配版，以及共享数值特征的
XGBoost 控制组；EasyPrime、原生 PRIDICT2 和 ePRIDICT 会在缺少其专用输入时明确停止。
详细命令见 `pegrna_baselines/README.md`。

## 统一训练大表

`scripts/build_unified_data.py` 读取项目共享的两份原始工作簿，但只向
`workspace/xudongran/data/` 写入结果。它先构建并验证来源保真的 v1.1 数据包，再把干净标签、
规范序列、74 nt 靶序列和 F1 特征连接成一张完整来源宽表。该表尚未应用实验切分且包含
密封测试细胞 DLD1，训练前必须按实验配置过滤。输入输出均由
`pipelines/unified_data/configs/runtime.yaml` 配置，不包含服务器绝对路径。具体字段和命令见
`pipelines/unified_data/README.md`。

## TL-ANDI 流水线

`pipelines/tl_andi/` 根据论文算法实现上下文受限的迁移学习，但不包含论文的数据生成或结果复现实验。具体实验只需准备源域、目标域和查询特征，再调用同一条流水线。服务器路径只存在于模型后端配置中，流水线代码没有写死权重位置。

## 跨细胞上下文实验

`experiments/cross_cell_context/` 把 HeLa 按靶位点分成 20% 有标签校准集和 80%
留出查询集，并在最大 8,023 行上下文预算下比较直接 TabPFN3、PolicyContext 中更强
方法的回归适配版和完整 TL-ANDI。所有使用源数据的比较方法共享同一个 20,000 行候选池；
该池同时包含原始两个 PE2max 数据表和 11 个扩展数据表。原始 8,023 行结果只作为历史
复现参考，不参与统一候选池排名。
运行时只使用配置指定的 `cuda:4` 与 `cuda:5`，不会导入其他工作区或
`/home/z/Projects/PolicyContext` 中的代码。完整结果见
`reports/cross_cell_context/RESULT.md`；大表、预测数组和参数搜索明细位于被 Git 忽略的
`logs/experiments/cross_cell_context/`。
