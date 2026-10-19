# TFM Writing：Abstract 合集（英中注释版）

本合集收录 `TFM writing/` 文件夹中 **10 篇不同文章**的 Abstract。文件夹内的 `Easy Prime.pdf` 与 `2021_Easy-Prime.pdf`、`PrimeDsign.pdf` 与 `2021_PrimeDesign.pdf` 分别为同一篇文章的重复副本，因此各合并为一项。

排序规则：按论文首次正式在线发表日期（Published / Version of record）从早到晚排列。标注规则：在英文摘要中，对影响理解的学术词汇和专业表达，在其首次出现处用括号标注中文；常用缩写同时保留。每篇英文摘要后附整段中文翻译。

## 目录

1. Predicting the efficiency of prime editing guide RNAs in human cells（DeepPE）
2. PrimeDesign software for rapid and simplified design of prime editing guide RNAs
3. Easy-Prime: a machine learning-based prime editor design tool
4. Predicting prime editing efficiency and product purity by deep learning（PRIDICT）
5. Prediction of prime editing insertion efficiencies using sequence features and DNA repair determinants（MinsePIE）
6. Prediction of efficiencies for diverse prime editing systems in multiple cell types（DeepPrime）
7. Design of prime-editing guide RNAs with deep transfer learning（OPED）
8. Machine learning prediction of prime editing efficiency across diverse chromatin contexts（PRIDICT2.0）
9. Systematic pegRNA design with PRIDICT2.0 and ePRIDICT for efficient prime editing
10. Mechanistic machine learning for prediction of prime editing outcomes（OptiPrime）

---

## 1. Predicting the efficiency of prime editing guide RNAs in human cells

- **简称/工具：** DeepPE
- **来源文件：** `2021_DeepPE.pdf`
- **发表时间：** 2020-09-21
- **DOI：** 10.1038/s41587-020-0677-y

### Abstract（难词注释版）

Prime editing（先导编辑） enables the introduction of virtually（几乎） any small-sized genetic change without requiring donor DNA（供体 DNA） or double-strand breaks（DNA 双链断裂）. However, evaluation of prime editing efficiency requires time-consuming experiments, and the factors that affect efficiency have not been extensively investigated（广泛研究）. In this study, we performed high-throughput evaluation（高通量评估） of prime editor 2 (PE2) activities in human cells using 54,836 pairs of prime editing guide RNAs (pegRNAs，先导编辑引导 RNA) and their target sequences. The resulting data sets allowed us to identify factors affecting PE2 efficiency and to develop three computational models（计算模型） to predict pegRNA efficiency. For a given target sequence, the computational models predict efficiencies of pegRNAs with different lengths of primer binding sites（引物结合位点，PBS） and reverse transcriptase templates（逆转录模板，RTT） for edits of various types and positions. Testing the accuracy of the predictions using test data sets that were not used for training, we found Spearman’s correlations（斯皮尔曼相关系数） between 0.47 and 0.81. Our computational models and information about factors affecting PE2 efficiency will facilitate（促进） practical application of prime editing.

### 中文翻译

先导编辑无需供体 DNA 或造成 DNA 双链断裂，便能够引入几乎任何小尺度遗传改变。然而，评估先导编辑效率需要耗时的实验，影响编辑效率的因素也尚未得到广泛研究。本研究使用 54,836 对先导编辑引导 RNA（pegRNA）及其靶序列，在人类细胞中对先导编辑器 2（PE2）的活性进行了高通量评估。所得数据集使研究者能够识别影响 PE2 效率的因素，并开发出三个用于预测 pegRNA 效率的计算模型。对于给定靶序列，这些模型可以预测具有不同引物结合位点（PBS）长度和逆转录模板（RTT）长度、并针对不同编辑类型和位置的 pegRNA 效率。在未参与训练的测试数据集上进行评估时，预测结果的斯皮尔曼相关系数为 0.47–0.81。这些计算模型及有关 PE2 效率影响因素的信息，将有助于推动先导编辑的实际应用。

---

## 2. PrimeDesign software for rapid and simplified design of prime editing guide RNAs

- **简称/工具：** PrimeDesign
- **来源文件：** `2021_PrimeDesign.pdf`、`PrimeDsign.pdf`（重复副本）
- **发表时间：** 2021-02-15
- **DOI：** 10.1038/s41467-021-21337-7

