# TFM Writing：Introduction 合集（英中注释版）

本合集收录 `TFM writing/` 文件夹中 **10 篇不同文章**的 Introduction，并按论文首次正式在线发表日期从早到晚排列。`Easy Prime.pdf` 与 `2021_Easy-Prime.pdf`、`PrimeDsign.pdf` 与 `2021_PrimeDesign.pdf` 分别为同一篇文章的重复副本，因此各合并为一项。

标注规则：修复 PDF 抽取造成的断行；保留原文段落和参考文献编号；在每段中对影响理解的学术词汇与专业表达首次出现处添加中文括注。每个英文段落后紧跟该段的完整中文翻译。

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

### Introduction 第 1 段

The genetic changes that prime editing（先导编辑） can introduce include insertions, deletions and all 12 possible point mutations（点突变）, as well as combinations of these changes [1]. Prime editors are composed of a Cas9 nickase（Cas9 切口酶）–reverse transcriptase (RT，逆转录酶) fusion protein and a pegRNA（先导编辑引导 RNA）. The pegRNA contains a guide sequence that recognizes the target sequence, a tracrRNA scaffold sequence（tracrRNA 骨架序列）, a primer binding site (PBS，引物结合位点) required for the initiation of reverse transcription and an RT template that includes the desired genetic changes and sequences homologous（同源的） to the targets [1]. Four types of prime editors have been developed: PE1, PE2, PE3 and PE3b [1]. Because PE1 is less efficient than the others, it is not expected to be widely used. Unlike PE2, PE3 and PE3b require a single guide RNA (sgRNA，单导 RNA) in addition to a pegRNA. Furthermore, compared to PE2, PE3 results in more frequent unintended indels（非预期插入缺失） [1,2], and the use of PE3b is often restricted by the target sequence composition [1]. PE3 and PE3b usually, but not always, show higher efficiency than PE2 [1,2]. Thus, PE2, PE3 or PE3b will be chosen depending on the purpose and conditions of the experiments in question, as well as the target sequences of interest. Given that both PE3 and PE3b are composed of PE2 and an additional sgRNA [1], the efficiency of PE2 at a given target sequence will also affect the efficiencies of PE3 and PE3b at the target [1]. Thus, the evaluation and prediction of PE2 activity at a given target sequence should also assist in the prediction of PE3 and PE3b efficiencies.

**中文翻译：** 先导编辑能够引入的遗传改变包括插入、缺失、全部 12 种可能的点突变，以及这些改变的组合 [1]。先导编辑器由 Cas9 切口酶-逆转录酶（RT）融合蛋白和 pegRNA 组成。pegRNA 包含识别靶序列的引导序列、tracrRNA 骨架序列、启动逆转录所需的引物结合位点（PBS），以及包含目标遗传改变和靶序列同源片段的逆转录模板 [1]。目前已经开发出 PE1、PE2、PE3 和 PE3b 四类先导编辑器 [1]。PE1 的效率低于其他系统，因此预计不会被广泛使用。与 PE2 不同，PE3 和 PE3b 除 pegRNA 外还需要一条单导 RNA（sgRNA）。此外，PE3 比 PE2 更容易产生非预期插入缺失 [1,2]，而 PE3b 的使用经常受到靶序列组成的限制 [1]。PE3 和 PE3b 通常比 PE2 效率更高，但并非在所有情况下都如此 [1,2]。因此，实验者需要根据实验目的、实验条件和目标靶序列选择 PE2、PE3 或 PE3b。PE3 和 PE3b 均由 PE2 加上一条额外 sgRNA 构成 [1]，所以某一靶序列上的 PE2 效率也会影响同一靶点的 PE3 和 PE3b 效率 [1]。由此，对给定靶序列的 PE2 活性进行评估和预测，也应有助于预测 PE3 与 PE3b 的效率。

### Introduction 第 2 段

Previously, high-throughput evaluation（高通量评估） of the activities of Cas9, Cas12a and base editors at a large number of target sequences in human cells enabled the identification of factors associated with such activities and the development of computational models（计算模型） that predict Cas9 and Cas12a efficiencies at given target sequences, both of which have greatly assisted genome editing using these CRISPR nucleases [3–14]. Similarly, the identification of factors affecting prime editing efficiencies and the development of computational models predicting prime editing activities based on high-throughput evaluation would greatly facilitate（促进） prime editing, especially given that prime editing efficiencies have been tested at only a limited number of target sequences and that no computational models that predict prime editing efficiency are currently available [1,2]. In this study, we tested PE2 efficiencies using 54,836 pairs of pegRNA-encoding sequences and corresponding target sequences, which enabled the identification of factors associated with PE2 efficiency and the development of a computational model that predicts PE2 efficiency at given target sequences.

**中文翻译：** 此前，研究者在人类细胞的大量靶序列上对 Cas9、Cas12a 和碱基编辑器的活性进行高通量评估，由此识别出与这些活性相关的因素，并开发出能够预测给定靶序列上 Cas9 和 Cas12a 效率的计算模型；这两方面成果都极大推动了基于这些 CRISPR 核酸酶的基因组编辑 [3–14]。同理，通过高通量评估识别影响先导编辑效率的因素，并建立预测先导编辑活性的计算模型，也将显著促进先导编辑。其必要性尤其体现在：当时先导编辑效率仅在数量有限的靶序列上得到测试，而且尚无能够预测先导编辑效率的计算模型 [1,2]。本研究利用 54,836 对 pegRNA 编码序列及其对应靶序列测试 PE2 效率，从而识别与 PE2 效率相关的因素，并开发出能够预测给定靶序列上 PE2 效率的计算模型。

---

## 2. PrimeDesign software for rapid and simplified design of prime editing guide RNAs

- **简称/工具：** PrimeDesign
- **来源文件：** `2021_PrimeDesign.pdf`、`PrimeDsign.pdf`（重复副本）
- **发表时间：** 2021-02-15
- **DOI：** 10.1038/s41467-021-21337-7

### Introduction 第 1 段

Prime editing is a recently developed class of mammalian cell genome editing technology that enables unprecedented precision（前所未有的精确度） in the installation of specific substitutions, insertions, and deletions into the genome [1], offering greater versatility（通用性） than CRISPR nucleases [2–4] and base editors [5,6]. The most efficient prime editing system described to date (referred to as PE3) consists of three components: a fusion protein of a CRISPR-Cas9 nickase and an engineered reverse transcriptase (RT), a prime editing guide RNA (pegRNA), and a nicking sgRNA (ngRNA，切口单导 RNA) (Supplementary Fig. 1). The pegRNA targets the Cas9 nickase-RT fusion to a specific genomic locus（基因组位点）, but also hybridizes（杂交） to the nicked single-stranded DNA non-target strand (NTS，非靶链) within the Cas9-induced R-loop（R 环）, and serves as a template for reverse transcription to create the “flap”（突出端） that mediates induction of precise genetic changes (Supplementary Fig. 1a–c). The ngRNA directs the Cas9 nickase-RT fusion to nick the strand opposite the flap and thereby biases repair（使修复偏向） towards the desired change encoded in the flap (Supplementary Fig. 1d,e). The complexity of the PE3 system makes it time-consuming to manually design the required pegRNA and ngRNA components. Beyond the need to design the spacer（间隔序列） for both guide RNAs, there are multiple other parameters that must be accounted for that can impact prime editing efficiencies, including primer binding site (PBS) length, reverse transcription template (RTT) length, and distance between the pegRNA and ngRNA target sites.

**中文翻译：** 先导编辑是一类新近开发的哺乳动物细胞基因组编辑技术，能够以前所未有的精确度在基因组中引入特定替换、插入和缺失 [1]，通用性高于 CRISPR 核酸酶 [2–4] 和碱基编辑器 [5,6]。当时已报道的最高效先导编辑系统 PE3 由三个部分组成：CRISPR-Cas9 切口酶与工程化逆转录酶（RT）的融合蛋白、先导编辑引导 RNA（pegRNA），以及切口 sgRNA（ngRNA）（补充图 1）。pegRNA 将 Cas9 切口酶-RT 融合蛋白引导至特定基因组位点，同时还会与 Cas9 形成的 R 环内、被切开的单链 DNA 非靶链（NTS）杂交，并作为逆转录模板生成介导精确遗传改变的“突出端”（补充图 1a–c）。ngRNA 则引导 Cas9 切口酶-RT 融合蛋白切开突出端对侧的 DNA 链，从而使修复过程偏向突出端所编码的目标改变（补充图 1d,e）。PE3 系统结构复杂，因此手工设计所需的 pegRNA 和 ngRNA 十分耗时。除两条引导 RNA 的间隔序列外，还必须考虑多个可能影响先导编辑效率的参数，包括引物结合位点（PBS）长度、逆转录模板（RTT）长度，以及 pegRNA 与 ngRNA 靶位点之间的距离。

