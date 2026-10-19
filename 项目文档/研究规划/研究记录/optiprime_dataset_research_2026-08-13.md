# OptiPrime 2026 数据集调研与可复现性审计

> 报告对象：Hsu et al., **Mechanistic machine learning for prediction of prime editing outcomes**<br>
> 期刊：*Nature Biotechnology*<br>
> 在线发表：2026-08-12<br>
> DOI：[`10.1038/s41587-026-03261-7`](https://doi.org/10.1038/s41587-026-03261-7)<br>
> 报告日期：2026-08-13<br>
> 调研范围：论文正文、Supplementary Information、Supplementary Tables 3-5、作者训练代码、模型权重目录和 NCBI SRA 元数据

## 一、结论先行

这篇论文的数据可以分成四层：

1. **本研究新做的高通量数据**：74,769 条 PE 编辑效率，来自 Lib-MMR 和 Lib-CV 两个文库、四个细胞/编辑条件。官方补充 Excel 已公开，当前最适合直接下载和建模。
2. **OptiPrime 联合训练数据**：正文报告 297,962 条 PE 实验、40 个实验环境，整合本研究、PRIDICT/PRIDICT2 和 DeepPrime 的数据。作者没有公开一份统一的训练 CSV 或逐行清单。
3. **HetFormer 合成预训练数据**：64,000,000 个随机生成的 DNA heteroduplex edit，用于学习编辑类型和错配结构。这批数据按训练过程即时生成，没有作为静态数据文件发布。
4. **扩展任务数据**：PE3/PE5 共 940 条配对效率、159 个 prime edits；twinPE 共 667 条结果、4 个内源位点；另有 ATP1A3 等前瞻实验集。它们与主 PE2/PE4 联合训练池应分开管理。

最重要的复核结果如下。

| 问题 | 结论 | 证据状态 |
| --- | --- | --- |
| 新数据能否下载 | 可以。Supplementary Tables 3-5 是官方 XLSX | 已确认 |
| 74,769 能否复算 | 可以。四个条件的非空 `editing` 单元格总和恰好为 74,769 | 已复算 |
| 论文所说的 1,290 个靶位点能否复算 | 暂时不能。XLSX 没有统一的 `target_site_id` 或定义映射 | 公开信息缺口 |
| 新数据测试集规模能否还原 | 可以。测试集 9,175 条，五折交叉验证池 65,594 条 | 已从 Supplementary Fig. 4 还原 |
| 官方五折逐行标签能否还原 | 不能。XLSX 无 `split` 列，仓库也无切分生成脚本或 split manifest | 公开信息缺口 |
| 完整 297,962 条训练表能否一键下载 | 当前不能。作者仓库没有主训练 CSV | 公开信息缺口 |
| 代码能否下载 | 可以。训练、设计、预测代码和五组模型权重已公开 | 已确认 |
| 是否能精确重训作者模型 | 当前公开资产不足以支持逐行一致的精确重训 | 结论明确 |

## 二、证据等级

本报告用四种标签区分结论来源：

- **[论文明确]**：正文、Methods 或补充材料直接陈述。
- **[本报告复核]**：对官方 XLSX、图中样本数、公开代码或 SRA 元数据重新统计所得。
- **[合理推断]**：由多个公开证据共同支持，但作者没有直接给出完整映射。
- **[公开信息缺口]**：复现需要的字段或文件没有出现在当前公开资产中。

## 三、数据集整体结构

### 3.1 主任务与辅助任务

| 数据层 | 规模 | 作用 | 是否进入主 PE2/PE4 训练 | 公开形式 |
| --- | ---: | --- | --- | --- |
| Lib-MMR | 10,000 个文库设计；36,560 个非空效率值 | 系统研究不同 mismatch/indel 对 MMR 的影响 | 是 | Supplementary Table 4 |
| Lib-CV | 10,406 个文库设计；38,209 个非空效率值 | 校正 ClinVar 致病变异，并比较 silent edit 方案 | 是 | Supplementary Table 5 |
| 本研究新数据合计 | 20,406 个设计；74,769 个非空效率值 | 新的四条件训练和测试来源 | 是 | 同一官方 XLSX |
| Mathis et al. 数据 | Supplementary Fig. 4 中 20 个训练数据条形 | PRIDICT/PRIDICT2 来源，扩展细胞和 PE 环境 | 是 | 需回到原研究资产；OptiPrime 未发布统一副本 |
| Yu et al. 数据 | Supplementary Fig. 4 中 18 个训练数据条形和 18 个测试数据条形 | DeepPrime 来源，扩展细胞、editor 和 scaffold 环境 | 是 | 需回到原研究资产；OptiPrime 未发布统一副本 |
| 合成 heteroduplex | 64,000,000 | 预训练 HetFormer | 预训练阶段 | 生成代码公开，静态样本未公开 |
| PE3/PE5 | 940 条配对效率，159 个 prime edits | 从 PE2/PE4 机制量迁移到加 nicking sgRNA 的任务 | 独立下游任务 | 论文/补充材料；无统一 tidy 表 |
| twinPE | 667 条结果，4 个内源位点 | 检验双 pegRNA 场景的迁移能力 | 未用于 OptiPrime 主训练 | 论文/补充材料；来源含既有研究 |
| 前瞻实验 | ATP1A3、CFTR、COL7A1、KIF1A 等 | 治疗场景验证 | 独立验证 | Supplementary Table 3 主要给 guide 序列 |

### 3.2 “设计数”和“实验结果数”的区别

Supplementary Table 4 和 5 每一行代表一个文库设计。每个设计最多对应四个条件：

- HEK293T + PE2
- HEK293T + PE4
- HeLa + PE2
- HeLa + PE4

因此，20,406 行设计最多可产生：

```text
20,406 designs x 4 conditions = 81,624 possible outcomes
```

官方表中实际有 74,769 个非空编辑效率，覆盖率为 91.60%；6,855 个设计-条件组合缺少效率值。表中没有逐行缺失原因字段，后续清洗时应保留原始缺失状态。

## 四、本研究新数据的详细介绍

### 4.1 实验方式

**[论文明确]** 作者将 pegRNA 与对应 target 配对装入慢病毒文库，以 MOI < 0.3 转导，尽量让单个细胞只整合一个文库成员。随后导入 prime editor 并测量编辑结果。

四个主要条件覆盖：

- HEK293T：部分 MMR 缺陷；
- HeLa：MMR 功能较完整；
- PE2：常规 prime editing 条件；
- PE4：加入 MLH1dn 抑制 MMR 的条件。

工作簿列名使用 PE2/PE4，Supplementary Fig. 4 同时表明本研究四组数据使用 PEmax 蛋白和 epegRNA，PE4 组再包含 MLH1dn。规范化时建议分别保存概念层的 `pe_type` 和实验层的 protein/pegRNA/MLH1dn modality，避免丢失真实实验配置。

这套配对文库适合比较序列设计与实验环境。它主要反映整合型 reporter 场景，不能直接等同于所有内源染色质位点的效果。

### 4.2 Lib-MMR

**用途**：系统覆盖 substitution、insertion、deletion 及组合编辑，研究 MMR 对不同 heteroduplex 结构的响应。

**[本报告复核]** Supplementary Table 4 正好有 10,000 行，分类如下：

| 设计类别 | 行数 |
| --- | ---: |
| 单碱基替换 | 1,592 |
| 2-5 bp 连续替换 | 2,792 |
| 2-5 bp 非连续替换 | 2,780 |
| <=10 bp deletion | 1,000 |
| <=10 bp insertion | 1,000 |
| PAM edit + deletion | 400 |
| PAM edit + insertion | 400 |
| 既有内源位点阳性对照 | 36 |
| **合计** | **10,000** |

论文说明其中主体设计覆盖 200 个随机选取的人外显子位点，并额外纳入 36 个既有内源位点阳性对照。

**分布特征与使用边界**：

- 作者用经验规则优先设计预期较高效的 pegRNA，因此该文库并非全设计空间的均匀随机样本。
- paired-library 的 PBS 长度固定为 13。只用这一新文库无法学习 PBS 长度变化的效应。
- 工作簿中有 208 个不同的 `Designed 5G pegRNA spacer` 字符串；该数量不能直接替代论文的 target-site 数。

### 4.3 Lib-CV

**用途**：校正 ClinVar 中 944 个蛋白编码区致病变异，并比较直接校正与附加 silent edit 的候选设计。

**[论文明确]** 每个变异包含一个直接校正方案，并设计最多九个附加 benign silent edit 的 pegRNA 方案。

**[本报告复核]** Supplementary Table 5 的公开表格特征为：

- 10,406 行设计；
- 944 个不同的 `mutation_name`；
- 605 个基因；
- 938 个不同的 `spacer` 字符串；
- 每个 `mutation_name` 对应 1-12 行，平均约 11.0 行。

公开表中的单个变异行数上限达到 12，高于“直接校正 + 最多九个 silent-edit 方案”的简单十行理解。可能存在多个候选系列或其他设计展开方式；工作簿没有提供可验证这一层关系的 `candidate_set_id`。建模时应按公开行保持原样，并向作者索取该层设计说明。

### 4.4 四个条件的实测数量

| 文库 | HEK293T PE2 | HEK293T PE4 | HeLa PE2 | HeLa PE4 | 非空效率合计 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lib-MMR | 8,906 | 8,872 | 9,387 | 9,395 | 36,560 |
| Lib-CV | 8,930 | 8,874 | 10,207 | 10,198 | 38,209 |
| **合计** | **17,836** | **17,746** | **19,594** | **19,593** | **74,769** |

补充质量统计：

| 项目 | Lib-MMR | Lib-CV |
| --- | ---: | ---: |
| 理论最大 outcome 数 | 40,000 | 41,624 |
| 实际非空 outcome 数 | 36,560 | 38,209 |
| 覆盖率 | 91.40% | 91.80% |
| 四个条件均有值的设计 | 8,638 | 8,748 |
| 至少一个条件有值的设计 | 9,650 | 10,284 |

四个 `editing` 列全部处于 0-1 区间，表示比例。若报告百分比，需要乘以 100。原始分数应继续保留 0-1 口径。

## 五、作者的数据划分

### 5.1 论文明确的原则

**[论文明确]** 主训练数据按 protospacer sequence 分成五份，以减少同一 protospacer 跨折造成的信息泄漏。每次用四份训练、一份验证，完成 fivefold cross-validation。

这意味着：

- 切分单位是 protospacer group；
- 同一 protospacer 的多种 PBS、RTT、编辑或实验条件应留在同一折；
- 每一折大致为 80% 训练、20% 验证；
- 由于 group 大小不同，每折行数不会严格相等。

### 5.2 新数据的交叉验证池与独立测试集

Supplementary Fig. 4 同时给出了四个新数据环境的交叉验证池和 held-out test 数量。与官方 XLSX 的四列非空计数相加核对后完全一致。

| 新数据环境 | 五折交叉验证池 | Held-out test | 完整非空数 | 测试占比 |
| --- | ---: | ---: | ---: | ---: |
| HEK293T PE2 | 15,678 | 2,158 | 17,836 | 12.10% |
| HEK293T PE4 | 15,598 | 2,148 | 17,746 | 12.10% |
| HeLa PE2 | 17,160 | 2,434 | 19,594 | 12.42% |
| HeLa PE4 | 17,158 | 2,435 | 19,593 | 12.43% |
| **合计** | **65,594** | **9,175** | **74,769** | **12.27%** |

**[公开信息缺口]** 目前只能恢复每个环境的规模，无法确定 XLSX 中哪些具体行属于 held-out test，或属于五折中的哪一折。

### 5.3 全部来源在 Supplementary Fig. 4 中的划分

图注明确：蓝色为本研究，绿色为 Mathis et al.，紫色为 Yu et al.。本报告逐项转录每根条形上的数据量并求和：

| 数据来源 | 训练/CV 条形数 | 训练/CV 条形总和 | Held-out 条形数 | Held-out 总和 | 评估方式 |
| --- | ---: | ---: | ---: | ---: | --- |
| 本研究 | 4 | 65,594 | 4 | 9,175 | 五折 CV + 独立测试 |
| Mathis et al. | 20 | 174,067 | 0 | 0 | nested cross-validation |
| Yu et al. | 18 | 56,301 | 18 | 11,334 | 五折 CV + 独立测试 |
| **图中合计** | **42** | **295,962** | **22** | **20,509** | - |

图中 42 根训练条形代表 source datasets。正文的“40 experimental contexts”是实验环境口径；多个 source datasets 可以共享一个环境。公开资料没有给出 42 个数据集到 40 个环境的统一映射表。

### 5.4 297,962 与 Supplementary Fig. 4 的 2,000 条差额

这里存在一个需要保留的复现差异：

```text
正文联合训练数据：              297,962
Supplementary Fig. 4 训练条形：295,962
差额：                            2,000
```

图注将条形上的数字定义为各 training set 的总数据点数。逐项相加后比正文少 2,000。公开材料没有说明过滤、加权、重复记录或其他口径如何形成该差额。

同时，图中另列 held-out test 共 20,509 条。训练条形与测试条形相加为 316,471；这个数也与正文 297,962 不一致。当前缺少统一 row manifest，本报告保留三个原始口径，不做无证据合并。

### 5.5 代码如何使用 split

公开训练代码提供了读取既有 split 标签的逻辑：

- [`scripts/pe/1_train.py`](https://github.com/alvin-hsu/optiprime-src/blob/main/scripts/pe/1_train.py) 调用 `dataset.split_preset(train_args.val_split)`；
- [`reaction/rx_dataset.py`](https://github.com/alvin-hsu/optiprime-src/blob/main/reaction/rx_dataset.py) 将 `split != fold_id` 作为训练，将 `split == fold_id` 作为验证；
- [`scripts/pe/pe_utils.py`](https://github.com/alvin-hsu/optiprime-src/blob/main/scripts/pe/pe_utils.py) 把 `split` 设为可选列，缺失时默认 `NaN`。

仓库里没有生成 protospacer 五折标签的脚本，也没有主训练 CSV。Supplementary Tables 3-5 均没有 `split` 或 `heldout` 列。

仓库包含 `weights/model_1` 至 `weights/model_5` 五组权重，这与五模型集成相符。权重元数据只记录模型结构参数，没有训练折、随机种子、输入文件哈希或样本清单；五组权重与五折的精确对应关系属于合理推断。

## 六、官方 Supplementary Tables 3-5 内容

官方文件：[`41587_2026_3261_MOESM3_ESM.xlsx`](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41587-026-03261-7/MediaObjects/41587_2026_3261_MOESM3_ESM.xlsx)

| Sheet | 数据行 | 列数 | 主要内容 |
| --- | ---: | ---: | --- |
| `Supp Table 3 Endo_gRNAs` | 283 | 15 | 前瞻/内源实验用 (e)pegRNA 与 nsgRNA 序列、editor 和 figure label |
| `Supp Table 4 LibMMR` | 10,000 | 23 | Lib-MMR 序列设计、barcode、四条件 editing/indel |
| `Supp Table 5 LibCV` | 10,406 | 22 | ClinVar mutation、gene、spacer、extension、target、四条件 editing/indel |

### 6.1 Lib-MMR 关键字段

- 标识与分组：`ID`, `Name, spacer-target`, `Design category`, `Name`
- 序列设计：`PBS`, `Designed 5G pegRNA spacer`, `Homology arm`
- extension：`Designed pegRNA extension (pbs-edit-hom)`, `Designed pegRNA extension (hom-edit-pbs)`
- target：未编辑和已编辑 target 的两个方向版本
- 标签：四组 `*_editing` 和对应的四组 `*_indel`

### 6.2 Lib-CV 关键字段

- 变异信息：`mutation_name`, `gene`
- pegRNA 组成：`spacer`, `pbs_bind`, `edit_product`, `homology_arm`, `extension`
- target：`unedited_target`, `edited_target`
- 合成序列：`designed_oligo`, `designed_oligo_revcom`
- 标签：四组 `*_editing` 和对应的四组 `*_indel`

### 6.3 与作者训练 CSV 的字段差异

公开代码要求训练数据至少有：

```text
spacer, rtt, pbs, full_unedited, full_edited
```

代码还会使用或补默认值：

```text
scaffold_name, linker, motif, cas9_type, cas9_pam, rt_name,
pe_type, group, time, split, weight, edited_frac, indel_frac
```

Supplementary XLSX 没有直接采用这套训练 schema，也缺少 `group`、`time`、`weight`、`split` 等关键训练字段。将 XLSX 转成作者训练输入时，需要明确：

1. PBS/RTT 的方向与 RNA/DNA 字母转换；
2. `full_unedited` 和 `full_edited` 的窗口边界；
3. PE2/PE4、cell type、scaffold、motif 的编码；
4. 缺失 outcome 的处理；
5. protospacer 分组和测试集标志。

直接改列名无法保证等价重训。

## 七、64 million 合成预训练数据

### 7.1 生成规则

**[论文明确]** 合成数据粗略模拟 ClinVar 致病变异分布：

- 60% substitution；
- 20% insertion；
- 20% deletion；
- 在基础编辑上继续加入 substitution，模拟 coding region 的 silent edits。

HetFormer 的预训练任务包括：

- 随机 mask 碱基并预测原碱基；
- 判断 substitution、pure insertion、pure deletion 或 mixed edit；
- 对 substitution 预测更容易被 MMR 识别的 SNP/mismatch 类别和 mismatch 数量；
- 对 insertion/deletion 预测长度；
- 对 mixed edit 预测两条链长度比的对数。

### 7.2 可复现性状态

作者公开了 `scripts/pe/0_pretrain_edit.py` 和随机编辑生成器。脚本按 batch 即时生成样本，因此 64 million 更接近训练期间消费的随机样本流。

当前缺少：

- 论文实际运行的完整命令；
- 产生 64 million 样本的 step/batch 配置记录；
- 该次运行的完整随机状态；
- 静态合成样本清单或哈希；
- 独立的预训练 checkpoint 清单与数据 manifest。

代码的 `--seed` 进入 JAX 随机数流程，Python `random` 与 NumPy 的生成过程没有在该脚本中用同一 seed 显式固定。多进程 batch 生成也会影响样本顺序。现有脚本可以生成同分布数据，无法逐样本重放论文的 64 million 数据流。

## 八、其他任务数据

### 8.1 PE3/PE5

**[论文明确]** 作者汇总 940 个 PE3 或 PE5 效率，并为其配对 PE2 或 PE4 效率，共覆盖 159 个在人内源位点上的 prime edits。该任务还使用 nick offset、homology offset、PE3b、PE type 和 cell type 等特征。

建议将其建成独立的 `pe3_pe5` task，保留 pegRNA、nsgRNA、配对 PE2/PE4 outcome 和来源实验。它不应与 74,769 条 paired-library outcome 直接拼成同一标签列。

### 8.2 twinPE

**[论文明确]** 论文评估 667 个 twinPE outcomes，覆盖 4 个内源位点。OptiPrime 没有用 twinPE 数据训练，这部分是迁移能力验证。

建议将两条 pegRNA 的身份、方向、间距和来源文献作为独立字段保存。单 pegRNA 的 `design_id` 无法完整表示 twinPE pair。

### 8.3 前瞻实验

ATP1A3 的 D801N、E815K、L839P、G947R 等 arrayed test set，以及后续 CFTR、COL7A1、KIF1A 等实验，承担前瞻验证角色。Supplementary Table 3 的 283 行主要提供 guide 序列和 figure 对应关系，并非主训练标签表。

## 九、下载方式

### 9.1 推荐下载顺序

| 优先级 | 文件 | 用途 | 推荐程度 |
| ---: | --- | --- | --- |
| 1 | Supplementary Tables 3-5 XLSX | 直接读取新文库设计和 74,769 个 outcome | 必下 |
| 2 | Supplementary Information PDF | 获取模型说明、图 S4 切分数和实验细节 | 必下 |
| 3 | `optiprime-src` | 检查输入 schema、模型代码和权重 | 建模时下载 |
| 4 | PRJNA1314411 RunInfo | 先核对 SRA 样本名称和规模 | 重做测序时下载 |
| 5 | SRA FASTQ | 从原始 reads 重跑分析 | 有明确需求后下载 |

### 9.2 下载处理后数据和补充材料

```bash
mkdir -p optiprime_public

curl -L \
  'https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41587-026-03261-7/MediaObjects/41587_2026_3261_MOESM3_ESM.xlsx' \
  -o optiprime_public/optiprime_supplementary_tables_3_5.xlsx

curl -L \
  'https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41587-026-03261-7/MediaObjects/41587_2026_3261_MOESM1_ESM.pdf' \
  -o optiprime_public/optiprime_supplementary_information.pdf
```

人工下载入口：

- [Nature 论文页](https://www.nature.com/articles/s41587-026-03261-7)
- [Supplementary Information PDF](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41587-026-03261-7/MediaObjects/41587_2026_3261_MOESM1_ESM.pdf)
- [Supplementary Tables 3-5 XLSX](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41587-026-03261-7/MediaObjects/41587_2026_3261_MOESM3_ESM.xlsx)

### 9.3 下载代码与权重

```bash
git clone https://github.com/alvin-hsu/optiprime-src.git
cd optiprime-src

python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

官方仓库：[`alvin-hsu/optiprime-src`](https://github.com/alvin-hsu/optiprime-src)

仓库包含：

- `scripts/pe/0_pretrain_edit.py`：HetFormer 预训练；
- `scripts/pe/1_train.py`：OptiPrime 主训练；
- `reaction/`：反应图和数据切分执行逻辑；
- `weights/model_1` 至 `weights/model_5`：五组推理权重；
- `DESIGN_PE.py` 和 `PREDICT_PE.py`：设计与预测入口。

仓库未包含完整训练数据目录、官方 split 文件或端到端重训命令。

### 9.4 下载 SRA 元数据

论文的数据可用性声明给出：

- 本研究原始测序：[`PRJNA1314411`](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA1314411)
- 本文复用的既有 SRA：[`PRJNA735408`](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA735408)、[`PRJNA1055086`](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA1055086)、[`PRJNA1211588`](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA1211588)

先下载 RunInfo：

```bash
curl -L \
  'https://trace.ncbi.nlm.nih.gov/Traces/sra-db-be/runinfo?acc=PRJNA1314411' \
  -o PRJNA1314411_runinfo.csv

awk -F, 'NR > 1 && $1 != "" {print $1}' \
  PRJNA1314411_runinfo.csv > SraAccList.txt
```

### 9.5 下载 FASTQ

安装 [NCBI SRA Toolkit](https://www.ncbi.nlm.nih.gov/sra/docs/sradownload/) 后：

```bash
prefetch --option-file SraAccList.txt

mkdir -p fastq
while IFS= read -r run; do
  fasterq-dump --split-files --threads 8 --outdir fastq "$run"
done < SraAccList.txt
```

下载前应先查看 RunInfo 的 `LibraryName`、`SampleName`、`LibrarySource` 和物种，并建立 run 到实验的映射。

**[本报告复核，2026-08-13 快照]** PRJNA1314411 当前 RunInfo 有：

- 264 个 run/experiment；
- 8,856,619 spots；
- 2,244,079,791 bases；
- RunInfo 的 `size_MB` 合计 772 MB；
- 全部为 Illumina MiSeq、single-end、AMPLICON；
- 184 个 `GENOMIC`，80 个 `TRANSCRIPTOMIC`；
- 当前 264 行 `ScientificName` 均为 `Mus musculus`。

BioProject 标题写 human and mouse，当前 RunInfo 却全部登记为小鼠。它更像论文原始测序资产的一个集合，尚不能从公开元数据直接确认 Lib-MMR/Lib-CV 每一行与 SRA run 的对应关系。若目标只是训练模型，优先使用处理后 XLSX；若要复算 reads 到效率，需要向作者索取 run manifest 和分析参数。FASTQ 解压后会明显大于归档体积，建议预留至少 10 GB 工作空间。

## 十、快速复算 74,769 的方法

```python
import pandas as pd

path = "optiprime_public/optiprime_supplementary_tables_3_5.xlsx"
editing_cols = [
    "HEK293T_PE2_editing",
    "HEK293T_PE4_editing",
    "HeLa_PE2_editing",
    "HeLa_PE4_editing",
]

lib_mmr = pd.read_excel(path, sheet_name="Supp Table 4 LibMMR")
lib_cv = pd.read_excel(path, sheet_name="Supp Table 5 LibCV")

mmr_counts = lib_mmr[editing_cols].notna().sum()
cv_counts = lib_cv[editing_cols].notna().sum()
total_counts = mmr_counts + cv_counts

print(total_counts)
print("total =", int(total_counts.sum()))
assert int(total_counts.sum()) == 74_769
```

预期输出：

```text
HEK293T_PE2_editing    17836
HEK293T_PE4_editing    17746
HeLa_PE2_editing       19594
HeLa_PE4_editing       19593
total = 74769
```

## 十一、可复现性与数据质量审计

| 审计项 | 状态 | 影响 |
| --- | --- | --- |
| 新数据 outcome 总数 | 通过 | 74,769 可独立复算 |
| XLSX 行数和 sheet | 通过 | 两个主文库完整可读 |
| 标签单位 | 通过 | 0-1 fraction，可稳定转成百分比 |
| 缺失值 | 有缺口 | 6,855 个潜在 outcome 缺失，无逐行原因 |
| 1,290 target sites | 有缺口 | 无 canonical target-site ID，无法复算 |
| Held-out 数量 | 通过 | 四个新环境合计 9,175 |
| Held-out 行身份 | 有缺口 | 无逐行 flag |
| 五折原则 | 通过 | protospacer-stratified/grouped fivefold |
| 五折逐行标签 | 有缺口 | 无 split 文件、seed 或生成脚本 |
| 完整联合训练表 | 有缺口 | 无 297,962 行统一 CSV/Parquet |
| 正文总数与图 S4 | 不一致 | 差 2,000，需要作者说明 |
| 合成预训练分布 | 基本公开 | 可生成同分布样本 |
| 合成数据精确重放 | 有缺口 | RNG 状态、命令和静态 manifest 缺失 |
| 训练权重 | 已公开 | 可用于推理和近似复现 |
| 权重 lineage | 有缺口 | 缺 fold、seed、data hash、commit manifest |
| 原始 SRA | 已公开 | run 到文库行的映射仍缺失 |
| 代码许可证 | 需澄清 | 论文写 noncommercial；仓库快照无 `LICENSE` 文件 |

### 11.1 主要偏倚

1. **高效设计富集**：Lib-MMR 和 Lib-CV 用经验规则预筛设计，训练分布偏向较合理的候选。
2. **PBS 长度固定**：paired-library PBS 长度为 13，新数据无法单独识别 PBS 长度的规律。
3. **reporter 与内源位点差异**：大量记录来自整合型 target library，染色质影响有限。
4. **四条件重复测量**：同一设计在多个条件下出现，按行随机切分会产生明显泄漏。
5. **环境不均衡**：广泛的多细胞/多 editor 覆盖主要来自既有研究，新实验集中于 HEK293T 和 HeLa。
6. **target ID 不透明**：论文 1,290 的定义无法用公开字段稳定重建。
7. **缺失机制不明**：缺失 outcome 可能来自测序覆盖或 QC，但官方表没有行级原因。

## 十二、接入当前 TFM 项目的建议

### 12.1 推荐的数据层级

将 OptiPrime 作为新的、带版本号的来源接入，保留现有 v1.1 数据包。建议至少建立：

```text
raw/
  optiprime_MOESM3_original.xlsx
lineage/
  optiprime_source_rows.parquet
canonical/
  optiprime_designs.parquet
  optiprime_on_target_observations.parquet
splits/
  optiprime_project_split_v1.parquet
reports/
  optiprime_ingestion_audit.md
```

### 12.2 建议保留的字段

- `source_dataset = optiprime_2026`
- `source_file_sha256`
- `source_sheet`
- `source_excel_row`
- `library_name = LibMMR | LibCV`
- `source_design_id`
- `mutation_name`、`gene`、`design_category`
- `spacer`、`pbs`、`rtt`、`extension`
- `full_unedited`、`full_edited`
- `cell_type`、`pe_type`、`editor_system`
- `editing_fraction`、`indel_fraction`
- `outcome_missing`、`missing_reason`
- `target_locus_id`、`protospacer_group_id`
- `author_split`、`project_split`

`source_*`、lineage 和 split 字段用于追踪与审计，应从模型特征中排除。

### 12.3 推荐切分规则

1. 将四个 condition 列转成长表，一行代表一个 design-condition observation。
2. 同一 protospacer 的全部设计和条件放入同一 split。
3. 能建立可靠 locus 映射时，优先用 `target_locus_id` 分组；映射缺失时保留 protospacer 分组并明确边界。
4. 官方 held-out 行身份未公开，无法宣称复现作者测试集。
5. 可以创建项目自己的确定性 split，发布稳定行 ID、seed、算法版本和 SHA-256，并命名为 `project_split`。
6. 全部插补、缩放、特征选择和表示压缩仅在训练折拟合。
7. Lib-MMR、Lib-CV、细胞、PE2/PE4 和 edit type 均应分层报告。

### 12.4 推荐的首轮实验

| 优先级 | 实验 | 目的 |
| ---: | --- | --- |
| P0 | 只读导入并复算 74,769 | 验证下载、字段、单位和缺失状态 |
| P0 | 建立 protospacer-grouped stable split | 防止四条件和多设计跨折泄漏 |
| P1 | 仅用公开 sequence/context 字段跑现有 F0/F1 baseline | 判断新数据带来的真实增益 |
| P1 | HEK293T -> HeLa 跨细胞评估 | 检验 MMR 环境迁移 |
| P1 | PE2 -> PE4 条件迁移 | 检验模型是否学到 MMR 相关差异 |
| P2 | Lib-MMR -> Lib-CV 跨文库评估 | 检验从结构覆盖到临床变异的迁移 |
| P2 | 与 OptiPrime 公布权重做同 split 对比 | 比较机制模型与现有 TFM 路线 |

## 十三、建议向作者索取的材料

为达到论文级精确复现，建议一次性索取：

1. 297,962 条联合训练记录的统一 CSV/Parquet；
2. 每行 `source_dataset`、`source_row_id`、`context_id`；
3. 40 个 experimental contexts 的定义表；
4. 42 个 Supplementary Fig. 4 source datasets 到 40 contexts 的映射；
5. held-out test 的逐行标志；
6. 五折 `split` 标签及 protospacer grouping 规则；
7. 所有随机 seed、训练命令和配置文件；
8. 297,962 与 295,962 相差 2,000 的解释；
9. 1,290 unique target sites 的定义和逐行映射；
10. `weight`、过滤和缺失 outcome 的生成规则；
11. Supplementary XLSX 到训练 schema 的转换脚本；
12. PRJNA1314411 run 到 library、condition、replicate 的 manifest；
13. 64 million 合成预训练的实际命令、随机状态和 checkpoint lineage；
14. 代码仓库的正式许可证文件。

论文的 Data availability 表示，额外重分析信息可向 lead contact 索取。联系人为 D.R.L.，论文列出的邮箱是 `drliu@fas.harvard.edu`。

## 十四、许可证与使用边界

- [Nature 论文页](https://www.nature.com/articles/s41587-026-03261-7) 标记为开放获取，页面给出 CC BY 4.0。
- 论文 Code availability 声明训练代码和前端代码按 noncommercial license 发布，OptiPrime webserver 也限定 noncommercial usage。
- 本次下载的 `optiprime-src` 快照中没有独立 `LICENSE` 文件。研究使用前可保留论文声明；再分发、商用或嵌入产品前应向作者确认具体许可条款。
- SRA 为公开测序数据，引用时应保留 BioProject、run accession 和原论文来源。

## 十五、本次核查文件与校验值

以下哈希对应 2026-08-13 获取的文件快照：

| 文件 | 大小 | SHA-256 |
| --- | ---: | --- |
| 用户提供论文 PDF `s41587-026-03261-7.pdf` | 2,697,332 bytes | `98333b596849a02c0b15a0ccc3c7eea6d585f0056b6373e0c995b4297afcb84c` |
| Supplementary Information PDF | 6,710,692 bytes | `7b51945dfebb8312161450c42e2b948e5dafc2471e27df8a76aebb0391e6f6a2` |
| Supplementary Tables 3-5 XLSX | 5,508,103 bytes | `af55814d2f8b9d5d5c54751581751678c0cddf678377e40551b2837b73a47ff1` |
| `optiprime-src` main branch ZIP 快照 | 4,060,075 bytes | `54f59a95b52366ed0c256c3a265390c291a7a23fdb16d1b440ccbb489542f07a` |

GitHub 的 `main` 分支后续可能更新，ZIP 哈希只标识本次快照。正式复现实验应记录 commit SHA。

## 十六、主要来源

1. Hsu A, Chen PJ, Li AH, et al. [Mechanistic machine learning for prediction of prime editing outcomes](https://www.nature.com/articles/s41587-026-03261-7). *Nature Biotechnology*. Published 12 August 2026.
2. [Supplementary Information](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41587-026-03261-7/MediaObjects/41587_2026_3261_MOESM1_ESM.pdf).
3. [Supplementary Tables 3-5](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41587-026-03261-7/MediaObjects/41587_2026_3261_MOESM3_ESM.xlsx).
4. [OptiPrime training and prediction code](https://github.com/alvin-hsu/optiprime-src).
5. [OptiPrime webserver](https://optipri.me/).
6. [NCBI BioProject PRJNA1314411](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA1314411).
7. [NCBI SRA download guide](https://www.ncbi.nlm.nih.gov/sra/docs/sradownload/).
8. Mathis N, Allam A, Kissling L, et al. [Predicting prime editing efficiency and product purity by deep learning](https://www.nature.com/articles/s41587-022-01613-7). *Nature Biotechnology*. 2023.
9. Yu G, Kim HK, Park J, et al. [Prediction of efficiencies for diverse prime editing systems in multiple cell types](https://doi.org/10.1016/j.cell.2023.03.034). *Cell*. 2023. [DeepPrime code](https://github.com/hkimlab/DeepPrime).
10. Mathis N, Allam A, Tálas A, et al. [Machine learning prediction of prime editing efficiency across diverse chromatin contexts](https://www.nature.com/articles/s41587-024-02268-2). *Nature Biotechnology*. 2025. [PRIDICT2 code](https://github.com/uzh-dqbm-cmi/PRIDICT2).

## 最终判断

这篇论文公开了足以开展新数据建模的核心处理后表格，Lib-MMR 与 Lib-CV 的 74,769 个效率值完整可复算。它还公开了训练代码和可直接推理的模型权重。

完整复刻论文训练过程仍受四个关键缺口限制：统一联合训练表、逐行 held-out/fold 标签、1,290 target-site 映射、完整训练 lineage。当前最稳妥的项目路线是先接入官方 XLSX，保留原始 lineage，发布项目自己的 protospacer/target-locus grouped stable split，并将其明确标记为项目重建切分。等作者补齐 manifest 后，再增加一条严格复现作者切分的 benchmark 路线。