### Abstract（难词注释版）

Prime editing (PE，先导编辑) is a versatile（用途广泛的） genome editing technology, but design of the required guide RNAs is more complex than for standard CRISPR-based nucleases（核酸酶） or base editors（碱基编辑器）. Here we describe PrimeDesign, a user-friendly, end-to-end（端到端的） web application and command-line tool for the design of PE experiments. PrimeDesign can be used for single and combination editing applications, as well as genome-wide（全基因组范围的） and saturation mutagenesis screens（饱和诱变筛选）. Using PrimeDesign, we construct PrimeVar, a comprehensive and searchable database that includes candidate prime editing guide RNA (pegRNA，先导编辑引导 RNA) and nicking sgRNA (ngRNA，切口单导 RNA) combinations for installing or correcting >68,500 pathogenic（致病性） human genetic variants from the ClinVar database. Finally, we use PrimeDesign to design pegRNAs/ngRNAs to install a variety of human pathogenic variants in human cells.

### 中文翻译

先导编辑（PE）是一项用途广泛的基因组编辑技术，但其所需引导 RNA 的设计，比标准 CRISPR 核酸酶或碱基编辑器的引导 RNA 设计更加复杂。研究者在此介绍 PrimeDesign：一款用于设计先导编辑实验、用户友好的端到端网页应用和命令行工具。PrimeDesign 可用于单一编辑和组合编辑，也可用于全基因组筛选与饱和诱变筛选。研究者利用 PrimeDesign 构建了 PrimeVar，这是一个全面且可检索的数据库，包含用于引入或纠正 ClinVar 数据库中超过 68,500 个人类致病遗传变异的候选 pegRNA 与切口 sgRNA（ngRNA）组合。最后，研究者利用 PrimeDesign 设计 pegRNA/ngRNA，并在人类细胞中引入了多种人类致病变异。

---

## 3. Easy-Prime: a machine learning-based prime editor design tool

- **简称/工具：** Easy-Prime
- **来源文件：** `2021_Easy-Prime.pdf`、`Easy Prime.pdf`（重复副本）
- **发表时间：** 2021-08-19
- **DOI：** 10.1186/s13059-021-02458-0

### Abstract（难词注释版）

Prime editing（先导编辑） is a revolutionary（革命性的） genome-editing technology that can make a wide range of precise edits in DNA. However, designing highly efficient prime editors (PEs，先导编辑器) remains challenging. We develop Easy-Prime, a machine learning-based（基于机器学习的） program trained with multiple published data sources. Easy-Prime captures both known and novel features（新特征）, such as RNA folding structure（RNA 折叠结构）, and optimizes feature combinations to improve editing efficiency. We provide optimized PE design for installation（引入） of 89.5% of 152,351 GWAS variants（全基因组关联研究变异）. Easy-Prime is available both as a command line tool（命令行工具） and an interactive PE design server at: http://easy-prime.cc/.

### 中文翻译

先导编辑是一项革命性的基因组编辑技术，能够对 DNA 实施多种精确编辑。然而，设计高效率的先导编辑器（PE）仍然具有挑战。研究者开发了 Easy-Prime，这是一款利用多个已发表数据源训练的机器学习程序。Easy-Prime 能够捕捉已知特征和 RNA 折叠结构等新特征，并优化特征组合以提高编辑效率。研究者针对 152,351 个全基因组关联研究（GWAS）变异中的 89.5%，给出了经过优化的先导编辑设计。Easy-Prime 同时提供命令行工具和交互式先导编辑设计服务器。

---

## 4. Predicting prime editing efficiency and product purity by deep learning

- **简称/工具：** PRIDICT
- **来源文件：** `PRIDICT.pdf`
- **发表时间：** 2023-01-16
- **DOI：** 10.1038/s41587-022-01613-7

### Abstract（难词注释版）