### Introduction 第 2 段

Here we present PrimeDesign, a user-friendly web application and command-line tool that automates and thereby simplifies the design of pegRNAs and ngRNAs for single edits, combination edits, and genome-wide and saturation mutagenesis screens（全基因组与饱和诱变筛选）. We utilize PrimeDesign to construct PrimeVar, a comprehensive database of candidate prime editing guide RNA (pegRNA) and nicking sgRNA (ngRNA) combinations for installing or correcting >68,500 pathogenic（致病性） human genetic variants in the ClinVar database. Lastly, we demonstrate the activity of pegRNA and ngRNA designs recommended by PrimeDesign through the installation of human pathogenic variants in human cells.

**中文翻译：** 本文提出 PrimeDesign，这是一款用户友好的网页应用和命令行工具，可自动完成 pegRNA 与 ngRNA 设计，从而简化单一编辑、组合编辑、全基因组筛选和饱和诱变筛选的设计流程。研究者利用 PrimeDesign 构建了 PrimeVar 数据库；该综合数据库收录了候选 pegRNA 与 ngRNA 组合，可用于在人类 ClinVar 数据库所记录的 68,500 多个致病遗传变异中引入变异或纠正变异。最后，研究者通过在人类细胞中引入人类致病变异，验证了 PrimeDesign 所推荐 pegRNA 与 ngRNA 设计的活性。

---

## 3. Easy-Prime: a machine learning-based prime editor design tool

- **简称/工具：** Easy-Prime
- **来源文件：** `2021_Easy-Prime.pdf`、`Easy Prime.pdf`（重复副本）
- **发表时间：** 2021-08-19
- **DOI：** 10.1186/s13059-021-02458-0
- **原文章节名：** Background（功能相当于 Introduction）

### Background 第 1 段

Genome-editing technologies have revolutionized（彻底改变） genetic studies ranging from those involving traditional interventions to precise manipulations of DNA sequences, offering both simplicity and robust outcomes（稳健结果） [1]. Among different genome-editing technologies, the clustered regularly interspaced short palindromic repeats (CRISPR，成簇规律间隔短回文重复序列)-based systems [2–4] are the most widely used ones. Different CRISPR-based systems have their own strengths and weaknesses. Standard CRISPR-Cas9 approaches tend to introduce imprecise edits with indels（插入缺失） varying in size from a single nucleotide to hundreds of nucleotides through nonhomologous end joining (NHEJ，非同源末端连接) [4]. In contrast, base editors can generate transition point mutations（转换型点突变） with high efficiency and accuracy without introducing double-strand breaks [5–7]. However, base editors are not suitable for generating other types of point mutations or for insertions and deletions.

**中文翻译：** 基因组编辑技术彻底改变了遗传学研究，其应用范围从传统干预扩展到对 DNA 序列的精确操纵，并兼具操作简便和结果稳健的特点 [1]。在各种基因组编辑技术中，基于成簇规律间隔短回文重复序列（CRISPR）的系统 [2–4] 应用最广。不同 CRISPR 系统各有优势与不足。标准 CRISPR-Cas9 方法通常通过非同源末端连接（NHEJ）产生不精确编辑，其插入缺失可能小至一个核苷酸，也可能大至数百个核苷酸 [4]。相比之下，碱基编辑器无需造成 DNA 双链断裂，即可高效、准确地产生转换型点突变 [5–7]。不过，碱基编辑器不适合产生其他类型的点突变，也不适用于插入和缺失编辑。

### Background 第 2 段

Prime editing, a newly invented genome-editing technology, enables all types of base transitions（碱基转换） and transversions（碱基颠换） to be accomplished, as well as customized insertions (up to 44 nucleotides) and deletions (up to 80 nucleotides) [8]. The key components of a prime editor (PE) (Additional file 1: Fig. S1) are a Cas9 nickase fused with reverse transcriptase and a prime editing guide RNA (pegRNA), which brings the PE machinery to targeted sites through a standard single-guide RNA (sgRNA) sequence. Upon binding, the Cas9 nickase nicks the target strand and the reverse transcriptase uses the primer binding site (PBS) of the pegRNA to initiate reverse transcription. The genetic information encoded in the reverse-transcription template (RTT) can then be copied into the targeted site. There are four different prime editing systems: PE1, PE2, PE3, and PE3b. The only difference between PE1 and PE2 is the Moloney Murine Leukemia Virus (M-MLV，莫洛尼鼠白血病病毒) reverse transcriptase (RT) fused to the Cas9 nickase. In the PE3 system, a nick is introduced into the non-edited strand by a nick gRNA (ngRNA) to increase the editing efficiency. To further improve editing purity（编辑产物纯度） [8], an ngRNA spacer is designed to match the edited sequences in the PE3b system so that it only binds to the edited DNA sequences. Prime editing has been applied in human [9], mouse [10], and plants [11] with promising results. However, one major issue in the current PE system is the pegRNA/ngRNA design, which is much more complicated than the design process associated with other precise editing methods. Several programs (PrimeDesign [12], PegFinder [13], primeedit.nygenome [14], PnB Designer [15], PINE-CONE [16], DeepPE [17], and PE-Designer [18]) have been developed to simplify the search for pegRNAs and ngRNAs for prime editing by following general design guidance proposed in the original prime editing paper [8]. However, how to unbiasedly（无偏地） optimize the combination of all of these features and identifying the most suitable sequence from a list of candidates remains problematic.

**中文翻译：** 先导编辑是一项新发明的基因组编辑技术，能够实现所有类型的碱基转换和碱基颠换，还可完成定制插入（最长 44 个核苷酸）和缺失（最长 80 个核苷酸）[8]。先导编辑器（PE）的核心组件（附加文件 1：图 S1）包括 Cas9 切口酶-逆转录酶融合蛋白和先导编辑引导 RNA（pegRNA）；pegRNA 通过标准单导 RNA（sgRNA）序列将先导编辑装置带到靶位点。结合后，Cas9 切口酶切开靶链，逆转录酶利用 pegRNA 的引物结合位点（PBS）启动逆转录，随后将逆转录模板（RTT）编码的遗传信息复制到靶位点。先导编辑系统共有 PE1、PE2、PE3 和 PE3b 四种。PE1 与 PE2 的唯一区别，在于与 Cas9 切口酶融合的莫洛尼鼠白血病病毒（M-MLV）逆转录酶。PE3 系统使用切口 gRNA（ngRNA）在未编辑链上产生切口，以提高编辑效率。为进一步提升编辑产物纯度 [8]，PE3b 的 ngRNA 间隔序列被设计为与编辑后的序列匹配，使其仅结合已经编辑的 DNA。先导编辑已在人类 [9]、小鼠 [10] 和植物 [11] 中得到应用，并取得有前景的结果。然而，当时 PE 系统面临的一个主要问题是 pegRNA/ngRNA 设计，其复杂程度远高于其他精确编辑方法。PrimeDesign [12]、PegFinder [13]、primeedit.nygenome [14]、PnB Designer [15]、PINE-CONE [16]、DeepPE [17] 和 PE-Designer [18] 等程序依据先导编辑原始论文提出的一般设计指导，简化了 pegRNA 与 ngRNA 的搜索过程 [8]。但如何无偏地优化所有特征的组合，并从候选列表中找出最合适的序列，仍然没有得到解决。

### Background 第 3 段

We developed a machine learning-based framework（机器学习框架）, Easy-Prime, to systematically evaluate how position and sequence features affect PE2 and PE3 activity. We further integrated different PE-associated features and quantitatively predicted（定量预测） the editing efficiency using models trained from multiple published PE data. In addition to known PE-associated features, our framework also identifies and incorporates previously unappreciated（此前未受重视的） RNA folding features that are strongly associated with PE efficiency. Using Easy-Prime, we further optimized the PE design targeting 136,365 variants associated with healthy traits or disorders and validated 7 blood trait-associated variants experimentally.

**中文翻译：** 研究者开发了基于机器学习的 Easy-Prime 框架，用于系统评估位置特征和序列特征如何影响 PE2 与 PE3 活性。研究者进一步整合不同的 PE 相关特征，并使用多个已发表 PE 数据集训练的模型，对编辑效率进行定量预测。除已知的 PE 相关特征外，该框架还识别并纳入了此前未受重视、但与 PE 效率密切相关的 RNA 折叠特征。研究者利用 Easy-Prime 优化了针对 136,365 个健康性状或疾病相关变异的 PE 设计，并通过实验验证了 7 个血液性状相关变异。

