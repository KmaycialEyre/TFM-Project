# GitHub 同步范围

仓库只同步可复现所需的源码、配置、测试、元数据和小型报告。判断某个文件是否进入
版本控制时，以 `git ls-files` 为准。

## 会同步

- 根目录的环境文件和协作说明；
- `src/tfm_pe/` 的共享模块；
- `tests/` 的自动化测试；
- `data/metadata.md`、各数据集说明与空目录占位文件；
- `workspace/wangheyi/configs/`、`scripts/`、模型状态和小型报告；
- `projects/prime-editing-tfm/` 的项目背景、论文和竞赛材料。

## 不会同步

- `data/*/raw/`、`interim/`、`processed/` 中的数据文件；
- `workspace/*/external/` 中下载的第三方代码；
- `workspace/*/models/checkpoints/` 中的模型权重；
- `workspace/*/logs/` 和 `workspace/*/reports/smoke/` 的运行产物；
- `.venv/`、缓存、压缩包、密钥和本地环境变量文件。

## 恢复本地资产

从仓库根目录执行：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python \
  workspace/wangheyi/scripts/fetch_assets.py
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python \
  workspace/wangheyi/scripts/audit_assets.py
```

机器可读资产清单位于 `workspace/wangheyi/configs/assets.yaml`。大型数据和模型如需
共享，应先确认许可证，再使用专门的文件存储服务。
