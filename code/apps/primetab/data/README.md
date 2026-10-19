# 实验数据说明

实验宽表由DeepPrime论文补充表与PRIDICT2论文补充表构建，保留原始来源标识、序列、设计特征、细胞条件与效率标签。`sources.json`记录原始工作簿地址、论文链接、获取记录与SHA-256。两份原始工作簿在2026-08-11获得并核对，分别为84,548,442字节和63,547,345字节。

## 随包文件与用途

- `evaluation_labels.parquet`：59672条冻结测试记录的实测标签、细胞与来源标识。六个字段及提取来源记录在`evaluation_labels.json`。
- `splits/source.parquet`：来源训练与验证的记录编号及靶位点划分，用于检查位点隔离。
- `splits/targets/`：各细胞与种子的适配、测试和排除记录及选择顺序。
- `feature_registry.yaml`：原始特征定义与序列编码约定。
- `optiprime/`：少样本结果复核所需的原始配对工作簿，验证程序核对其指纹。

完整特征宽表、原始来源镜像和推理缓存按[外部资源说明](../docs/EXTERNAL_RESOURCES.md)准备。保存结果的复算直接连接上述标签与逐条预测。

## 清洗和划分

`src/unified_data/`提供工作簿解析、序列规范化、标签审计、特征计算、宽表连接和核验实现。数据规范固定来源文件指纹、表粒度、冗余字段检查和异常处理，输出保留`observation_id`、`source_record_id`和`target_locus_id`。跨细胞适配切分和已出现或未出现位点评价位于`src/pipeline/splits.py`及`src/stages/summarize.py`。公共权重重叠检查位于`src/official_reference/contamination.py`及`contamination_audit.py`。

## 数据来源与使用条款

DeepPrime来源为Kim等的Cell论文及公开仓库：https://www.cell.com/cell/fulltext/S0092-8674(23)00331-8 和 https://github.com/hkimlab/DeepPrime 。PRIDICT2来源为Nature Biotechnology论文及公开仓库：https://www.nature.com/articles/s41587-024-02268-2 和 https://github.com/uzh-dqbm-cmi/PRIDICT2 。Library 1补充数据来自 https://github.com/uzh-dqbm-cmi/PRIDICT ，OPED相关公开训练表来自 https://github.com/YichaoOU/easy_prime ，确切提交和文件指纹在公开权重配置中记录。

2026-10-02 已核对出版者登记的文章许可记录，具体链接和判断见 [数据许可说明](../docs/DATA_LICENSES.md) 与 `license_review_20261002.json`。两份工作簿的独立再分发授权仍未确认，不能将文章登记链接或代码许可直接当作数据授权。TabPFN 的基础预训练数据与许可由模型发布者说明，本项目不重新训练该基础权重。
