# v1.1 特征工程调研：证据与复现说明

生成时间：2026-08-12T14:35:01+08:00

## 1. 调研范围

本调研回答三个问题：

1. 能否利用编码器、表示学习或其他机器学习方法，从 v1.1 的原始序列与上下文中提取更多特征；
2. 能否把特征重构为有明确生物学对象、机制方向和科学可解释性的变量；
3. 能否依据 prime editing 的分步机制，提出项目自主设计且可验证的新算法。

结论只覆盖**特征工程与验证设计**，不宣称任何候选特征已经提升模型性能，也不把文献中的相关性表述成因果关系。

## 2. v1.1 数据剖面复现方法

使用 `pyarrow 23.0.1` 和 `pandas 2.3.3` 只读扫描以下正式 v1.1 文件：

- `tasks/pegRNA_on_target_training.parquet`
- `tables/designs.parquet`
- `tables/target_loci.parquet`
- `features/f0_core_v1.parquet`
- `features/f1_sequence_v1.parquet`
- `features/f1_context_v1.parquet`
- `tasks/chromatin_context.parquet`
- `tasks/mismatch_off_target.parquet`

主要重算结果：

- clean on-target：465,067 行、337,399 个 design、103,015 个 target locus；
- label 均值 0.0476，中位数 0.00203；至少 25% 的记录为 0；
- HEK293T 占 360,809/465,067（77.6%）；DeepPrime 占 381,023/465,067（81.9%）；
- F1 sequence 注册 73 个特征；`pam_length` 为常数；`tm_rtt_dna_dna_mismatch` 在 170,262/343,460 个 design 中为空（49.6%），为空的原因均登记为 strict nearest-neighbor mismatch 参数不可用；
- chromatin task 为 1,202 行、1,182 个非空 PE label；含 455 个 ENCODE track，每个 track 有 100、1,000、2,000、5,000 bp 四个窗口，共 1,820 个候选 track-window 列；
- mismatch task 为 29,496 行、347 个 `source_target_group_id`；来源缺少 spacer、PBS、RTT 和 74-nt target window，不能连接 canonical F0/F1。

这些统计是当前工作区 v1.1 的只读快照；没有改写数据包。

## 3. 证据等级

- **A：直接证据。** 原始研究在 prime editing 中实测或直接建模该机制/特征。
- **B：邻近证据。** DNA/RNA 基础模型或通用结构模型证明能产生相关表示，但尚未在当前 v1.1 任务上验证。
- **C：项目假设。** 依据已知机制提出的新计算量或组合算法，必须通过消融、跨细胞验证和前瞻实验检验。

## 4. 关键文献与其支持边界

1. Mathis et al. **Machine learning prediction of prime editing efficiency across diverse chromatin contexts.** Nature Biotechnology (2024). 该研究支持把局部染色质作为独立上下文任务；ePRIDICT 使用 455 个 ENCODE 数据集，ePRIDICT-light 使用 HDAC2、H3K4me1、H3K4me2、H3K9me3、H3K27me3 和 DNase-seq 六类高重要性信号。它不证明这些 track 可以无坐标地连接到 v1.1 的全部 on-target 记录。<https://www.nature.com/articles/s41587-024-02268-2>

2. Alipanahi et al. **DTMP-prime: A deep transformer-based model for predicting prime editing efficiency and PegRNA activity.** Molecular Therapy – Nucleic Acids (2024). 该研究直接支持 edit-aware pegRNA–DNA 配对编码、DNABERT 表示与 handcrafted features 的混合路线；其公开实现可作为复现实验起点。<https://pmc.ncbi.nlm.nih.gov/articles/PMC11626815/>；<https://github.com/alipanahiCRISPR/DTMP-Prime>

3. Hsu et al. **Mechanistic machine learning enables interpretable and generalizable prediction of prime editing outcomes.** bioRxiv (2026)，预印本。摘要支持把 target binding/PBS priming、RT、MMR 等步骤组织为 mechanism-informed model，并报告了 MMR-evasive silent edit、PE3 与 twinPE 应用。具体机制变量还参考其公开专利说明；本调研不把预印本结果当成已完成同行评议的定论。<https://www.biorxiv.org/content/10.64898/2026.02.20.706353v1>；<https://patents.google.com/patent/WO2025240206A1/en>

4. Nelson et al. **Engineered pegRNAs improve prime editing efficiency.** Nature Biotechnology (2022). 该研究支持 3′ extension 降解、结构化 3′ motif、linker 以及 RNA 稳定性特征；它也说明只有知道准确 scaffold/motif/linker 序列，完整 pegRNA 结构特征才可严格计算。<https://www.nature.com/articles/s41587-021-01039-7>

5. Liu et al. **Reducing the inherent auto-inhibitory interaction within the pegRNA enhances prime editing efficiency.** Nucleic Acids Research (2023). 该研究支持 PBS–spacer 自互补、PBS 长度、PBS–target Tm 与 delivery/end-protection 的交互；因此 PBS 特征不应只是一列长度或单调效应。<https://pmc.ncbi.nlm.nih.gov/articles/PMC10359601/>