Prime editing（先导编辑） is a versatile genome editing tool but requires experimental optimization of the prime editing guide RNA (pegRNA，先导编辑引导 RNA) to achieve high editing efficiency. Here we conducted a high-throughput screen（高通量筛选） to analyze prime editing outcomes of 92,423 pegRNAs on a highly diverse set of 13,349 human pathogenic mutations（人类致病突变） that include base substitutions（碱基替换）, insertions and deletions. Based on this dataset, we identified sequence context features（序列上下文特征） that influence prime editing and trained PRIDICT (prime editing guide prediction), an attention-based bidirectional recurrent neural network（基于注意力机制的双向循环神经网络）. PRIDICT reliably predicts editing rates for all small-sized genetic changes with a Spearman’s R（斯皮尔曼相关系数） of 0.85 and 0.78 for intended and unintended edits, respectively. We validated PRIDICT on endogenous editing sites（内源编辑位点） as well as an external dataset and showed that pegRNAs with high (>70) versus low (<70) PRIDICT scores showed substantially increased prime editing efficiencies in different cell types in vitro（体外，12-fold） and in hepatocytes in vivo（体内肝细胞，tenfold）, highlighting the value of PRIDICT for basic and for translational research（转化研究） applications.

### 中文翻译

先导编辑是一种用途广泛的基因组编辑工具，但要获得较高的编辑效率，通常需要通过实验优化先导编辑引导 RNA（pegRNA）。研究者开展了一项高通量筛选，分析 92,423 条 pegRNA 对 13,349 种人类致病突变的先导编辑结果；这些突变类型高度多样，包括碱基替换、插入和缺失。基于该数据集，研究者识别出影响先导编辑的序列上下文特征，并训练了 PRIDICT（prime editing guide prediction）模型，这是一种基于注意力机制的双向循环神经网络。PRIDICT 能够可靠预测各种小尺度遗传改变的编辑率：对预期编辑和非预期编辑的预测，斯皮尔曼相关系数分别达到 0.85 和 0.78。研究者在内源编辑位点和一个外部数据集上验证了 PRIDICT，并发现与低分（<70）pegRNA 相比，高分（>70）pegRNA 在不同细胞类型的体外实验中可将先导编辑效率提高 12 倍，在体内肝细胞中可提高 10 倍，说明 PRIDICT 对基础研究和转化研究均具有价值。

---

## 5. Prediction of prime editing insertion efficiencies using sequence features and DNA repair determinants

- **简称/工具：** MinsePIE
- **来源文件：** `2023_MinsePIE.pdf`
- **发表时间：** 2023-02-16
- **DOI：** 10.1038/s41587-023-01678-y

### Abstract（难词注释版）

Most short sequences can be precisely written into a selected genomic target using prime editing（先导编辑）; however, it remains unclear what factors govern（决定） insertion. We design a library of 3,604 sequences of various lengths and measure the frequency of their insertion into four genomic sites in three human cell lines, using different prime editor systems in varying DNA repair contexts（DNA 修复背景）. We find that length, nucleotide composition（核苷酸组成） and secondary structure（二级结构） of the insertion sequence all affect insertion rates. We also discover that the 3′ flap nucleases（3′ 突出端核酸酶） TREX1 and TREX2 suppress（抑制） the insertion of longer sequences. Combining the sequence and repair features into a machine learning model, we can predict relative frequency of insertions into a site with R = 0.70. Finally, we demonstrate how our accurate prediction and user-friendly software help choose codon variants（密码子变体） of common fusion tags（融合标签） that insert at high efficiency, and provide a catalog of empirically determined（通过实验测定的） insertion rates for over a hundred useful sequences.

### 中文翻译

利用先导编辑，可以将大多数短序列精确写入选定的基因组靶点，但决定插入效率的因素仍不清楚。研究者设计了一个包含 3,604 条不同长度序列的文库，并在不同 DNA 修复背景下，使用多种先导编辑器系统，测量这些序列在三种人类细胞系的四个基因组位点中的插入频率。结果显示，插入序列的长度、核苷酸组成和二级结构都会影响插入率。研究者还发现，3′ 突出端核酸酶 TREX1 和 TREX2 会抑制较长序列的插入。将序列特征和修复特征整合进机器学习模型后，该模型能够预测某个位点中不同插入序列的相对频率，相关系数 R 为 0.70。最后，研究者展示了如何利用这一准确预测方法和用户友好软件，选择能够实现高效插入的常用融合标签密码子变体，并提供了一个目录，其中收录了超过一百条实用序列经实验测定的插入率。

---

## 6. Prediction of efficiencies for diverse prime editing systems in multiple cell types

- **简称/工具：** DeepPrime、DeepPrime-FT、DeepPrime-Off
- **来源文件：** `DeepPrime.pdf`
- **发表时间：** 2023-05-11
- **DOI：** 10.1016/j.cell.2023.03.034
- **原文栏目：** Summary（作用等同于 Abstract）