---

## 4. Predicting prime editing efficiency and product purity by deep learning

- **简称/工具：** PRIDICT
- **来源文件：** `PRIDICT.pdf`
- **发表时间：** 2023-01-16
- **DOI：** 10.1038/s41587-022-01613-7

### Introduction 第 1 段

Prime editing is a recently developed versatile genome editing technology that allows precise modifications of genomic DNA without introducing DNA double-strand breaks [1]. The prime editor is a Cas9 nickase fused to a reverse transcriptase, which copies novel genetic information encoded by the prime editing guide RNA (pegRNA) into the target DNA locus（靶 DNA 位点）. The pegRNA itself consists of three elements: a guide sequence (spacer) that directs the Cas9 nickase to the genomic target site (protospacer，原间隔序列), a scaffold（骨架） and the extension sequence（延伸序列） (Fig. 1a). The latter is composed of the reverse transcriptase template (RTT) encoding the genetic modification and the primer binding sequence (PBS) for initiating reverse transcription.

**中文翻译：** 先导编辑是一项新近开发、用途广泛的基因组编辑技术，能够在不造成 DNA 双链断裂的情况下精确修改基因组 DNA [1]。先导编辑器由 Cas9 切口酶与逆转录酶融合而成；逆转录酶会把先导编辑引导 RNA（pegRNA）所编码的新遗传信息复制到目标 DNA 位点。pegRNA 本身由三个部分组成：将 Cas9 切口酶引导至基因组靶位点（原间隔序列）的引导序列（间隔序列）、骨架，以及延伸序列（图 1a）。延伸序列又包括编码遗传修饰的逆转录模板（RTT），以及用于启动逆转录的引物结合序列（PBS）。

### Introduction 第 2 段

Achieving high prime editing rates typically requires the optimization of specific parts of the pegRNA by manually testing multiple pegRNA designs, a laborious（费时费力的） and time-consuming process. Several web-based tools have therefore been developed to assist with the design process of pegRNAs by providing the sequence of oligos（寡核苷酸） for cloning pegRNAs with different spacers, PBS and RTT lengths [2,3]. In addition, Kim et al. [4] and Li et al. [5] developed models for in silico optimization（计算机模拟优化） of pegRNA designs by training machine learning algorithms on experimental prime editing datasets. However, as the number of diverse edits in their training datasets was limited, their models only reached high accuracy for a few edit types.

**中文翻译：** 为获得较高的先导编辑率，通常需要手工测试多个 pegRNA 设计，以优化 pegRNA 的特定组成部分；这一过程费时费力。为辅助 pegRNA 设计，研究者开发了多种网页工具，用于提供具有不同间隔序列、PBS 长度和 RTT 长度的 pegRNA 克隆所需寡核苷酸序列 [2,3]。此外，Kim 等人 [4] 和 Li 等人 [5] 使用实验性先导编辑数据集训练机器学习算法，建立了用于在计算机中优化 pegRNA 设计的模型。然而，这些训练数据集包含的编辑类型有限，因此模型仅能对少数编辑类型达到较高准确度。

### Introduction 第 3 段

Here, we developed an attention-based bidirectional recurrent neural network（基于注意力机制的双向循环神经网络，RNN） and trained it on a large set of diverse human pathogenic mutations to predict pegRNA efficiencies. The resulting model, termed PRIDICT, is broadly applicable（广泛适用的） and can predict the efficiency of all edit types (all possible single-base replacements as well as small insertions and deletions) with high accuracy (Spearman’s R = 0.85 and Pearson’s r = 0.86). PRIDICT can also predict the rates of unintended editing（非预期编辑） at the targeted loci with a correlation of R = 0.78 and r = 0.73, and has been validated in different cell lines in vitro（体外） and in mouse hepatocytes（肝细胞） in vivo（体内）. PRIDICT is freely accessible at www.pridict.it.

**中文翻译：** 本研究开发了一种基于注意力机制的双向循环神经网络（RNN），并使用规模较大、类型多样的人类致病突变数据训练该模型，以预测 pegRNA 效率。所得模型被命名为 PRIDICT，具有广泛适用性，能够高精度预测所有编辑类型的效率，包括全部可能的单碱基替换以及小尺度插入和缺失；其斯皮尔曼相关系数 R 为 0.85，皮尔逊相关系数 r 为 0.86。PRIDICT 还可以预测靶位点的非预期编辑率，相关系数达到 R = 0.78 和 r = 0.73；该模型已经在不同细胞系的体外实验和小鼠肝细胞的体内实验中得到验证。PRIDICT 可在 www.pridict.it 免费使用。

---

## 5. Prediction of prime editing insertion efficiencies using sequence features and DNA repair determinants

- **简称/工具：** MinsePIE
- **来源文件：** `2023_MinsePIE.pdf`
- **发表时间：** 2023-02-16
- **DOI：** 10.1038/s41587-023-01678-y

### Introduction 第 1 段

The efficient insertion of short DNA sequences into genomes could change the course of biotechnology and medicine [1,2]. Small insertions can encode protein tags（蛋白质标签） for purification and visualization, or manipulate protein function by altering protein localization（蛋白质定位）, half-life（半衰期） or interaction profiles. Integrating sequences for transcription factor binding sites（转录因子结合位点） and splicing modulators（剪接调节元件） provides control over gene expression, while introducing structural elements or recombinase sites（重组酶位点） can change DNA conformation and provide a substrate for large-scale engineering. For therapeutic opportunities, over 16,000 small deletion variants have been causally linked to disease [3,4], and could in principle be restored by inserting the missing sequence [5,6]. A prominent example is cystic fibrosis（囊性纤维化）, where 70% of cases are caused by a three-nucleotide (nt) deletion [7,8]. To enable reversing these mutations in practice, a technology must integrate insertions efficiently, accurately and safely, avoiding the unintended outcomes and double-strand break stress that hampers（阻碍） existing Cas9-based therapies [9–11].

**中文翻译：** 将短 DNA 序列高效插入基因组，可能改变生物技术和医学的发展进程 [1,2]。小片段插入可以编码用于纯化和成像的蛋白质标签，也可以通过改变蛋白质定位、半衰期或相互作用谱来调控蛋白质功能。插入转录因子结合位点和剪接调节元件可以控制基因表达；引入结构元件或重组酶位点则可改变 DNA 构象，并为大规模工程改造提供底物。在治疗应用方面，已有超过 16,000 个小片段缺失变异被证实与疾病存在因果联系 [3,4]，原则上可以通过补回缺失序列加以修复 [5,6]。一个典型例子是囊性纤维化，其中 70% 的病例由三个核苷酸缺失引起 [7,8]。为了在实践中逆转此类突变，相关技术必须高效、准确且安全地完成插入，同时避免非预期结果以及妨碍现有 Cas9 治疗的 DNA 双链断裂应激 [9–11]。

### Introduction 第 2 段

Prime editors can insert short DNA sequences without generating double-strand breaks or requiring an external template（外源模板）. They consist of a nicking version of Cas9 fused to a reverse transcriptase domain, which is complexed with（与……形成复合物） a prime editing guide RNA (pegRNA) [12]. The pegRNA comprises a primer binding site homologous to the sequence in the target, and a reverse transcriptase template that includes the intended edit, all in the 3′ extension of a standard CRISPR-Cas9 guide RNA. At the target site, Cas9 nicks one strand of the genomic DNA, which then anneals（退火） to the primer binding site on the pegRNA, and is extended by the Cas9-fused reverse transcriptase using the pegRNA-encoded template sequence. Next, DNA repair mechanisms resolve the conflicting sequences on the two DNA strands, ultimately writing the intended edit into the genome. Where CRISPR-Cas9 was compared with molecular scissors capable of disrupting target genes, and base editors were seen as molecular pencils for their ability to substitute single nucleotides, prime editors can be described as molecular word processors（分子文字处理器）, able to perform search and replace operations directly on the genome [13–16].

**中文翻译：** 先导编辑器无需造成 DNA 双链断裂，也无需外源模板，即可插入短 DNA 序列。先导编辑器由具有切口活性的 Cas9 与逆转录酶结构域融合而成，并与先导编辑引导 RNA（pegRNA）形成复合物 [12]。pegRNA 在标准 CRISPR-Cas9 引导 RNA 的 3′ 延伸区中包含两个部分：与靶序列同源的引物结合位点，以及含有目标编辑信息的逆转录模板。在靶位点，Cas9 切开基因组 DNA 的一条链；该 DNA 随后与 pegRNA 上的引物结合位点退火，并由 Cas9 融合的逆转录酶以 pegRNA 编码的模板序列为模板进行延伸。之后，DNA 修复机制处理两条 DNA 链上相互冲突的序列，最终将目标编辑写入基因组。如果把能够破坏目标基因的 CRISPR-Cas9 比作“分子剪刀”，把能够替换单个核苷酸的碱基编辑器比作“分子铅笔”，那么先导编辑器可被视为“分子文字处理器”，能够直接在基因组上执行查找和替换操作 [13–16]。

