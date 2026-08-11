# 王鹤伊：TFM Prime Editing 主流程

本目录维护当前可运行的 pegRNA 编辑效率预测主流程。公共数据位于仓库根目录的
`data/`，可复用 Python 代码位于 `src/tfm_pe/`。

## 固定实验规则

主实验只比较 `PE2max`：

- 训练：HEK293T + A549；
- 跨细胞验证和路线选择：HeLa；
- 最终密封测试：DLD1；
- 内部验证：按 `target_locus_id` 做 5 折分组交叉验证。

所有会学习参数的步骤只能使用训练数据。DLD1 在路线冻结前不得计算、查看或汇报
模型指标。机器可读规则见 [`configs/splits.yaml`](configs/splits.yaml)。

面向统一 v1.1 数据的多细胞鲁棒性切分、公共测试面板及 HEK293T/HeLa/HepG2/小鼠
原代肝细胞湿实验分工见 [`SPLIT_PROTOCOL_V1_1.md`](SPLIT_PROTOCOL_V1_1.md)。该文档
目前是讨论稿，在团队冻结方案并生成机器配置前不替代现行严格 `PE2max` 规则。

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

准备主数据和分组折：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python \
  workspace/wangheyi/scripts/fetch_assets.py deepprime_supplementary_table_s2
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python \
  workspace/wangheyi/scripts/prepare_deepprime_s2.py
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python \
  workspace/wangheyi/scripts/make_group_folds.py
```

TabPFN 权重需要单独接受许可证并配置令牌；真实令牌不得写入仓库。