### Summary（难词注释版）

Applications of prime editing（先导编辑） are often limited due to insufficient efficiencies, and it can require substantial time and resources to determine the most efficient pegRNAs（先导编辑引导 RNA） and prime editors (PEs，先导编辑器) to generate a desired edit under various experimental conditions. Here, we evaluated prime editing efficiencies for a total of 338,996 pairs of pegRNAs including 3,979 epegRNAs（工程化 pegRNA） and target sequences in an error-free manner（无错误配对方式）. These datasets enabled a systematic determination（系统性确定） of factors affecting prime editing efficiencies. Then, we developed computational models, named DeepPrime and DeepPrime-FT, that can predict prime editing efficiencies for eight prime editing systems in seven cell types for all possible types of editing of up to 3 base pairs. We also extensively profiled（全面刻画） the prime editing efficiencies at mismatched targets（错配靶点） and developed a computational model predicting editing efficiencies at such targets. These computational models, together with our improved knowledge about prime editing efficiency determinants（效率决定因素）, will greatly facilitate prime editing applications.

### 中文翻译

先导编辑的应用经常受到效率不足的限制；在不同实验条件下，为了找出能够实现目标编辑的最高效 pegRNA 和先导编辑器（PE），往往需要投入大量时间和资源。研究者以无错误配对的方式，共评估了 338,996 对 pegRNA 与靶序列的先导编辑效率，其中包括 3,979 条工程化 pegRNA（epegRNA）。这些数据集使研究者能够系统确定影响先导编辑效率的因素。随后，研究者开发了名为 DeepPrime 和 DeepPrime-FT 的计算模型，可以针对 7 种细胞类型中的 8 种先导编辑系统，预测所有不超过 3 个碱基对的编辑类型的效率。研究者还全面分析了错配靶点处的先导编辑效率，并开发了一个预测此类靶点编辑效率的计算模型。这些计算模型，加上对先导编辑效率决定因素更深入的认识，将大幅促进先导编辑的应用。

---

## 7. Design of prime-editing guide RNAs with deep transfer learning

- **简称/工具：** OPED
- **来源文件：** `2023_OPED.pdf`
- **发表时间：** 2023-10-26
- **DOI：** 10.1038/s42256-023-00739-w

### Abstract（难词注释版）

Prime editors (PEs，先导编辑器) are promising genome-editing tools, but effective optimization of prime-editing guide RNA (pegRNA，先导编辑引导 RNA) design remains a challenge owing to the lack of accurate and broadly applicable（广泛适用的） approaches. Here we develop Optimized Prime Editing Design (OPED), an interpretable（可解释的） nucleotide language model（核苷酸语言模型） that leverages transfer learning（利用迁移学习） to improve its accuracy and generalizability（泛化能力） for the efficiency prediction and design optimization of pegRNAs. Comprehensive validations（全面验证） on various published datasets demonstrate its broad applicability in efficiency prediction across diverse scenarios. Notably, pegRNAs with high OPED scores consistently show significantly increased editing efficiencies. Furthermore, the versatility（通用性） and efficacy（有效性） of OPED in design optimization are confirmed by efficiently installing various ClinVar pathogenic variants（ClinVar 致病变异） using optimized pegRNAs in the PE2, PE3/PE3b and ePE editing systems. OPED consistently outperforms existing state-of-the-art（当前最先进的） approaches. We construct the OPEDVar database of optimized designs from over two billion candidates for all pathogenic variants and provide a user-friendly web application of OPED for any desired edit.

### 中文翻译

先导编辑器（PE）是很有前景的基因组编辑工具，但由于缺乏准确且广泛适用的方法，如何有效优化先导编辑引导 RNA（pegRNA）的设计仍是一项挑战。研究者开发了 Optimized Prime Editing Design（OPED），这是一种可解释的核苷酸语言模型，利用迁移学习提高 pegRNA 效率预测与设计优化的准确性和泛化能力。在多个已发表数据集上的全面验证表明，OPED 能够适用于多种场景下的效率预测。值得注意的是，OPED 评分较高的 pegRNA 始终表现出显著更高的编辑效率。此外，研究者在 PE2、PE3/PE3b 和 ePE 编辑系统中使用优化后的 pegRNA，高效引入了多种 ClinVar 致病变异，从而验证了 OPED 在设计优化方面的通用性和有效性。OPED 的表现持续优于已有的最先进方法。研究者还从超过 20 亿个候选方案中，为所有致病变异构建了优化设计数据库 OPEDVar，并提供了适用于任意目标编辑、用户友好的 OPED 网页应用。