### Introduction 第 3 段

The prime editing system is complex, and the determinants（决定因素） of its efficiency are not fully understood. Several partly independent steps, including three DNA-binding events and successful DNA repair, are needed to produce an edit, each potentially influenced by the introduced sequence. In the largest study so far to understand these biases（偏倚）, Kim et al. comprehensively tested the consequences of varying the reverse transcription templates and primer binding site lengths using a library of 55,000 pegRNAs. The editing rate increased with Cas9 guide RNA activity, as well as GC content and melting temperature（熔解温度） of the primer binding site. While further optimization of sequences was possible, primer binding sites of 11–13 nt and reverse transcriptase templates of 10–12 nt had the highest average editing efficiencies [17].

**中文翻译：** 先导编辑系统较为复杂，其效率的决定因素尚未得到充分理解。产生一次编辑需要完成多个相对独立的步骤，其中包括三次 DNA 结合事件和成功的 DNA 修复；每一步都可能受到所引入序列的影响。在当时用于理解这些偏倚的最大规模研究中，Kim 等人利用包含 55,000 条 pegRNA 的文库，全面测试了改变逆转录模板长度和引物结合位点长度所产生的影响。编辑率会随着 Cas9 引导 RNA 活性、引物结合位点 GC 含量和熔解温度的升高而提高。尽管还可以进一步进行序列优化，但长度为 11–13 nt 的引物结合位点和长度为 10–12 nt 的逆转录模板表现出最高的平均编辑效率 [17]。

### Introduction 第 4 段

The majority of libraries used by Kim et al. contained the same single-nucleotide substitution 5 nt upstream（上游） of the nick site. Similarly, nearly all investigations of prime editing efficacy to date have predominantly focused on single-nucleotide substitutions [12,17–21]. Of the many possible useful sequences in molecular biology, only a handful have been introduced with prime editing [12]. Therefore, in contrast to a relatively deep understanding of Cas9 mutagenesis（Cas9 诱变） [10,22–24] and base editing outcomes [25–27], very little is known about how the inserted sequence affects efficiency, and the length range of insertions feasible（可行的） by prime editing has not been defined.

**中文翻译：** Kim 等人使用的大多数文库，都在切口位点上游 5 nt 处包含同一个单核苷酸替换。同样，此前几乎所有先导编辑效率研究都主要关注单核苷酸替换 [12,17–21]。分子生物学中可能具有用途的序列种类很多，但当时仅有少数序列曾通过先导编辑插入 [12]。因此，相比研究者对 Cas9 诱变 [10,22–24] 和碱基编辑结果 [25–27] 已有的较深入认识，人们对插入序列如何影响效率仍知之甚少，先导编辑可实现的插入长度范围也尚未得到界定。

### Introduction 第 5 段

Here, we systematically measure the insertion efficiency of 3,604 sequences in several target sites and a variety of cellular and repair pathway contexts（细胞与修复通路背景）. We find that insertion sequence length, nucleotide composition（核苷酸组成） and secondary structure（二级结构） all affect insertion efficiency. Moreover, we define the precise effect of mismatch repair (MMR，错配修复) on thousands of insertion sequences and discover that overexpression of the 3′ flap nucleases（3′ 突出端核酸酶） TREX1 and TREX2 abolished the insertion of longer sequences. Together, sequence features and repair pathway activity explain most of the variation in insertion rate. We then use these insights to train a sequence-based prediction model informed by MMR efficiency that predicts editing outcomes for novel sequences with high accuracy and demonstrate the model’s usefulness for the selection of optimal reagents（最佳试剂） for new insertions.

**中文翻译：** 本研究在多个靶位点以及多种细胞和修复通路背景下，系统测量了 3,604 条序列的插入效率。结果表明，插入序列的长度、核苷酸组成和二级结构都会影响插入效率。此外，研究者明确量化了错配修复（MMR）对数千条插入序列的具体影响，并发现过表达 3′ 突出端核酸酶 TREX1 和 TREX2 会使较长序列的插入消失。序列特征与修复通路活性共同解释了插入率中的大部分变异。随后，研究者利用这些认识训练了一个纳入 MMR 效率信息、基于序列的预测模型；该模型能够高精度预测新序列的编辑结果，并可帮助为新的插入任务选择最佳试剂。

---

## 6. Prediction of efficiencies for diverse prime editing systems in multiple cell types

- **简称/工具：** DeepPrime、DeepPrime-FT、DeepPrime-Off
- **来源文件：** `DeepPrime.pdf`
- **发表时间：** 2023-05-11
- **DOI：** 10.1016/j.cell.2023.03.034

### Introduction 第 1 段

Prime editing can introduce all 12 possible point mutations, small insertions and deletions (indels), and combinations of these changes into genomic DNA [1]. Prime editors (PEs) consist of a Cas9 nickase-reverse transcriptase fusion protein and a prime editing guide RNA (pegRNA). A pegRNA includes a guide sequence, the tracrRNA scaffold, a reverse transcription template (RTT), and a primer binding site (PBS). Multiple PEs have been reported, including PE1, PE2, PE3, PE4, and PE5 [1,2]. PE2, a widely used PE, is a more efficient version of PE1. PE3 consists of PE2 and an additional single guide RNA (sgRNA). PE3 frequently exhibits higher efficiencies of intended editing and induces higher levels of unintended indels than PE2. PE4 and PE5 were generated by combining MLH1dn（显性负性 MLH1）—a dominant-negative form of MLH1 that suppresses the mismatch repair (MMR) system—with PE2 and PE3, respectively, increasing their efficiencies and precision. PE2max, PE3max, PE4max, and PE5max are improved versions of PE2, PE3, PE4, and PE5, respectively [2]. Designing pegRNAs for efficient prime editing is challenging. For a single intended edit, hundreds or thousands of pegRNAs can be designed, and choosing the most efficient version often requires extensive experiments [1,3,4].

**中文翻译：** 先导编辑可以在基因组 DNA 中引入全部 12 种可能的点突变、小尺度插入和缺失，以及这些改变的组合 [1]。先导编辑器（PE）由 Cas9 切口酶-逆转录酶融合蛋白和先导编辑引导 RNA（pegRNA）组成。pegRNA 包括引导序列、tracrRNA 骨架、逆转录模板（RTT）和引物结合位点（PBS）。目前已经报道多种先导编辑器，包括 PE1、PE2、PE3、PE4 和 PE5 [1,2]。广泛使用的 PE2 是 PE1 的高效版本。PE3 由 PE2 和一条额外的单导 RNA（sgRNA）组成；与 PE2 相比，PE3 经常具有更高的目标编辑效率，但也会产生更多非预期插入缺失。PE4 和 PE5 分别是在 PE2 和 PE3 的基础上加入 MLH1dn 而形成；MLH1dn 是 MLH1 的显性负性形式，能够抑制错配修复（MMR）系统，从而提高编辑效率和精确性。PE2max、PE3max、PE4max 和 PE5max 则分别是 PE2、PE3、PE4 和 PE5 的改进版本 [2]。为实现高效先导编辑而设计 pegRNA 具有挑战性：对于一个目标编辑，可能存在数百至数千种 pegRNA 设计，而选出最高效的方案往往需要大量实验 [1,3,4]。

### Introduction 第 2 段

In this study, we evaluated prime editing efficiencies using five different libraries in a high-throughput and error-free manner（高通量且无错误配对的方式）. This high-throughput evaluation allowed us to extensively and systematically determine factors affecting prime editing efficiencies and revealed that the optimal range of each factor often depends on the level of other factors. Based on the large dataset of prime editing efficiencies, we developed computational models that accurately predict the efficiencies of various prime editing systems for all possible combinations of editing types in seven different cell types. We also extensively profiled off-target prime editing（脱靶先导编辑） and developed a computational model that predicts prime editing efficiencies at mismatched target sequences（错配靶序列）.

