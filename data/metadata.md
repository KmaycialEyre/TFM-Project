# 共享数据元数据

`data/` 只保存团队共享的数据，并以数据集名称作为一级目录。每个数据集内部可使用
`raw/`、`interim/` 和 `processed/` 表示原始文件、中间结果和可供模型读取的结果。

| 数据集目录 | 来源与用途 | 当前主流程角色 |
| --- | --- | --- |
| `deepprime/` | DeepPrime 论文补充表与派生数据 | 严格四细胞 PE2max 主实验 |
| `pridict2/` | PRIDICT2 补充表和公开数据 | 可选 HEK293T 扩展与外部比较 |
| `pridict/` | PRIDICT 公开资源 | 历史外部参考 |
| `primenet/` | PrimeNet 公开数据 | 可选扩展，使用前需审计实验条件 |
| `expensive_cell_pe/` | 贵/半贵体系论文补充表（原代、类器官、iPSC、小鼠肝） | 探索下载，**未进统一大表**；清单见该目录 `manifest.json` |

机器可读的下载地址、许可证提示、文件大小和 SHA-256 位于
`workspace/wangheyi/configs/assets.yaml`。新增数据集时，需要同时更新该清单和本文件。

所有最终样本必须保留 `source_dataset_id` 与 `source_row_id`。这两个字段只用于追踪，
不能作为模型特征。

主实验的四种细胞用途固定为：

| 细胞 | 用途 | 是否拟合模型/预处理 |
|---|---|---|
| HEK293T | 训练与训练集内部 GroupKFold | 是 |
| A549 | 训练与训练集内部 GroupKFold | 是 |
| HeLa | 跨细胞验证、选路线 | 主实验否；少样本实验可单独使用 |
| DLD1 | 最终密封测试 | 否 |

## 数据路径

主流程当前使用以下路径：

- 原始 DeepPrime 表：`data/deepprime/raw/1-s2.0-S0092867423003318-mmc2.xlsx`
- DeepPrime PE2max 派生数据：`data/deepprime/processed/pe2max/`
- 原始 PRIDICT2 补充表：`data/pridict2/raw/41587_2024_2268_MOESM3_ESM.xlsx`
- PRIDICT2 派生数据：`data/pridict2/processed/`
