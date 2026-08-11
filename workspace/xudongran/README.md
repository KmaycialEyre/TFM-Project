# xudongran 工作区

这里是徐东冉负责的数据准备、模型接口、可复用流水线与实验工作区。代码和运行记录放在本目录；共享数据只写入项目根目录的 `data/`。

## 当前入口

- `tfm_interfaces/`：TabPFN3、TabFM、LimiX-16M 的统一分类/回归接口。
- `modules/`：模型工厂、迁移学习计算等跨流水线共享模块。
- `pipelines/`：可被多个实验调用的完整流水线；当前包含 TL-ANDI。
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
