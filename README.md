# TFM Project

面向 prime editing 的预测、跨域适配、主动学习和实验验证工作仓库。2026-10-19 起按工作性质组织；成员贡献、旧实验编号和历史版本保留在索引中。

| 工作 | 入口 |
|---|---|
| 软件与公共实现 | [code](code/README.md) |
| PrimeTab 应用 | [使用与资源说明](code/apps/primetab/开发入口.md) |
| 干实验 | [实验索引](项目文档/实验索引.md) |
| PE-Arena | [工作入口](干实验/PE-Arena/技术路线与执行步骤.md) |
| 湿实验 | [方案、批次与结果](湿实验/README.md) |
| 湿实验订购与交付 | [最终订购记录](湿实验/采购与送样/最终订购记录/README.md) |
| 数据与文献 | [数据](data/metadata.md) · [文献](文献/README.md) |
| 竞赛冻结资料 | [竞赛归档](竞赛归档/README.md) |
| 资产与复现 | [资产说明](项目文档/资产清单/README.md) |
| 本次迁移 | [迁移与回滚](项目文档/迁移记录/20261019/迁移说明.md) |

安装公共库和测试依赖：

```bash
uv sync --locked --extra dev
uv run python -c "import tfm_pe, unify_tfm, uni_pe; print('packages ready')"
```

涉及神经网络接口的测试需要已有锁定的 TFM 依赖：

```bash
uv sync --locked --extra dev --extra tfm
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 uv run pytest code/tests
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 uv run pytest code/apps/primetab/tests code/apps/primetab/webui/test_webui.py
uv run python code/apps/primetab/design.py --help
```

仓库包含必要的汇总结果和资产索引。完整预测矩阵、训练数据及权重保留本地或按索引恢复；完整保存结果复算需要恢复对应资产，不需要重新加载模型。模型推理与 GPU 实验另行验证。可选真实数据/权重检查会明确显示跳过原因。

研究代码使用 `tfm_pe.paths` 发现仓库根目录；可通过 `TFM_REPOSITORY_ROOT`、`TFM_DATA_ROOT`、`TFM_CONFIG_ROOT` 和 `TFM_RESOURCE_ROOT` 覆盖。项目入口和文件位置遵循 [AGENTS.md](AGENTS.md)。
