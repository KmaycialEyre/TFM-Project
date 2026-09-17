# 实验数据说明

实验宽表由DeepPrime论文补充表与PRIDICT2论文补充表构建，保留原始来源标识、序列、设计特征、细胞条件与效率标签。`sources.json`记录原始工作簿地址、论文链接、获取记录与SHA-256。两份原始工作簿在2026-08-11获得并核对，分别为84,548,442字节和63,547,345字节。

## 文件与用途

- `training_wide.parquet`：统一的特征与标签表。HEK293T作为来源，其余配置指定细胞用于目标适配和测试。
- `raw_mirror/`：从补充工作簿提取的来源表，保留作者折号和原生特征，用于公开权重输入重建及重叠检查。
- `splits/source.parquet`：HEK293T的325,009条训练记录与35,800条验证记录，靶位点互斥。
- `splits/targets/`：每个细胞、种子的adaptation、test及排除记录，包含选择顺序；目标适配与测试位点互斥。
- `feature_registry.yaml`：原始特征定义与序列编码约定。
- `tfm_features/`：HEK293T拟合的特征变换参数和按来源记录排序的标准化矩阵。
- `random_contexts/`：随机上下文的固定样本标识，便于准确复现。
- `official_training/library1.zip`：PRIDICT预训练Library 1公开表；用于PRIDICT2权重重叠检查。
- `official_training/lib1.csv`、`lib2.csv`：公开DeepPE相关数据中的OPED训练集合，用于完整输入重叠检查。
- `official_oped_predictions.parquet`：历史官方OPED输出，可供核验；重新推理入口会生成新的预测。

宽表中的DLD1数据保持来源完整性，不参与提交报告的两组实验。模型预处理只在来源训练数据拟合；TabPFN的来源参考变换使用HEK293T全体来源记录。目标测试测量值仅在预测后用于评价。

## 清洗和划分

`src/unified_data/`提供工作簿解析、序列规范化、标签审计、特征计算、宽表连接和核验实现。数据规范固定来源文件指纹、表粒度、冗余字段检查和异常处理，输出保留`observation_id`、`source_record_id`和`target_locus_id`。跨细胞适配切分和已出现或未出现位点评价位于`src/pipeline/splits.py`及`src/stages/summarize.py`。公共权重重叠检查位于`src/official_reference/contamination.py`及`contamination_audit.py`。

## 数据来源与使用条款

DeepPrime来源为Kim等的Cell论文及公开仓库：https://www.cell.com/cell/fulltext/S0092-8674(23)00331-8 和 https://github.com/hkimlab/DeepPrime 。PRIDICT2来源为Nature Biotechnology论文及公开仓库：https://www.nature.com/articles/s41587-024-02268-2 和 https://github.com/uzh-dqbm-cmi/PRIDICT2 。Library 1补充数据来自 https://github.com/uzh-dqbm-cmi/PRIDICT ，OPED相关公开训练表来自 https://github.com/YichaoOU/easy_prime ，确切提交和文件指纹在公开权重配置中记录。

原始补充工作簿的使用条款由对应论文和出版平台规定，代码仓库的开源许可证不自动覆盖论文数据。现有来源记录未给出独立数据许可证标识，因此本包不为这些数据追加授权条款。重新公开分发或用于其他用途时，应依照各来源条款。TabPFN的基础预训练数据与许可由模型发布者说明，本项目不重新训练该基础权重。
