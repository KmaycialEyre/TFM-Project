# TFM Project 文件分类规则

本文件用于约束后续所有任务的落盘位置。当前干实验结构以 2026-09-02 核验的 GitHub `main`（`e01f1e198d5ad58ca475e7aaed66177e40672a28`）为基准。

## 1. 根目录

根目录只保留 `main` 的共享入口及项目配置：

- `data/`：团队共享数据；
- `projects/`：项目背景、共同交付和竞赛资料；
- `scripts/`：共享脚本；
- `src/`：可复用代码；
- `tests/`：共享测试；
- `workspace/`：成员个人工作区；
- Git、Python 和依赖管理所需的配置文件及隐藏环境目录。

不得在根目录新建 `outputs/`、`scratch/`、`tmp/`、`In Download/`、供应商文件夹或零散结果文件。

## 2. 干实验

- 可复用模块放入 `src/tfm_pe/`，相应测试放入 `tests/`。
- 团队共享数据放入 `data/<dataset>/`。
- 项目级规范和共同交付放入 `projects/prime-editing-tfm/`。
- 王鹤伊个人完成、尚未合并到 `main` 的实验入口、过程文件和结果统一放入 `workspace/wangheyi/`。
- 新的个人干实验使用 `workspace/wangheyi/experiments/<experiment-name>/`，内部优先采用 `configs/`、`inputs/`、`scripts/`、`results/`、`reports/`。
- 临时研究材料放入 `workspace/wangheyi/tmp/`，论文和补充材料放入 `workspace/wangheyi/references/`。
- 不移动或改写其他成员的 `workspace/<name>/`。

## 3. 湿实验

湿实验统一放入 `workspace/wangheyi/湿实验/`：

- `01_引导RNA设计/`：pegRNA 候选、筛选、梯度方案和设计过程；
- `02_扩增与测序/`：PCR、条码、扩增、测序和送样表格；
- `03_质粒与克隆/`：质粒、克隆、供应商订单和序列核验。

新增湿实验文件夹使用简洁、明确的中文名称。技术依赖的固定目录名（例如 `node_modules`、`__pycache__`）可保留原名。计算设计、订单资料和真实实验结果必须分开存放，不能把计算核验写成湿实验验证结果。

## 4. 竞赛资料

竞赛资料统一放入 `projects/prime-editing-tfm/竞赛文件/`：

- `官方通知与模板/`；
- `参赛材料/`；
- `调研报告/`；
- `历史副本/`。

## 5. 重复文件与移动安全

- 不覆盖同名文件；发生冲突时先比较哈希，再放入 `历史副本/` 或 `workspace/wangheyi/archive/duplicates/`。
- 不删除来源不明或仍可能有用的文件。
- 进行批量移动后，检查旧根目录入口是否清空、脚本路径是否更新、Git 状态是否可解释。