---

## 8. Machine learning prediction of prime editing efficiency across diverse chromatin contexts

- **简称/工具：** PRIDICT2.0、ePRIDICT
- **来源文件：** `PRIDICT2.pdf`
- **发表时间：** 2024-06-21
- **DOI：** 10.1038/s41587-024-02268-2

### Abstract（难词注释版）

The success of prime editing（先导编辑） depends on the prime editing guide RNA (pegRNA，先导编辑引导 RNA) design and target locus（靶位点）. Here, we developed machine learning models that reliably predict prime editing efficiency. PRIDICT2.0 assesses the performance of pegRNAs for all edit types up to 15 bp in length in mismatch repair-deficient（错配修复缺陷型） and mismatch repair-proficient（错配修复正常型） cell lines and in vivo（体内） in primary cells（原代细胞）. With ePRIDICT, we further developed a model that quantifies（量化） how local chromatin environments（局部染色质环境） impact prime editing rates.

### 中文翻译

先导编辑能否成功取决于先导编辑引导 RNA（pegRNA）的设计以及靶位点。研究者开发了能够可靠预测先导编辑效率的机器学习模型。PRIDICT2.0 可以评估 pegRNA 对最长 15 bp 的所有编辑类型的表现，适用范围包括错配修复缺陷型细胞系、错配修复正常型细胞系，以及原代细胞中的体内编辑。研究者还开发了 ePRIDICT，用于量化局部染色质环境如何影响先导编辑效率。

---

## 9. Systematic pegRNA design with PRIDICT2.0 and ePRIDICT for efficient prime editing

- **简称/工具：** PRIDICT2.0、ePRIDICT
- **来源文件：** `PRIDICT2:ePRIDICT.pdf`
- **发表时间：** 2025-08-14
- **DOI：** 10.1038/s41596-025-01244-7

### Abstract（难词注释版）

Prime editing（先导编辑） is a versatile genome editing technology that enables precise genetic modifications without inducing DNA double-strand breaks（DNA 双链断裂）. Owing to numerous variables in the prime editing guide RNA (pegRNA，先导编辑引导 RNA) design, experimentally identifying the most efficient pegRNA for a specific locus（特定位点） and edit is laborious（费时费力的）. Therefore, we have developed computational tools to streamline（简化并加速） this process. Here we present a comprehensive protocol（完整操作流程） detailing how to use PRIDICT2.0 and ePRIDICT, machine-learning models that assess the influence of the pegRNA design and chromatin context（染色质背景） on prime editing. PRIDICT2.0 is an ensemble（集成模型） of attention-based bidirectional recurrent neural networks（基于注意力机制的双向循环神经网络） that predicts pegRNA efficiencies for replacements, insertions or deletions in different cellular contexts（细胞背景）. Compared with other pegRNA design tools, PRIDICT2.0 accommodates larger edits—up to 40 base pairs—across diverse edit types, also allowing the introduction of silent bystander edits（沉默旁观者编辑） that can enhance editing efficiency. ePRIDICT, a gradient-boosting algorithm（梯度提升算法）, further accounts for the local chromatin environments and assesses how the genomic location of the target site affects prime editing rates. Both tools are available at www.pridict.it for individual predictions or can be installed locally for batch processing（批量处理） of multiple edits and target sites. The protocol provides step-by-step instructions on using PRIDICT2.0 and ePRIDICT, covering sequence input, prediction generation and interpretation. Web-based predictions take under a minute, while local installation and batch processing may take up to several hours, depending on the dataset size. By streamlining pegRNA selection and chromatin context analysis, these tools promote the adoption（推广应用） of prime editing in basic and translational research（转化研究）.

### 中文翻译

