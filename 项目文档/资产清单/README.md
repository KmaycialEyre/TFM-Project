# 资产清单与恢复

`assets.jsonl.gz` 是逐文件资产索引，每行一个 JSON 对象，包含当前路径、字节数、SHA-256、文件类型、来源和发布类别。`publication.json` 汇总公开与本地保留类别。

本地另存 `assets.local.jsonl.gz`，包含未脱敏的原始路径。含个人资料的原件不发布，公开索引以 `local-private/<SHA-256>` 标识。完整旧新路径映射位于迁移记录目录；公开版同样隐藏这些原件的路径。

- `publish`：本次发布树中的源码、配置、测试、文档及必要汇总结果。
- `local-large`：单文件超过 10 MiB。
- 其他 `local-*`：权重、原始数据、预测矩阵、第三方源码、竞赛原件、历史备份和运行资源。

2026-10-19 补充发布必要的湿实验原始测量、分析结果和最终订购摘录。范围及同内容副本的正式位置见 [湿实验发布清单](../../湿实验/发布清单.json)。`publication-files.jsonl.gz` 记录实际 Git 发布文件，核验公开检出时可通过 `--manifest` 指定该表，避免将只保留本地的副本算作缺失。订单联系人、地址等原件仍不发布。

100 个 LFS 指针及其真实内容已分别登记在 `LFS真实文件核验.json`。指针文件不能用作数据；真实文件的 SHA-256 与 LFS oid 一致。

恢复已有本地资产镜像中的文件，或从迁移前快照恢复未修改的原始资产：

```bash
uv run python code/scripts/assets.py restore --prefix code/apps/primetab/ --from-directory '/绝对路径/资产镜像'
uv run python code/scripts/assets.py verify --prefix code/apps/primetab/
```

恢复工具只补充不存在的文件，按 SHA-256 核验，不覆盖不同内容。开发代码的当前版本来自 Git；迁移快照内的旧代码可能与开发版不同，不能用旧代码覆盖当前文件。

公开数据来源和版本还可查 `data` 的来源清单、PrimeTab 的 `data/sources.json` 与 `docs/EXTERNAL_RESOURCES.md`、`code/configs/assets.yaml`。旧分支指针、原提交包或本地镜像各有不同的获取条件；资产索引不声称每项内容都有公开下载地址。无公开获取方式的材料需要项目持有人提供，完整复算受此限制。