6. Shuto et al. **Structural basis for pegRNA-guided reverse transcription by a prime editor.** Nature (2024). cryo-EM 与功能实验支持将流程拆成 PAM/guide 识别、PBS–NTS heteroduplex、RT initiation/elongation/termination，并显示 RT 可延伸进 scaffold。该证据支持 PBS heteroduplex、RTT processivity 和 scaffold-boundary 风险特征，但不直接给出在人细胞中可普适的单一评分公式。<https://www.nature.com/articles/s41586-024-07497-8>

7. Ferreira da Silva et al. **Prime editing efficiency and fidelity are enhanced in the absence of mismatch repair.** Nature Communications (2022). 该研究报告 MMR 效应依赖细胞与 edit type，支持 heteroduplex mismatch class × MMR status 的交互特征。<https://www.nature.com/articles/s41467-022-28442-1>

8. Chen et al. **Enhanced prime editing systems by manipulating cellular determinants of editing outcomes.** Cell (2021). 该研究支持 MLH1dn、PAM disruption 及邻近 silent/benign edit 通过改变 heteroduplex repair 提升效率；不能据此假设所有额外 mismatch 都有利。<https://pmc.ncbi.nlm.nih.gov/articles/PMC8584034/>

9. Zhou et al. **DNABERT-2: Efficient Foundation Model and Benchmark For Multi-Species Genome.** ICLR (2024). 支持 BPE DNA encoder 作为外部预训练表示；并未专门针对 pegRNA、RNA folding 或 PE mechanism 训练。<https://proceedings.iclr.cc/paper_files/paper/2024/hash/b633e7052970b8f5aa1a69164d99e9e8-Abstract-Conference.html>

10. Dalla-Torre et al. **Nucleotide Transformer: building and evaluating robust foundation models for human genomics.** Nature Methods (2025). 支持冻结 DNA embedding、linear probe/transfer learning 与 attention/embedding 分析；当前 v1.1 的 74-nt 短窗口是否足以利用其预训练知识必须实测。<https://www.nature.com/articles/s41592-024-02523-z>；<https://github.com/instadeepai/nucleotide-transformer>

11. Penić et al. **RiNALMo: General-Purpose RNA Language Models Can Generalize Well on Structure Prediction Tasks.** 预印本与官方实现。支持 RNA encoder 能隐式捕捉结构信息；对 pegRNA 的跨区域结构是否有效、35M/150M/650M 哪个规模合适仍需消融。<https://arxiv.org/abs/2403.00043>；<https://github.com/lbcb-sci/RiNALMo>

12. Chen et al. **Interpretable RNA Foundation Model from Unannotated Data for Highly Accurate RNA Structure and Function Predictions.** 支持 RNA-FM 作为另一条 frozen RNA embedding 路线；外部研究亦提示 RNA-FM embedding 并非在所有结构任务上都优于 one-hot，因此不应跳过基线。<https://arxiv.org/abs/2204.00300>；<https://github.com/ml4bio/RNA-FM>

13. Zhao et al. **Benchmarking DNA foundation models for genomic and genetic tasks.** Nature Communications (2025). 支持必须把 foundation model 当作待基准比较的候选，而非自动的最优解；研究使用 reference/alternative embedding difference 等方法，并显示性能受任务和模型明显影响。<https://www.nature.com/articles/s41467-025-65823-8>

14. Avsec et al. **Advancing regulatory variant effect prediction with AlphaGenome.** Nature (2026). 支持用长序列模型预测 DNase、ATAC、histone、TF binding 等轨迹；但 v1.1 主表没有可直接使用的基因组坐标，且许多记录属于 integrated reporter，因此本调研仅把它列为补坐标后的远期路线。<https://www.nature.com/articles/s41586-025-10014-0>

## 5. 解释与泄漏边界

- encoder embedding 是**潜在表示**，不是自动具有生物学意义的显式特征；attention 也不等于因果解释。
- 外部 DNA/RNA 模型预训练不使用 v1.1 的 PE label，通常不构成标签泄漏；但可能见过参考基因组序列，必须在报告中声明为外部预训练知识。
- PCA、PLS、supervised bottleneck、feature selection、imputation、scaling 和 target encoding 必须只在每个训练折拟合。
- 所有 on-target 比较必须按 `target_locus_id` 分组；同一 target 的多个设计不能跨 train/query。
- literal cell line、source study/dataset/sheet、作者预测分数、上游 split/fold/model、label-derived aggregation 均不得成为特征。
- chromatin task 的 1,820 列相对 1,182 个非空 PE label 是明显的 p≫n 场景；应先做预定义低维模块与 ePRIDICT-light 基线，而不是直接把全部列输入高容量模型。
- mismatch task 没有 canonical sequence，不能把 on-target 的 sequence encoder 迁入；它只能使用来源内 mismatch count/position/type、PBS/RTT length 与实验上下文，并按 `source_target_group_id` 分组。

## 6. 报告结构映射

技术报告要求映射如下：

- 技术摘要：报告开头的“技术结论”；
- 关键发现：三条研究路线与优先级表；
- 范围、数据与定义：v1.1 可用边界表；
- 方法：候选特征定义、机制算法和实验矩阵；
- 限制与稳健性：泄漏、缺失、p≫n、外部预训练与证据等级；
- 下一步：三阶段落地计划；
- 后续问题：需要补齐的 scaffold、坐标、delivery 与 prospective validation 信息。