先导编辑是一种用途广泛的基因组编辑技术，能够在不引起 DNA 双链断裂的情况下实现精确遗传修饰。由于 pegRNA 设计包含许多变量，通过实验为特定位点和目标编辑找到最高效的 pegRNA 十分费时费力。为简化这一过程，研究者开发了相应的计算工具。本文给出一套完整操作流程，详细说明如何使用 PRIDICT2.0 和 ePRIDICT；这两个机器学习模型分别评估 pegRNA 设计与染色质背景对先导编辑的影响。PRIDICT2.0 是由基于注意力机制的双向循环神经网络组成的集成模型，可预测不同细胞背景下，针对替换、插入或缺失编辑的 pegRNA 效率。与其他 pegRNA 设计工具相比，PRIDICT2.0 支持多种编辑类型及更大的编辑尺度，最大可达 40 个碱基对；它也允许引入能够提高编辑效率的沉默旁观者编辑。ePRIDICT 采用梯度提升算法，进一步考虑局部染色质环境，并评估靶位点的基因组位置如何影响先导编辑效率。两个工具均可在 www.pridict.it 上用于单次预测，也可在本地安装后，对多个编辑和靶位点进行批量处理。该流程逐步介绍序列输入、预测生成和结果解读。网页预测耗时不到一分钟；本地安装和批量处理则可能需要数小时，具体取决于数据集规模。通过简化 pegRNA 选择和染色质背景分析，这些工具有助于推动先导编辑在基础研究和转化研究中的应用。

---

## 10. Mechanistic machine learning for prediction of prime editing outcomes

- **简称/工具：** OptiPrime
- **来源文件：** `2026_OptiPrime.pdf`
- **发表时间：** 2026-08-12
- **DOI：** 10.1038/s41587-026-03261-7

### Abstract（难词注释版）

Prime editing (PE，先导编辑) can make specific local changes to genomic DNA in living systems but its efficient application currently requires extensive optimization（大量优化） of PE guide RNA (pegRNA，先导编辑引导 RNA) sequences. Here we present OptiPrime, a machine learning model of PE efficiency based on current understanding of PE mechanisms（机制）. OptiPrime achieves state-of-the-art accuracy（当前最先进的准确度） on PE efficiency prediction and enables prediction of nicking guide RNA（切口引导 RNA，PE3） and dual pegRNA（双 pegRNA，twinPE） outcomes. We validate that OptiPrime has learned the determinants（决定因素） of mammalian mismatch repair（哺乳动物错配修复，MMR） and is well suited for nominating（筛选推荐） MMR-evasive silent edits（规避 MMR 的沉默编辑） that improve PE efficiency. We demonstrate the use of OptiPrime in a variety of prospective therapeutic contexts（前瞻性治疗场景） in primary human and mouse cells. Lastly, we show that OptiPrime can be used to achieve streamlined and efficient in vivo correction（体内纠正） of a pathogenic mutation in the brain of a mouse model of KIF1A-associated neurological disorder（KIF1A 相关神经系统疾病）. We provide a webserver for OptiPrime (https://optipri.me/) as a community resource.

### 中文翻译

先导编辑（PE）能够在活体系统的基因组 DNA 中产生特定的局部改变，但要实现高效应用，目前仍需对先导编辑引导 RNA（pegRNA）序列进行大量优化。研究者提出了 OptiPrime，这是一种基于当前先导编辑机制认识而构建的编辑效率机器学习模型。OptiPrime 在先导编辑效率预测上达到了当前最先进的准确度，并且能够预测切口引导 RNA（PE3）和双 pegRNA（twinPE）的编辑结果。研究者验证了 OptiPrime 已学习到哺乳动物错配修复（MMR）的决定因素，因此很适合筛选能够规避 MMR、从而提高先导编辑效率的沉默编辑。研究者还在人类和小鼠原代细胞的多种前瞻性治疗场景中展示了 OptiPrime 的应用。最后，研究显示 OptiPrime 可用于在 KIF1A 相关神经系统疾病小鼠模型的脑内，实现流程简化且高效的致病突变体内纠正。研究者提供了 OptiPrime 网页服务器，供研究社区使用。

---

## 收录说明

- 共检查 PDF：12 份。
- 不同文章：10 篇。
- 重复文件组：`2021_Easy-Prime.pdf` / `Easy Prime.pdf`；`2021_PrimeDesign.pdf` / `PrimeDsign.pdf`。
- `DeepPrime.pdf` 使用论文中的 **Summary**，其功能与其他论文的 Abstract 相同。
- 排序依据为首次正式在线发表日期；该日期可能早于期刊卷期年份。
- 英文内容依据文件夹内 PDF 提取；为便于学习，仅在原文难词后加入中文括注，并修复了 PDF 抽取造成的断行。
