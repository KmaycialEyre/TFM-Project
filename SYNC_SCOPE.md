# GitHub 同步范围与协作说明

本文是本项目 GitHub 同步范围的人工可读说明。判断某个文件是否真正进入仓库时，
以 `git ls-files` 的输出为最终依据；`.gitignore` 是排除规则的机器可读来源。

## 仓库基本信息

- 仓库：`KmaycialEyre/TFM-Project`
- 可见性：私有（Private）
- 默认分支：`main`
- 同步目标：保存可复现的源码、配置、清单、关键报告和必要参考资料
- 非同步目标：将本机约 5.9 GB 工作目录作为逐字节网盘备份

## 已上传到 GitHub 的内容

### 项目说明与依赖

- `README.md`、`project context.md`、本文档
- `pyproject.toml`、`uv.lock`
- `.gitignore`、`.gitattributes`

### 实验配置

- `configs/splits.yaml`：固定训练、验证和测试切分规则
- `configs/features.yaml`：特征配置
- `configs/models.yaml`：模型配置

### 源码、脚本与测试

- `src/tfm_pe/` 下的项目 Python 源码
- `scripts/` 下的资产下载、数据准备、审计、基线和冒烟测试脚本
- `tests/` 下的自动化测试

当前共包含 15 个源码、脚本和测试文件。首次同步前的验证结果为：

- Pytest：5 项测试全部通过
- Ruff：检查通过

### 数据清单、元数据与报告

- `data/README.md`
- `data/manifests/assets.yaml`
- `data/manifests/recent_models.yaml`
- `models/metadata/route_status.yaml`
- `reports/preparation_report.md`
- `reports/benchmarks/group_cv_training_cells.json`

这些文件记录数据来源、许可证、校验值、准备状态和实验结果；实际大体积数据没有
直接放入普通 Git 历史。

### 目录占位文件

以下目录只上传 `.gitkeep` 占位文件，以保留项目结构：

- `data/raw/`
- `data/interim/`
- `data/processed/`
- `external/`
- `models/checkpoints/`
- `logs/`
- `reports/smoke/`

### 参考论文与竞赛资料

- `相关论文/`：6 篇 PDF 原文，单个最大约 8.7 MB
- `竞赛文件/`：1 份赛事通知 PDF 和 10 份 DOCX 附件

PDF 和 DOCX 被标记为二进制文件，Git 不会把它们误当成源代码逐行比较。

## 没有上传到 GitHub 的内容

以下内容仍可存在于本机，但受到 `.gitignore` 保护，不会被普通的 `git add .`
加入仓库。

### 原始数据与生成数据

- `data/raw/**`
- `data/interim/**`
- `data/processed/**`

只保留各目录的 `.gitkeep`。典型本地大文件包括：

- `data/raw/upstream_archives/DeepPrime-main.zip`：约 473 MB
- `data/raw/upstream_archives/PrimeNet-main.zip`：约 157 MB
- `data/raw/PrimeNet/merged_data_all.csv`：约 112 MB

### 外部代码、模型权重与运行产物

- `external/**`：下载的第三方官方代码和模型快照
- `models/checkpoints/**`：模型权重与下载缓存
- `logs/**`：运行日志
- `reports/smoke/**`：可重新生成的冒烟测试输出

例如，`models/checkpoints/tabicl-regressor-v2-20260212.ckpt` 约 114 MB，超过普通
Git 单文件限制，因此没有上传。

### 本地运行环境与缓存

- `.venv/`、`.venv-*/`
- `.uv-python/`、`.uv-cache/`
- `.cache/`、`.pytest_cache/`、`.ruff_cache/`
- `__pycache__/`、`*.pyc`、`*.pyo`
- `.DS_Store`

这些文件数量多、体积大，而且可以由 `pyproject.toml` 和 `uv.lock` 重新创建。

### 密钥与本地环境变量

- `.env`
- `.env.*`，但允许提交不含真实密钥的 `.env.example`

真实令牌、密码和 API Key 不应提交到 GitHub，即使仓库是私有的。

### 重复压缩包

- `相关论文/现有模型.zip`：约 20.5 MB
- `相关论文/生物学原理.zip`：约 10.0 MB
- 其他 `*.zip`

上面两个压缩包只是已上传 6 篇 PDF 的重复打包，并含有 `__MACOSX` 元数据，
因此不再重复上传。需要分享论文时，直接使用仓库中的 PDF。

## 如何恢复未上传内容

1. 按 `README.md` 创建 Python 环境。
2. 查看 `data/manifests/` 中的来源、许可证和校验信息。
3. 使用 `scripts/fetch_assets.py` 下载公开资产。
4. 使用 `scripts/audit_assets.py` 核验资产。
5. 运行相应的数据准备和冒烟测试脚本重新生成中间结果。

如确实需要共享大型数据或模型，应先确认许可证与隐私边界，再选择 Git LFS、
GitHub Release 或专门的数据存储服务，而不是直接放入普通 Git 历史。

## 如何核对同步状态

```bash
# 列出所有已经纳入 Git 管理、会随仓库同步的文件
git ls-files

# 查看尚未提交的修改
git status

# 查看某个文件为何被排除
git check-ignore -v "文件路径"
```

## 合作者访问

仓库分享地址：

<https://github.com/KmaycialEyre/TFM-Project>

这是私有仓库。合作者必须先由仓库所有者通过 GitHub 用户名或邮箱邀请，接受邀请后
才能打开上述链接或克隆仓库：

```bash
git clone https://github.com/KmaycialEyre/TFM-Project.git
```
