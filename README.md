# TFM-Project 协作工作区

本仓库按“共享资源、个人实验、集成项目”分层组织。远端正式工作区位于
`aietheia:/home/z/Projects/TFM-Project`。

## 目录结构

```text
TFM-Project/
├── data/                       # 团队共享数据，按数据集隔离
│   ├── metadata.md
│   ├── deepprime/
│   ├── pridict2/
│   ├── pridict/
│   └── primenet/
├── src/tfm_pe/                 # 可被多人复用的 Python 模块
├── workspace/                  # 个人负责的实验与流程
│   ├── xudongran/
│   ├── sunxiran/
│   └── wangheyi/               # 当前主流程
└── projects/
    └── prime-editing-tfm/       # 项目背景、论文和竞赛材料
```

## 当前主流程

当前可运行的主流程由王鹤伊维护，入口、配置、模型状态和实验报告均位于
[`workspace/wangheyi/`](workspace/wangheyi/README.md)。共享模块位于
[`src/tfm_pe/`](src/tfm_pe/)，不应复制进个人目录。

## 环境

项目使用 Python 3.11 和 `uv`。服务器首次创建环境时执行：

```bash
cd /home/z/Projects/TFM-Project
unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv sync \
  --python /home/z/miniconda3/envs/myenv/bin/python3.11 \
  --extra dev --extra tfm
```

Python 依赖源已经在 `pyproject.toml` 中固定为阿里云镜像。后续普通运行使用：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run pytest -q
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run ruff check .
```

`tfm` 依赖组将 PyTorch 固定为 2.8.0；该版本保留 Tesla V100 所需的 GPU 支持。

## 协作约定

- 公共数据只放在 `data/<dataset>/`，并在 `data/metadata.md` 登记。
- 可复用逻辑进入 `src/tfm_pe/`；个人实验入口进入自己的 `workspace/<name>/`。
- 多人共同交付的材料进入 `projects/<project>/`。
- 大型原始数据、模型权重、缓存和密钥不进入 Git。
