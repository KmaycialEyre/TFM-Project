# Prime Editing TFM 项目

本目录保存项目层面的背景和交付材料：

- [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md)：研究背景与总体目标；
- `reference-papers/`：项目相关论文；
- `competition-materials/`：赛事通知和提交要求。

可运行的当前主流程位于 `../../workspace/wangheyi/`。

## PRIDICT2纯生成器

模型无关的PE2-NGG、PE3/PE3b和NGS primer生成器位于共享Python包
`tfm_pe.generation.pridict2`。冻结参数见
[`configs/pridict2_generator_v1.yaml`](configs/pridict2_generator_v1.yaml)，官方样例、
73列特征、CLI和性能验收见
[`PRIDICT2_GENERATOR_REPORT.md`](PRIDICT2_GENERATOR_REPORT.md)。

## DeepPrime + PRIDICT2 统一数据工程（contract v1 / package v1.1）

冻结规范位于 `configs/`：

- `data_contract_v1.yaml`：输入哈希、行数、序列方向、任务分层和异常策略；
- `data_dictionary_v1.yaml`：标识符、表粒度、标签和质量字段；
- `feature_registry_v1.yaml`：F0 17 列、F1 sequence 73 列、F1 context
  82 列及 Tm/MFE 参数。

从仓库根目录执行：

```bash
python -m tfm_pe.data.unified audit
python -m tfm_pe.data.unified build \
  --output data/prime_editing_unified \
  --version v1.1
python -m tfm_pe.data.unified verify \
  --package data/prime_editing_unified/v1.1
```

构建过程不覆盖已有版本，先写随机 staging 目录，通过强制验收后再原子发布。
完整数据包受 `.gitignore` 排除；原始 XLSX、旧 `data/processed/` 和训练流程均不改动。

`v1.1` 相对 `v1` 增加严格的冗余序列恢复、来源显式未知 mismatch
状态、target-locus 实体表和跨来源 Hamming 距离 1 的只读候选报告；不改变
F0/F1 定义、任务计数或标签策略。旧 `v1` 仍可用当前 `verify` 命令复验。

修复版 `v1.1` 还提供 `tasks/pegRNA_on_target_training.parquet` 作为默认
clean-training 标签视图；完整来源保真表仍保留 13 条隔离记录。DeepPrime
mismatch sheet 不提供序列，因此 canonical `design_id`/`target_locus_id` 明确
为空，不做猜测；该任务使用 `source_target_group_id` 独立进行分组防泄漏，
不能连接 F0/F1。已知源工作簿公式错误和完全重复行被计数锁定在 contract，
构建时如发生漂移或出现未登记异常会直接失败。

### 合作者获取已验证的 v1.1

Git 分支提交全部 v1.1 构建、解析、特征、验证和独立审计脚本，但不提交生成的
Parquet/raw mirror。已验证数据包作为私有仓库 Release `unified-data-v1.1` 的
单个压缩附件分发；它只包含正式 `data/prime_editing_unified/v1.1`，不包含原始
XLSX、旧 processed 数据、模型权重、第三方仓库或修复前备份。

已获得仓库访问权限的合作者可从仓库根目录运行：

```bash
gh release download unified-data-v1.1 \
  --repo KmaycialEyre/TFM-Project \
  --pattern 'prime_editing_unified-v1.1.tar.gz' \
  --pattern 'SHA256SUMS.txt'
shasum -a 256 -c SHA256SUMS.txt
mkdir -p data
tar -xzf prime_editing_unified-v1.1.tar.gz -C data
python -m tfm_pe.data.unified verify \
  --package data/prime_editing_unified/v1.1
```

也可从 GitHub Release 页面手动下载两个附件。`manifest.json` 会继续逐文件验证
解压后的 72 个数据包文件。
