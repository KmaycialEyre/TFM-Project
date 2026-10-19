# DeepPrime + PRIDICT2 原始 read 效率统一方案 v1

## 核心结论

**两个数据集可以在 raw-read 层重算成同一标签后拼接训练。** 必要的 FASTQ、阴性对照和设计映射均可获得。现有 `editing_efficiency_fraction` 仅是来源百分比除以 100，继续保留用于审计；统一训练只使用新字段 `harmonized_editing_efficiency_fraction`。

当前已完成统一定义、核心计算代码、精确 read matcher、3,264 个 ENA run 注册、DeepPrime 表 3 与 PRIDICT2 Library-Diverse 的全设计映射、双来源真实 FASTQ 头部试跑、数据契约改造、单元测试和完整工作簿回归。**全量约 730 GB 压缩 FASTQ 尚未执行**，因此当前包仍标记 `raw_recomputation_required`，不会生成伪统一训练表。

## 原始证据是否完整

- DeepPrime：BioProject [PRJNA906920](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA906920)，100 个 paired-end runs。Supplementary Table S1 含 Extended Barcode、WT、目标编辑 allele 和 wide target。表 3 已完成 6,000 个 raw designs 到 3,916 条 observation 的精确一一连接。
- PRIDICT2：BioProject [PRJNA1025026](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA1025026)，3,164 个 paired-end runs。Library-Diverse 的 29,803 个 raw designs 已精确连接到 83,623 条非空标签 observation；arrayed 和 TRIP 仍保留显式 `pending` 状态。
- 两项目合计 729,966,741,504 bytes，约 679.8 GiB 压缩数据。本机审计时可用约 539 GiB，无法整批同时落盘，必须逐 run 或小批量执行。

## 冻结的统一标签

每个通过质控并精确分配到设计的 target-site read 只进入一个类别：

- `WT`：统一窗口内与 WT allele 完全一致；
- `intended`：与预期目标编辑 allele 完全一致；
- `other`：其余高质量、已分配 reads，包括 nonmatch 和非目标变异。

统一分母为：

```text
N_total = N_WT + N_intended + N_other
```

统一窗口为靶向方向上的 **nick−2 到编辑后 RTT flap 末端+2**。这个窗口是 DeepPrime Table S1 能保证精确提供、PRIDICT2 也能确定性重建的最长共同窗口。PRIDICT2 原始的 `+5` 窗口保留为敏感性分析，不混入主标签。

背景校正为：

```text
p_bg = N_intended_control / N_total_control
p_harmonized = (p_treated - p_bg) / (1 - p_bg)
```

结果不截断。负值或大于 1 的值保留在 `harmonized_editing_efficiency_fraction_raw`，同时取消训练资格并记录失败码。

重复聚合采用一个共同规则：技术重复先合并 read counts；每个生物重复分别背景校正；最终仅对通过共同 QC 的生物重复做等权平均，至少需要一个合格重复。失败重复不会删除，另存数量和失败码；同时保存 pooled-count 结果作为敏感性审计。

对照使用 `control_match_id` 匹配。该键同时限定原始 barcode、设计、靶背景和 allele 窗口。`design_id` 不含靶背景，同一设计可出现在多个 target context，因此不能单独用于对照匹配。

## 统一训练规则

只有满足以下条件的观测才能进入拼接后的训练表：

- 进入平均的 treated 生物重复至少 200 条 target-assigned reads；
- pooled control 至少 200 条；
- control intended background 不高于 5%；
- control other 不高于 20%；
- 校正值有限且位于 `[0,1]`；
- 设计、condition、control group 和 observation 映射全部唯一。

来源、论文、工作表和 run ID 仍属于 lineage，不能成为模型特征。细胞、editor、scaffold、MMR 和 assay context 继续作为已登记的生物学条件字段。

## 已实现接口

```text
# 审计 ENA manifests
python -m tfm_pe.data.unified raw-audit \
  --deepprime-runs deepprime_runs.tsv \
  --pridict2-runs pridict2_runs.tsv

# 构建全 run 注册表和两个全量 design/observation 注册表
python -m tfm_pe.data.unified raw-registry \
  --deepprime-runs deepprime_runs.tsv \
  --pridict2-runs pridict2_runs.tsv \
  --deepprime-table-s1 'Table S1.xlsx' \
  --pridict2-workbook 41587_2024_2268_MOESM3_ESM.xlsx \
  --unified-package data/prime_editing_unified/v1.1 \
  --output raw_registry_v1

# 断点下载、字节数/MD5 核验、逐 run 计数并原子写检查点
python -m tfm_pe.data.unified raw-batch \
  --registry-package raw_registry_v1 \
  --run-accession SRR22699742 \
  --run-accession SRR22728159 \
  --fastq-directory fastq_staging \
  --checkpoint-directory raw_count_checkpoints

# 从带 treatment/control/重复映射的 count table 生成统一标签
python -m tfm_pe.data.unified harmonize-counts \
  --counts replicate_counts.parquet \
  --output harmonized_labels.parquet
```

机器可读定义位于 `configs/label_harmonization_v1.yaml`。read counts、背景率、QC 和标签均被加入 `never_features`，避免标签泄漏。

## 验证结果

- 测试：59 项全部通过。
- 完整工作簿回归：204 项检查通过。
- 行数：on-target 465,080；mismatch 29,496；chromatin 1,202。
- 特征宽度：F0 17；F1 sequence 73；F1 context 82。
- 来源 label groups 仍可审计，但所有文件均写入 `training_authorized=false`。
- run 注册：DeepPrime 100、PRIDICT2 3,164，未分类为 0；不确定 run set 继续显式隔离。
- DeepPrime 表 3：6,000 个 raw designs，3,916/3,916 observation 精确连接。
- PRIDICT2 表 2：29,803 个 raw designs，83,623/83,623 observation 精确连接。
- DeepPrime 头部试跑：处理组 intended `212/4,077`，对照 `12/4,437`。
- PRIDICT2 头部试跑：处理组 intended `130/503`，对照 `1/488`。

两项头部试跑只验证 read layout 和分类链路。输入是截断 FASTQ，未达到完整文件 MD5 核验，逐设计深度也不足，因此强制 `training_authorized=false`，没有生成训练标签。

## 全量重算前仍需完成

1. 解决 DeepPrime 13 个重复发布/候选 run 的来源选择；在证据不足前不纳入训练。
2. 冻结 PRIDICT2 arrayed 与 TRIP 的 target/control-to-observation registry，并补齐 source adapter 黄金样例。
3. 下载首个完整试跑批次。最小 DeepPrime 处理+对照为 2,621,336,390 bytes（约 2.44 GiB）；推荐 2+2 repeats 共 6,452,785,482 bytes（约 6.01 GiB）。PRIDICT2 HEK Library-Diverse 的最小一处理+一对照约 6.35 GiB。
4. 用完整 MD5 已验证 runs 比较统一重算值与来源值，并完成 barcode Phred 阈值敏感性分析；确认窗口、分母和重复规则差异符合预期后再扩大批次。
5. 全量可在至少 1 TB scratch 的服务器/HPC 执行，也可在本机采用单 run 下载、MD5 校验、计数 checkpoint、确认后清理 FASTQ 的顺序模式。
6. 全量完成后才生成 `tasks/pegRNA_on_target_harmonized_training.parquet`，并报告覆盖率、失败码、来源差异和跨来源重叠敏感性。