**中文翻译：** 本研究使用五个不同文库，以高通量且无错误配对的方式评估先导编辑效率。这一高通量评估使研究者能够广泛、系统地确定影响先导编辑效率的因素，并发现每个因素的最佳范围往往取决于其他因素的水平。基于大规模先导编辑效率数据集，研究者开发了计算模型，可以准确预测七种不同细胞类型中、多种先导编辑系统对所有可能编辑类型组合的效率。研究者还全面刻画了脱靶先导编辑，并开发出用于预测错配靶序列上先导编辑效率的计算模型。

---

## 7. Design of prime-editing guide RNAs with deep transfer learning

- **简称/工具：** OPED
- **来源文件：** `2023_OPED.pdf`
- **发表时间：** 2023-10-26
- **DOI：** 10.1038/s42256-023-00739-w

### Introduction 第 1 段

Prime editing is a versatile and precise genome-editing technology, enabling the introduction of insertions, deletions and all 12 possible point mutations without DNA double-strand breaks or donor DNA templates [1,2]. The prime editor 2 (PE2), a basic PE version, comprises a Cas9 nickase-reverse transcriptase fusion protein, with the Cas9 nickase inducing DNA single-strand breaks, alongside a prime-editing guide RNA (pegRNA). The pegRNA contains three essential subsequences（子序列）: a guide sequence (spacer), a primer binding site (PBS) and a reverse transcription template (RTT). The spacer guides pegRNA to the genomic target site (protospacer) and initiates an nCas9-mediated strand nick（由 nCas9 介导的单链切口）. The resulting 3′ end hybridizes to the PBS and primes（引发） the reverse transcription. This results in the formation of two redundant single-stranded DNA flaps（相互竞争的单链 DNA 突出端）. The equilibrium between the edited 3′ flap and the unedited 5′ flap facilitates cleavage and ligation（切割与连接）, along with DNA repair processes, leading to the incorporation of the desired edit encoded in the RTT into the genome [1]. In advanced PE versions such as PE3/PE3b and ePE, an additional single guide RNA (sgRNA) is employed to induce a nick on the opposite strand [1–4]. At present, the prime-editing technique is undergoing rapid optimization, encompassing modifications to the sequence and architecture of pegRNA [5–8], regulation of the associated repair pathway [9–11] and utilization of the paired prime-editing strategy [12,13]. Importantly, prime-editing efficiency is notably influenced by the characteristics of pegRNA [1,14,15], underscoring（凸显） the necessity and criticality of pegRNA optimization before final application.

**中文翻译：** 先导编辑是一项用途广泛且精确的基因组编辑技术，无需造成 DNA 双链断裂或使用供体 DNA 模板，即可引入插入、缺失以及全部 12 种可能的点突变 [1,2]。基础版本先导编辑器 PE2 由 Cas9 切口酶-逆转录酶融合蛋白和先导编辑引导 RNA（pegRNA）组成，其中 Cas9 切口酶产生 DNA 单链断裂。pegRNA 包含三个必要子序列：引导序列（间隔序列）、引物结合位点（PBS）和逆转录模板（RTT）。间隔序列将 pegRNA 引导至基因组靶位点（原间隔序列），并启动由 nCas9 介导的单链切口。切开后产生的 3′ 末端与 PBS 杂交并引发逆转录，由此形成两个相互竞争的单链 DNA 突出端。已编辑的 3′ 突出端和未编辑的 5′ 突出端之间的平衡，会配合 DNA 修复过程促进切割与连接，最终将 RTT 编码的目标编辑整合进基因组 [1]。在 PE3/PE3b 和 ePE 等高级 PE 版本中，还使用一条额外 sgRNA 在对侧链上产生切口 [1–4]。当时，先导编辑技术正在多个层面快速优化，包括修改 pegRNA 的序列与结构 [5–8]、调节相关修复通路 [9–11]，以及采用成对先导编辑策略 [12,13]。pegRNA 特征会显著影响先导编辑效率 [1,14,15]，这凸显了在最终应用前优化 pegRNA 的必要性和重要性。

### Introduction 第 2 段

Customizing the pegRNA design for different types of edit and different edit positions presents a complex and time-intensive task. Recently, several rule-based tools（基于规则的工具） such as pegFinder [16], PrimeDesign [17] and PE-Designer [18] have emerged to offer recommendations for pegRNA designs based on expert-driven design guidelines（专家制定的设计准则）. Nonetheless, their performance remains constrained by the expertise and knowledge of human experts.

**中文翻译：** 针对不同编辑类型和不同编辑位置定制 pegRNA，是一项复杂且耗时的任务。pegFinder [16]、PrimeDesign [17] 和 PE-Designer [18] 等基于规则的工具相继出现，可依据专家制定的设计准则推荐 pegRNA 方案。不过，这些工具的性能仍受到人类专家经验与知识范围的限制。

### Introduction 第 3 段

To address this limitation, three machine learning-based models (DeepPE [4], Easy-Prime [19] and PRIDICT [20]) have been developed for optimizing pegRNA designs. However, these models heavily rely on manual feature engineering（人工特征工程）, involving the calculation of numerous predefined pegRNA features such as GC count and minimum self-folding free energy（最小自折叠自由能）. These models may overlook critical insights and result in limited accuracy and generalizability（泛化能力）. Moreover, they inherently lack interpretability（可解释性）, resembling black boxes. Consequently, post hoc interpretable approaches（事后解释方法） such as SHAP [21] are employed to provide feature importance.

**中文翻译：** 为解决这一局限，研究者开发了 DeepPE [4]、Easy-Prime [19] 和 PRIDICT [20] 三种基于机器学习的模型，用于优化 pegRNA 设计。然而，这些模型高度依赖人工特征工程，需要计算大量预先定义的 pegRNA 特征，例如 GC 数量和最小自折叠自由能。模型可能因此遗漏关键规律，使准确性和泛化能力受到限制。此外，这些模型本身缺乏可解释性，类似黑箱，因此还需要使用 SHAP [21] 等事后解释方法计算特征重要性。

### Introduction 第 4 段

