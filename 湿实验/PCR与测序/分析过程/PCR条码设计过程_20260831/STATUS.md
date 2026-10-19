# PCR + inline barcode 设计进度（2026-08-31）

更新：完整计算设计已交付至 `workspace/wangheyi/湿实验/02_扩增与测序/交付文件/PCR条码设计_20260831/`。主文件为该目录的Excel与“设计与使用说明.md”；本分析过程目录中的旧候选保留作过程证据，不作为订购清单。以下原始阶段记录仍保留，后续状态以交付目录为准。

本轮根据 reply.txt 与 HI-GEAS 指南确定：R1/R2各4万为4万对reads；不打断；F/R桥为33/34nt；引物结构为桥—8nt barcode—基因组核心。最终4个位点为FANCF/DNMT1/HEK3/EMX1。最终Primer-BLAST证据为FANCF/3_v3、DNMT1/7_v3、HEK3/1、EMX1/53_v3，均只报告真实靶区。40条完整引物、60个PCR样品到12库的映射和模拟拆分通过本轮计算核验。实际HeLa gDNA小试、对照处理记录及回收浓度仍待实验补充。

## 真实参考上下文核验

已从 NCBI nuccore 下载对应 GRCh38.p14 序列，并逐碱基比较项目 `workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/selected_tfm_gradient16.json` 中的 WT 上下文。4/4 完全一致（FANCF 需反向互补）。所有坐标均为 1-based、闭区间。

| 位点 | NCBI accession | 已核验上下文（基因组正链） | 原设计相对基因组方向 | 正链目标编辑 |
|---|---|---|---|---|
| FANCF | NC_000011.10 | chr11:22625674–22625944，271 bp | − | chr11:22625788 A>C |
| DNMT1 | NC_000019.10 | chr19:10133528–10133802，275 bp | + | chr19:10133644 A>G |
| HEK3 | NC_000009.12 | chr9:107422151–107422550，400 bp | + | chr9:107422356 T>A |
| EMX1 | NC_000002.12 | chr2:72933681–72934080，400 bp | + | chr2:72933874 G>T |

对应参考序列保存于本目录的 `*_GRCh38_plus.fasta`。FANCF 的设计定向 T>G 与正链 A>C 是同一改变。此前文件将 TGG>GGG 标为“PAM破坏”有误：GGG 仍为 NGG。不要更改已合成的目标编辑来迎合该错误注释。

参考序列下载模式：`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=nuccore&id=ACCESSION&seq_start=START&seq_stop=END&rettype=fasta&retmode=text`。真实 URLs 和区间可由上述表与实际 FASTA header 复核。

参考基因组一致不能证明本实验 HeLa 亚系的基因型、拷贝数或 primer binding sites 均无变异。

## 已完成的引物初筛

- 使用项目 `.venv` 的 primer3-py 2.3.0；可重跑脚本 `design_genomic_primers.py`，参数和所有候选保存在 `genomic_primer_candidates.json`。
- 已将16条 pegRNA 与其对应 GenScript FASTA 构建的 pegRNA + 7T 终止区核对。不同长度 pegRNA 可相互包含，不能用全文件 substring 唯一性判断构建身份；脚本按构建名称和终止区联合核验。
- 候选均使用现有基因组上下文，避免 programmed edit 落在引物结合位点；未添加任何假定的测序接头。
- 第一轮按190–230 bp基因组片段、Tm约60°C、相近成对Tm、无连续4个相同碱基等条件筛选。读段几何预算暂用8-nt barcode，尚未选择 barcode 序列。
- DNMT1 的近端反向引物区域有 C4/T4；保留同聚物约束时，编辑在反向 PE150 读段中较靠后。实际读长、可读穿的固定序列、质量截断需确认后重新评价。

## Primer-BLAST 初筛记录

每次提交和结果均保存为 `primerblast_<locus>_<candidate>.*` 及带 UTC 时间戳的 HTML/JSON。candidate 是本轮 JSON 中的零基数组索引，不是 pegRNA rank。

检查背景：RefSeq Reference Genome Database，人类；最大潜在产物3000 bp，BLAST word size 7、E=30000、最多50000条目标序列。表单 mismatch 的 value=2 实际对应3个 mismatch（字段选项从0开始），报告显示为总 mismatch 3、末端5 bp中 mismatch 3；忽略阈值6。F/F、R/R产物也属于检查范围。

| 位点/候选 | 靶片段 | 初筛观察 | 当前状态 |
|---|---:|---|---|
| FANCF / 0 | 220 bp | 仅列出真实chr11靶区 | 暂存；最终放行前需用完整显式参数请求再核验 |
| DNMT1 / 0 | 223 bp | 额外1476 bp潜在F/F产物 | 未放行 |
| DNMT1 / 1 | 227 bp | 额外1655 bp潜在F/R产物 | 未放行，继续比较候选 |
| HEK3 / 0 | 223 bp | 额外1278 bp潜在F/R产物 | 不作为优先候选 |
| HEK3 / 1 | 205 bp | 仅列出真实chr9靶区 | 当前优先候选，完整带尾引物仍待核验 |
| EMX1 / 0 | 194 bp | 包括247 bp近尺寸潜在非目标产物 | 从最终待选中排除 |
| EMX1 / 2 | 192 bp | 247 bp产物不再出现；仍有704/2060/2342 bp潜在产物 | 未放行，继续比较候选 |

原始输入为部分 FASTA，NCBI 会把真实的基因组靶区也列到“potentially unintended templates”，需按 accession、坐标、序列人工识别，不能将页面总提示直接等同于真实非特异。

第一轮请求未显式提供无需重新设计时的部分 Primer3 字段，NCBI“Search Summary”相应字段显示异常数值。它们不能作为本地 Primer3 的参数证据。已在提交脚本中修正完整字段；后续 DNMT1/1、HEK3/1、EMX1/2 的回显参数正确。初轮只用于定位和风险预筛，最终版应统一用完整参数记录复核。所有原始结果保留。

## 生工PDF能说明和不能说明的内容

来源：用户提供的《13. 基因编辑产物测序分析报告模版——2025. V1(1).pdf》，13个物理页。

- PDF第11–12页（印刷页10–11）同时列NovaSeq6000/MiSeq及PE150/PE300，注明以合同仪器为准。示例R1/R2均58327条、各17556427 bases，计算为每条301 nt；仅能判断示例，不能指定本单。
- 未定义本订单“4万条”是原始 read pairs、R1+R2的reads总和、clean合并序列，还是最终可分组序列。
- 写了两步PCR建库及P5/P7 index，但没有提供具体第一轮建库引物、通用接头和 inline barcode 保留策略。
- 默认分析含 de novo 去嵌合体和Top20展示。需要保留按index分库的原始R1/R2，先拆 inline barcode，再统计所有合格目标 reads 的 programmed edit；Top20展示不等于完整编辑效率。

## 下一步

1. 取得生工实际建库引物/接头接口及读长、额度定义。若在barcode内侧用基因引物再次扩增，新产物可能丢失barcode；必须先解决。
2. 继续DNMT1和EMX1基因组引物筛选，必要时评估更短但仍保留充分编辑两侧序列的片段；不要通过屏蔽非目标命中来获得“通过”。
3. 加入barcode和必要通用序列后检查完整oligo发卡/二聚体与读段布局。考虑跨重复轮换barcode身份，避免barcode与TFM效率等级完全混杂。
4. 交付最终序列、扩增区间、60个PCR样品到12个文库的映射、等摩尔混样计算和可验证的拆分规则。当前没有创建或交付最终Excel下单文件。
