# 王鹤伊：TFM Prime Editing 主流程

本目录维护当前可运行的 pegRNA 编辑效率预测主流程。公共数据位于仓库根目录的
`data/`，可复用 Python 代码位于 `src/tfm_pe/`。

## 新实验设计声明（2026-08-12）

- HEK293T 固定作为源训练/参考域；
- v1.1 中其余 10 个细胞逐个作为目标细胞轮换评估，DLD1 是其中一个普通折；
- 零样本模型和学习型预处理只使用 HEK293T；少样本实验只可加入当前目标细胞的
  context，且 context/query 按 `target_locus_id` 严格互斥；
- 路线选择使用逐细胞 Spearman 的宏平均，并报告每个细胞和最差细胞；
- 新 HeLa、新 HepG2 和小鼠原代肝细胞 `ex vivo` 批次用于独立前瞻湿实验验证，
  其结果不回流到模型或路线选择。

DLD1 在新设计中不再是永久密封测试集。完整声明见
[`SPLIT_PROTOCOL_V1_1.md`](SPLIT_PROTOCOL_V1_1.md)。本次只修改项目说明，未修改
[`configs/splits.yaml`](configs/splits.yaml)、训练脚本或既有实验；这些机器配置目前仍保留
旧四细胞约定，后续迁移必须另行实现和验证，不能中途改变正在运行的实验。

## 目录职责

- `configs/`：数据来源、切分、特征和模型配置；
- `scripts/`：下载、准备、审计和实验入口；
- `models/`：模型状态与本地权重；
- `external/`：上游模型代码快照；
- `reports/`：可复核的实验记录；
- `logs/`：本地运行日志。

详细背景和数据边界见 [`COLLABORATOR_GUIDE.md`](COLLABORATOR_GUIDE.md)。Git 同步
范围见 [`SYNC_SCOPE.md`](SYNC_SCOPE.md)。

## 快速验证

以下命令均从仓库根目录执行：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run pytest -q
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run ruff check .
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python \
  workspace/wangheyi/scripts/audit_assets.py
```

以下旧四细胞 `PE2max` 准备命令仅用于复现历史结果。新轮换设计尚无可执行入口，需在
后续配置迁移完成后再运行：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python \
  workspace/wangheyi/scripts/fetch_assets.py deepprime_supplementary_table_s2
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python \
  workspace/wangheyi/scripts/prepare_deepprime_s2.py
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python \
  workspace/wangheyi/scripts/make_group_folds.py
```

TabPFN 权重需要单独接受许可证并配置令牌；真实令牌不得写入仓库。