Here we developed Optimized Prime Editing Design (OPED) for predicting pegRNA efficiency and optimizing pegRNA design. OPED automatically learns a comprehensive and interpretable representation（全面且可解释的表征） of the target DNA and pegRNA pair, thereby improving its generalizability and accuracy without relying on predefined features. We demonstrated the versatility and accuracy of OPED in predicting pegRNA efficiencies across different edit types, edit positions, endogenous sites（内源位点）, laboratory settings, tevopreQ1 conditions, mismatch repair (MMR) inhibition conditions, cell lines in vitro and mouse hepatocytes in vivo. Remarkably, pegRNAs with a higher OPED editing score resulted in substantially higher editing efficiencies (2.2–82.9-fold) compared with pegRNAs with lower OPED scores across the aforementioned scenarios. Furthermore, we validated the broad applicability and superior performance of OPED by efficiently installing various ClinVar [22] pathogenic variants using optimized PE designs (pegRNAs and sgRNAs) for the PE2, PE3/PE3b and ePE editing systems. Notably, the PE designs recommended by OPED showed substantially higher average editing efficiencies compared with those generated by existing PE design tools (PE2, 2.1–6.8-fold; PE3/PE3b, 7.9–24.6-fold; ePE, 3.4–47.5-fold). OPED consistently outperformed existing PE design tools in all comparisons. Moreover, we constructed OPEDVar, a comprehensive database comprising optimized PE designs targeting over 77,000 ClinVar pathogenic variants, and developed a user-friendly web application for OPED (http://bicdb.ncpsb.org.cn/OPED/).

**中文翻译：** 本研究开发了 Optimized Prime Editing Design（OPED），用于预测 pegRNA 效率并优化 pegRNA 设计。OPED 能够自动学习目标 DNA-pegRNA 配对的全面且可解释表征，无需依赖预定义特征，从而提高模型的泛化能力和准确性。研究者证明，OPED 可以在不同编辑类型、编辑位置、内源位点、实验室条件、tevopreQ1 条件、错配修复（MMR）抑制条件、体外细胞系和小鼠体内肝细胞等多种场景下，准确且通用地预测 pegRNA 效率。在上述场景中，OPED 编辑评分较高的 pegRNA 所产生的编辑效率，比低分 pegRNA 高 2.2–82.9 倍。研究者还为 PE2、PE3/PE3b 和 ePE 系统优化 PE 设计（pegRNA 和 sgRNA），并高效引入多种 ClinVar [22] 致病变异，从而验证了 OPED 的广泛适用性和优越性能。OPED 推荐的 PE 设计，其平均编辑效率显著高于现有 PE 设计工具生成的方案：PE2 高 2.1–6.8 倍，PE3/PE3b 高 7.9–24.6 倍，ePE 高 3.4–47.5 倍。在所有比较中，OPED 均持续优于现有 PE 设计工具。此外，研究者构建了 OPEDVar 综合数据库，其中包含针对 77,000 多个 ClinVar 致病变异的优化 PE 设计，并开发了用户友好的 OPED 网页应用。

---

## 8. Machine learning prediction of prime editing efficiency across diverse chromatin contexts

- **简称/工具：** PRIDICT2.0、ePRIDICT
- **来源文件：** `PRIDICT2.pdf`
- **发表时间：** 2024-06-21
- **DOI：** 10.1038/s41587-024-02268-2
- **原文结构：** Brief Communication；摘要后首段承担 Introduction 功能，原文未单列 Introduction 标题

### 引言性正文第 1 段

The efficiency of prime editing can vary considerably across different target sites and is heavily influenced by the design of the prime editing guide RNA (pegRNA). Our team [1] and other researchers [2–4] have previously developed machine learning models trained on extensive prime editing datasets to predict pegRNA efficiencies. A shared limitation of these models is their specialization（专门化） in predicting certain edit types as follows: DeepPrime [4] is limited to 1- to 3-bp edits; MinsePIE [3] is confined to certain insertions; and PRIDICT [1] primarily focuses on 1-bp replacements as well as short insertions and deletions (Extended Data Fig. 1a). Furthermore, none of these models account for（考虑） the potential influence of the local chromatin state（局部染色质状态） on editing rates. In this study, we addressed these shortcomings by developing two complementary computational models（互补的计算模型）. PRIDICT2.0 predicts prime editing efficiency across a wide spectrum of edit types, and ePRIDICT (epigenetic-based prime editing efficiency prediction，基于表观遗传信息的先导编辑效率预测) assesses the influence of locus-specific chromatin features（位点特异性染色质特征） on prime editing.

**中文翻译：** 不同靶位点之间的先导编辑效率可能存在显著差异，而且其效率会受到先导编辑引导 RNA（pegRNA）设计的强烈影响。研究团队 [1] 和其他研究者 [2–4] 此前已经利用大规模先导编辑数据集训练机器学习模型，以预测 pegRNA 效率。这些模型存在一个共同局限：各自仅擅长预测特定编辑类型。DeepPrime [4] 仅支持 1–3 bp 编辑；MinsePIE [3] 仅适用于某些插入；PRIDICT [1] 则主要关注 1 bp 替换以及短片段插入和缺失（扩展数据图 1a）。此外，这些模型都没有考虑局部染色质状态对编辑率的潜在影响。本研究通过开发两个互补的计算模型来解决这些不足：PRIDICT2.0 用于预测广泛编辑类型的先导编辑效率；ePRIDICT（基于表观遗传信息的先导编辑效率预测）则评估位点特异性染色质特征对先导编辑的影响。

---

## 9. Systematic pegRNA design with PRIDICT2.0 and ePRIDICT for efficient prime editing

- **简称/工具：** PRIDICT2.0、ePRIDICT
- **来源文件：** `PRIDICT2:ePRIDICT.pdf`
- **发表时间：** 2025-08-14
- **DOI：** 10.1038/s41596-025-01244-7

### Introduction：Sequence-based pegRNA prediction 第 1 段

Prime editing [1] offers the possibility to introduce small-sized genetic alterations to DNA without the need for double-strand break formation. Since its invention, many researchers have refined（改进） the technology through various approaches: optimizing the prime editor protein [2–5], maximizing the stability of the prime editing guide RNA (pegRNA) by developing engineered pegRNAs (epegRNAs，工程化 pegRNA) [6], manipulating cellular DNA repair pathways [2,7] or utilizing auxiliary nicking guide RNAs（辅助切口引导 RNA） [1,2]. While these advancements contribute to improved prime editing performance, the design of the pegRNA remains a critical factor in every iteration（技术迭代）. Importantly, for each target site and desired edit, numerous pegRNAs can be designed, varying in the targeted protospacer sequence, length of the primer binding sequence (PBS) and length of the reverse transcription template (RTT). Furthermore, since the edit type (replacement, deletion or insertion) and also its length influences editing rates, incorporating silent bystander edits（沉默旁观者编辑） that do not alter the protein sequence is a potential strategy to enhance editing efficiency. The multitude of design options lead to thousands of possible pegRNA designs for each desired edit, making thorough experimental testing unfeasible（不可行的） for most researchers.

**中文翻译：** 先导编辑 [1] 能够在无需形成 DNA 双链断裂的情况下，将小尺度遗传改变引入 DNA。自该技术问世以来，研究者通过多种途径对其进行改进，包括优化先导编辑器蛋白 [2–5]、开发工程化 pegRNA（epegRNA）以尽可能提高先导编辑引导 RNA（pegRNA）的稳定性 [6]、调控细胞 DNA 修复通路 [2,7]，以及使用辅助切口引导 RNA [1,2]。这些进展有助于提升先导编辑性能，但在每一代技术中，pegRNA 设计始终是一个关键因素。对于每个靶位点和目标编辑，可以设计许多 pegRNA，它们在目标原间隔序列、引物结合序列（PBS）长度和逆转录模板（RTT）长度上有所不同。此外，编辑类型（替换、缺失或插入）及其长度都会影响编辑率，因此加入不改变蛋白质序列的沉默旁观者编辑，可能成为提高编辑效率的一种策略。大量设计选项会使每个目标编辑对应数千种可能的 pegRNA 方案，绝大多数研究者无法对其进行全面实验测试。

### Introduction：Sequence-based pegRNA prediction 第 2 段

While the first prime editing study [1] provided valuable insights into how pegRNAs should be designed, the scale and generalizability（泛化能力） of the design rules were limited. This limitation can be addressed by large-scale screens utilizing target-matched guide RNA libraries（靶序列匹配的引导 RNA 文库）, an approach that has initially been developed to assess guide RNA efficiencies for Cas9 nucleases [8,9] or base editors [10–12]. In such screens, guide RNA expression vectors are coupled to their target sequences and integrated into the genomic DNA of cells. The cell pool is then transfected（转染） with the genome editor, and the editing efficiencies of all guide RNAs are analyzed in a single next-generation sequencing (NGS，下一代测序) experiment.

**中文翻译：** 首篇先导编辑研究 [1] 为如何设计 pegRNA 提供了重要认识，但其中设计规则的验证规模和泛化能力有限。使用靶序列匹配的引导 RNA 文库开展大规模筛选，可以解决这一问题；该方法最初用于评估 Cas9 核酸酶 [8,9] 或碱基编辑器 [10–12] 的引导 RNA 效率。在此类筛选中，引导 RNA 表达载体与其靶序列相互配对，并整合进细胞的基因组 DNA。随后，将基因组编辑器转染至细胞池，并通过一次下一代测序（NGS）实验同时分析所有引导 RNA 的编辑效率。

### Introduction：Sequence-based pegRNA prediction 第 3 段

In recent years, we performed high-throughput screening experiments with target-matched pegRNA libraries to build large prime editing datasets in mammalian cells [13,14]. In our first study [13], we investigated the efficiency of 92,423 pegRNAs in HEK293T cells and found several highly influential features, such as the length of the RTT overhang sequence（RTT 突出序列；即编辑之后、与靶序列同源的延伸模板序列）, the occurrence of poly(T) stretches（连续多聚 T 序列） in a pegRNA or whether one of the guanines in the NGG protospacer adjacent motif (PAM，原间隔序列邻近基序) is edited. By leveraging these patterns, we built a machine learning model (prime editing guide RNA prediction, PRIDICT) that predicts pegRNA efficiencies based on the design principles it had learned from the library screen. Since our prime editing dataset was mainly limited to short edits, and the screen was only conducted in mismatch repair (MMR)-deficient HEK293T cells [15], the model was less accurate in predicting pegRNA efficiencies that install longer edits and in MMR-proficient cellular contexts（MMR 正常的细胞背景）, for example primary cells. In the second study [14], we therefore conducted a screen with a target-matched pegRNA library that encodes more diverse edit types, for example multi-base-pair replacements. Additionally, we also performed the screen in MMR-proficient K562 cells [16]. By combining this dataset with the dataset from our first study [13] and an additional external dataset [17], we finally built PRIDICT2.0 [14] (for an overview of the procedure, see Fig. 1a). PRIDICT2.0 shows improved performance, especially for multi-base-pair edits and for prime editing in MMR-proficient contexts. More detailed performance comparisons and information about which pegRNA features were used in training are presented in the original studies [13,14].

**中文翻译：** 近年来，研究团队使用靶序列匹配的 pegRNA 文库开展高通量筛选实验，从而建立哺乳动物细胞中的大型先导编辑数据集 [13,14]。在第一项研究 [13] 中，研究者考察了 HEK293T 细胞中 92,423 条 pegRNA 的效率，并发现多个影响很大的特征，例如 RTT 突出序列的长度——即编辑位置之后、与靶序列同源的延伸模板序列——以及 pegRNA 中是否存在连续多聚 T 序列，或 NGG 原间隔序列邻近基序（PAM）中的某个鸟嘌呤是否被编辑。研究者利用这些规律建立了 PRIDICT 机器学习模型；该模型根据从文库筛选中学到的设计原则预测 pegRNA 效率。由于该先导编辑数据集主要局限于短编辑，而且筛选仅在错配修复（MMR）缺陷型 HEK293T 细胞中进行 [15]，模型在预测用于较长编辑的 pegRNA，以及 MMR 正常的细胞背景（如原代细胞）中的 pegRNA 时，准确度较低。因此，在第二项研究 [14] 中，研究者使用编码更多样编辑类型——例如多碱基对替换——的靶序列匹配 pegRNA 文库开展筛选，并在 MMR 正常的 K562 细胞中重复该筛选 [16]。最终，研究者将此数据集与第一项研究的数据集 [13] 及一个额外外部数据集 [17] 合并，构建出 PRIDICT2.0 [14]（流程概览见图 1a）。PRIDICT2.0 的性能得到提升，尤其适用于多碱基对编辑和 MMR 正常背景下的先导编辑。更详细的性能比较，以及训练所使用 pegRNA 特征的信息，见原始研究 [13,14]。

### Introduction：Chromatin-based prime editing prediction 第 1 段

In addition to the targeted sequence and the pegRNA design, the chromatin context（染色质背景） can also influence prime editing efficiency. We therefore next systematically explored the correlation between chromatin features and prime editing efficiencies [14]. To measure this in a high-throughput manner, we employed a method termed Thousands of Reporters Integrated in Parallel (TRIP，数千报告基因并行整合) [18], which allowed us to measure prime editing rates on a single reporter construct integrated into many different regions in the genome—that is, chromatin contexts. Previous studies have shown that the integrated reporter (640 bp) adopts（呈现） the surrounding chromatin environment [19]. Therefore, we could use a single pegRNA to edit this constant sequence across various genomic locations and chromatin environments. This approach allowed us to quantify the effect of chromatin on prime editing efficiency while avoiding the confounding influence（混杂影响） of sequence-based effects. We performed the TRIP experiment in the leukemia cell line K562, for which a large number of genome-wide chromatin profiling datasets（全基因组染色质图谱数据集） are available in public databases such as ENCODE [20]. By combining the editing outcomes at different loci with corresponding chromatin features, we could demonstrate that prime editing was particularly efficient in loci resembling a promoter-like environment（启动子样环境） and gene bodies（基因体）. In contrast, loci with heterochromatic（异染色质的） or repressed chromatin states correlated with lower efficiency. By training machine learning models on the prime editing outcomes and matching chromatin features, we created epigenetic prime editing prediction (ePRIDICT) [14], which predicts how the local chromatin context influences prime editing efficiency in K562 cells (for an overview of the procedure, see Fig. 1b).

**中文翻译：** 除靶序列和 pegRNA 设计外，染色质背景也会影响先导编辑效率。因此，研究者进一步系统分析了染色质特征与先导编辑效率之间的相关性 [14]。为进行高通量测量，研究者采用“数千报告基因并行整合”（TRIP）方法 [18]；该方法可将同一个报告基因构建体整合到基因组的许多不同区域，也就是不同染色质背景中，并测量其先导编辑率。此前研究表明，整合后的 640 bp 报告基因会呈现周围区域的染色质环境 [19]。因此，研究者可以使用同一条 pegRNA，在不同基因组位置和染色质环境中编辑相同的固定序列。这种方法避免了序列效应的混杂影响，从而能够量化染色质对先导编辑效率的作用。TRIP 实验在白血病细胞系 K562 中进行；ENCODE 等公共数据库已经提供该细胞系的大量全基因组染色质图谱数据集 [20]。将不同位点的编辑结果与对应染色质特征结合后，研究者发现，先导编辑在具有启动子样环境和位于基因体的位点中特别高效；相比之下，处于异染色质或抑制性染色质状态的位点与较低编辑效率相关。最后，研究者使用先导编辑结果及其匹配的染色质特征训练机器学习模型，建立了 ePRIDICT [14]，用于预测局部染色质背景如何影响 K562 细胞中的先导编辑效率（流程概览见图 1b）。

---

## 10. Mechanistic machine learning for prediction of prime editing outcomes

- **简称/工具：** OptiPrime
- **来源文件：** `2026_OptiPrime.pdf`
- **发表时间：** 2026-08-12
- **DOI：** 10.1038/s41587-026-03261-7

### Introduction 第 1 段

Precision gene-editing technologies have revolutionized research in the life sciences, as well as the treatment of both heritable（遗传性） and nonheritable diseases in the clinic [1–48]. Prime editing (PE) is a versatile gene-editing method that uses a programmable nickase（可编程切口酶） and a PE guide RNA (pegRNA) to nick a target DNA sequence at a specified location, reverse-transcribe the edited sequence from the pegRNA onto the nicked target DNA strand, and guide the cell through DNA repair processes to replace the original DNA sequence and make the resulting edit permanent on both DNA strands [49] (Fig. 1a). PE can install virtually any substitution, small insertion, small deletion or combination thereof in the genome of a living cell without requiring double-stranded breaks (DSBs) or a donor DNA template (Fig. 1b). For example, PE has been used clinically to correct a 2-bp deletion in NCF1, resulting in the effective treatment of chronic granulomatous disease（慢性肉芽肿病，CGD） in multiple individuals [50].

**中文翻译：** 精确基因编辑技术彻底改变了生命科学研究，也推动了遗传性和非遗传性疾病的临床治疗 [1–48]。先导编辑（PE）是一种用途广泛的基因编辑方法，它利用可编程切口酶和 PE 引导 RNA（pegRNA），在指定位置切开目标 DNA 序列；随后以 pegRNA 为模板，将编辑后的序列逆转录到被切开的目标 DNA 链上，并引导细胞通过 DNA 修复过程替换原始 DNA 序列，使最终编辑永久存在于两条 DNA 链中 [49]（图 1a）。PE 无需造成 DNA 双链断裂（DSB），也无需供体 DNA 模板，即可在活细胞基因组中引入几乎任意替换、小片段插入、小片段缺失或它们的组合（图 1b）。例如，PE 已被临床用于纠正 NCF1 中的 2 bp 缺失，并有效治疗了多名慢性肉芽肿病（CGD）患者 [50]。

### Introduction 第 2 段

Although the basic mechanistic steps（基本机制步骤） of PE are well understood (Supplementary Fig. 1), achieving efficient PE, especially in challenging cell types, can require evaluating hundreds or thousands of combinations of pegRNA design parameters to identify a pegRNA that maximizes PE efficiency [51–56] (Fig. 1c). Each pegRNA contains a spacer that directs the prime editor to its genomic target site, a reverse transcriptase template (RTT) that encodes the edit to be installed, and a primer-binding site (PBS) that hybridizes to the DNA primer to initiate reverse transcription. All three of these components are critical determinants（关键决定因素） of PE outcomes, and many options are often plausible（可行的） for each. In addition, we and others previously showed that evading cellular mismatch repair (MMR) substantially increases PE efficiency, and incorporating additional silent or benign mutations（沉默或良性突变）—of which there are typically many possibilities—can substantially improve PE outcomes by causing PE intermediates（PE 中间产物） to be poor substrates for MMR [57,58].

**中文翻译：** 尽管先导编辑的基本机制步骤已经得到较充分理解（补充图 1），但要实现高效 PE，特别是在难以编辑的细胞类型中，可能需要评估数百甚至数千种 pegRNA 设计参数组合，才能找到使 PE 效率最大化的 pegRNA [51–56]（图 1c）。每条 pegRNA 都包含三个部分：将先导编辑器引导至基因组靶位点的间隔序列、编码目标编辑的逆转录模板（RTT），以及与 DNA 引物杂交并启动逆转录的引物结合位点（PBS）。这三个组成部分都是决定 PE 结果的关键因素，而且每个部分通常都有许多可行选项。此外，作者团队和其他研究者此前发现，规避细胞错配修复（MMR）能够显著提高 PE 效率；加入额外的沉默突变或良性突变——这类选择通常很多——可使 PE 中间产物不易成为 MMR 的底物，从而大幅改善 PE 结果 [57,58]。

### Introduction 第 3 段

The vast number of potential pegRNAs that could support a given prime edit of interest, together with the high variability（高度差异） of PE efficiencies among these possible pegRNAs, complicates the use of PE for research and therapeutic applications. To address this challenge, we and others have sought to develop a machine learning (ML) model that computationally identifies pegRNA designs with the highest potential to support efficient PE. The ability of such a model to decrease the number of experiments required to identify a high-performing PE strategy is dependent on the accuracy of the model. Currently published ML models for PE efficiency include PRIDICT [54,56], DeepPrime [55,59] and OPED [60]. Although these models achieve high accuracy on test datasets that were sampled from the large datasets on which they were trained, a substantial portion of each of these datasets contains poor-performing pegRNAs that would be screened out during an initial screen. Consequently, although these models can reject low-efficiency pegRNAs in prospective design contexts（前瞻性设计场景）, they struggle to accurately predict optimal pegRNAs amid a set of well-performing ones, as discussed above. Moreover, these existing models are not based on the biological mechanism of PE. As a result, they may not take advantage of mechanistic insights（机制性认识） that suggest key nodes strongly determining PE outcomes, and their lack of correspondence with（缺乏对应关系） the molecular processes involved in PE makes it difficult to glean biological insights from their trained state and output.

**中文翻译：** 对于一个给定的目标先导编辑，可能有数量极多的 pegRNA 可以支持该编辑，而且这些候选 pegRNA 的 PE 效率差异很大，这使 PE 在研究和治疗中的应用变得复杂。为解决这一挑战，作者团队和其他研究者尝试开发机器学习（ML）模型，通过计算找出最有可能支持高效 PE 的 pegRNA 设计。此类模型能否减少筛选高性能 PE 策略所需的实验数量，取决于模型的准确性。当时已发表的 PE 效率机器学习模型包括 PRIDICT [54,56]、DeepPrime [55,59] 和 OPED [60]。这些模型在从其大型训练数据集抽样得到的测试集上具有较高准确度，但每个数据集中都有相当大比例的低性能 pegRNA，而这些 pegRNA 在初步筛选中本来就会被排除。因此，在前瞻性设计场景中，这些模型虽然能够排除低效率 pegRNA，却难以从一组本身表现良好的 pegRNA 中准确找出最优者。此外，现有模型并非基于 PE 的生物学机制构建，可能无法充分利用那些指出 PE 结果关键决定节点的机制性认识。模型结构与 PE 分子过程缺乏对应关系，也使研究者很难从模型训练后的状态和输出中提取生物学认识。

### Introduction 第 4 段

Here, we describe the development of OptiPrime, an ML model that generates predictions of PE efficiency by directly incorporating knowledge about the biological mechanism of PE into its mathematical structure. By design, OptiPrime uses separate ML models to predict “pseudorates”（伪速率） of biochemical steps involved in the PE mechanism. Each pseudorate model only uses features that are biologically relevant to each process to make its prediction, ensuring a clean separation of tasks. The system of differential equations（微分方程组） described by these rates is then integrated through time（对时间积分） to obtain a final output prediction of editing efficiency. This approach contrasts with those used by PRIDICT [54,56] and DeepPrime [55,59], which incorporate all sequence features and representations directly into a single black-box predictor（黑箱预测器） for PE efficiency. To train OptiPrime, we performed matched pegRNA-target site screens in both MMR-deficient HEK293T cells and MMR-competent（MMR 功能正常的） HeLa cells, resulting in a dataset of 74,769 PE efficiencies across 1,290 unique target sites that enabled us to systematically study both MMR-dependent and MMR-independent sequence determinants of editing efficiency. While traditional ML models usually do not directly include different experimental conditions as covariates（协变量） and instead rely on model fine-tuning with additional data to make predictions in new contexts, the mechanistic structure of OptiPrime enabled its joint training on a dataset of 297,962 PE efficiencies collected across 40 experimental contexts in our laboratory and others. We demonstrate, through benchmarking and ablation studies（消融研究）, that OptiPrime offers best-in-class accuracy in PE efficiency prediction and that its performance is dependent on its mechanism-based mathematical structure.

**中文翻译：** 本文介绍 OptiPrime 的开发过程。OptiPrime 是一种机器学习模型，它把有关 PE 生物学机制的知识直接纳入数学结构，以预测 PE 效率。根据其设计，OptiPrime 使用彼此独立的机器学习模型，预测 PE 机制中不同生化步骤的“伪速率”。每个伪速率模型仅使用与对应过程具有生物学相关性的特征进行预测，从而清晰分离各项任务。随后，对这些速率所描述的微分方程组进行时间积分，得到最终编辑效率预测。该方法不同于 PRIDICT [54,56] 和 DeepPrime [55,59]：后两者把所有序列特征和表征直接输入单一的 PE 效率黑箱预测器。为训练 OptiPrime，研究者在 MMR 缺陷型 HEK293T 细胞和 MMR 功能正常的 HeLa 细胞中开展匹配的 pegRNA-靶位点筛选，获得覆盖 1,290 个独立靶位点的 74,769 条 PE 效率数据，从而能够系统研究依赖 MMR 和不依赖 MMR 的编辑效率序列决定因素。传统机器学习模型通常不会直接把不同实验条件作为协变量，而是依赖额外数据微调模型，以便在新背景中预测；OptiPrime 的机制性结构则使其能够使用作者实验室和其他实验室在 40 种实验背景下收集的 297,962 条 PE 效率数据进行联合训练。基准测试和消融研究表明，OptiPrime 在 PE 效率预测中达到同类最佳准确度，而且这种性能依赖其基于机制的数学结构。

### Introduction 第 5 段

Moreover, we show that the measurable effects of individual mechanistic steps in the PE process are consistent with their corresponding pseudorate constants（伪速率常数） in OptiPrime; these pseudorates can be used to train a model of PE3 efficiency; and OptiPrime can make useful predictions about twinPE（双 pegRNA 先导编辑）—a dual-flap, two-pegRNA application of PE [61]—even though the model was never trained on twinPE data. Lastly, we demonstrate the ability of OptiPrime to streamline the development of therapeutic PE applications in several prospective contexts, including the rapid development of a PE strategy to correct a pathogenic mutation in Kif1a that resulted in >40% in vivo PE efficiency in the bulk brain cortex（整体大脑皮层） of mice. Collectively, these findings demonstrate that OptiPrime augments（增强） the potential of PE by accelerating the identification of efficient editing strategies, and that mechanistic ML models can provide insights into the dynamics of complex biomolecular processes（复杂生物分子过程的动态）, enabling modular（模块化的）, high-performance prediction of their outcomes in living systems.

**中文翻译：** 研究者还证明，PE 过程中各个机制步骤的可测量效应，与 OptiPrime 中对应的伪速率常数一致；这些伪速率可用于训练 PE3 效率模型；即使 OptiPrime 从未使用 twinPE 数据进行训练，它仍能对 twinPE——一种形成双突出端、使用两条 pegRNA 的 PE 应用 [61]——作出有用预测。最后，研究者展示了 OptiPrime 在多个前瞻性场景中简化治疗性 PE 应用开发的能力，其中包括快速开发一种纠正 Kif1a 致病突变的 PE 策略，并在小鼠整体大脑皮层中实现超过 40% 的体内 PE 效率。综合来看，这些结果表明，OptiPrime 可通过加快高效编辑策略的识别来增强 PE 的应用潜力；基于机制的机器学习模型还能够揭示复杂生物分子过程的动态，从而以模块化方式高性能预测这些过程在活体系统中的结果。

---

## 收录与边界说明

- 共检查 PDF：12 份；不同文章：10 篇。
- 重复文件组：`2021_Easy-Prime.pdf` / `Easy Prime.pdf`；`2021_PrimeDesign.pdf` / `PrimeDsign.pdf`。
- 排序依据为首次正式在线发表日期；该日期可能早于期刊卷期年份。
- `2021_Easy-Prime.pdf` 将引言命名为 **Background**，本合集完整收录该部分。
- `PRIDICT2.pdf` 为 Brief Communication，原文未设置独立的 Introduction 标题；本合集只收录摘要之后承担研究背景、现有局限和本文目标功能的首段，未把后续实验结果纳入。
- `PRIDICT2:ePRIDICT.pdf` 的 Introduction 含两个小节：**Sequence-based pegRNA prediction** 与 **Chromatin-based prime editing prediction**；本合集止于下一节 **Applications and comparison to alternative methods** 之前。
- 英文内容依据文件夹内 PDF 提取，并对照原始版面核验段落边界；未收录页眉、作者单位、图注、版权声明和 Results 内容。
