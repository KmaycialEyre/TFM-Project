# v1.1 特征工程路线：从 73 个表格特征走向序列表示与机制模型

> 这份文档是对原调研报告的重写版。目标是把“现在有什么、接下来做什么、为什么这么做、怎么证明有效”讲清楚。

## 0. 一句话结论

目前最值得推进的路线可以压缩成三步：

1. **先把现有 F1 整理成更干净、可解释的机制特征。**
2. **再加入一个小型序列编码器，测试原始序列能否补充 F1 没有的信息。**
3. **最后把这些特征按 prime editing 的生物步骤组织成机制模型。**

核心组合可以写成：

**F1-pruned → F2-mechanistic → 小型 edit-aware embedding → 分步机制 rate graph**

当前最适合立刻做的是 **F2-mechanistic**。  
序列编码器值得做，但应该先作为严格消融实验；完整 RNA folding 和 chromatin 大模型都依赖额外数据，暂时放后面。

---

# 1. 先把几个概念说清楚

## 1.1 F1 是什么

当前 v1.1 已经有一套人工计算的表格特征。

其中：

- **73 列 sequence feature**
- sequence/context 注册特征合计约 **82 项**
- 已经覆盖：
  - spacer / PBS / RTT 长度
  - GC 含量
  - 编辑位置和几何关系
  - Tm
  - MFE
  - 一部分实验上下文

这些特征本质上是在把序列转换成一组人能理解的数字。

例如：

```text
PBS_length = 13
PBS_GC = 0.54
PBS_Tm = 41.2
RTT_length = 18
edit_position = 6
```

---

## 1.2 encoder 是什么

encoder 的作用可以理解成：

```text
原始序列
    ↓
神经网络
    ↓
一串 embedding 数字
```

例如把一条 DNA 序列压缩成 16 维：

```text
[0.31, -0.08, 1.14, ..., 0.27]
```

这些数字没有预先规定“第 3 维一定代表 GC”之类的含义。

它的价值在于：**让模型自己从原始序列里寻找 F1 没写出来的模式。**

所以 F1 和 encoder 学到的 embedding 是两种互补的信息：

- F1：人为定义、容易解释
- embedding：机器学习、可能发现额外序列规律

---

## 1.3 “机制特征”是什么

机制特征仍然是表格特征，但每组特征都对应 prime editing 的一个具体步骤。

例如：

```text
PBS 是否容易和目标 DNA 配对？
PBS 会不会先和 spacer 自己结合？
RTT 是否太长、太难延伸？
编辑后的 3' flap 是否容易稳定下来？
形成的 heteroduplex 是否容易触发 MMR？
```

这类特征比单纯的 GC、长度、k-mer 更接近真正的生物过程。

---

## 1.4 rate graph 是什么

这是最后阶段才需要做的东西。

可以把 prime editing 写成一条连续过程：

```text
靶点识别 / nick
        ↓
PBS 暴露并起始配对
        ↓
逆转录
        ↓
3' flap 形成与整合
        ↓
heteroduplex 修复
        ↓
最终编辑成功
```

然后分别估计每一步“进行得有多顺利”，最后计算整体成功概率。

这样最终模型除了给出：

```text
预测编辑效率 = 31%
```

还可以进一步解释：

```text
当前设计主要卡在 PBS priming
RT 阶段正常
flap incorporation 较差
MMR 风险较高
```

这会比单纯的黑盒分数更有研究价值。

---

# 2. 先看清楚数据：哪些事情现在能做

## 2.1 主 on-target 数据很大

当前 clean on-target：

- **465,067 条记录**
- **337,399 个 design**
- **103,015 个 unique target**

这个规模足够做：

- F1 / F2 特征工程
- 序列 encoder
- 跨细胞预测
- target-grouped validation

但数据分布很不均衡。

| 细胞 / 实验域 | 记录数 | 占比 |
|---|---:|---:|
| HEK293T | 360,809 | 77.6% |
| K562 | 22,954 | 4.9% |
| K562-MLH1dn | 20,477 | 4.4% |
| mouse hepatocyte in vivo | 17,775 | 3.8% |
| A549 | 15,828 | 3.4% |
| DLD1 | 11,369 | 2.4% |
| HeLa | 4,050 | 0.9% |
| HCT116 | 3,985 | 0.9% |
| NIH3T3 | 3,948 | 0.8% |
| MDA-MB-231 | 3,765 | 0.8% |
| HepG2 | 107 | 极少 |

最关键的问题是：

**HEK293T 占了 77.6%。**

如果直接随机拆行训练，很容易得到很好看的总体指标，同时模型只是学会了 HEK293T 和重复 target 的规律。

因此后面的所有实验都必须围绕 **target 分组 + 跨细胞验证** 来做。

---

## 2.2 chromatin 数据要单独处理

chromatin 数据目前只有：

- 1,202 行
- 1,182 个非空 PE label
- 455 个 track × 4 个窗口
- 合计 **1,820 列**

这里属于典型的：

```text
样本 ~ 1,000
特征 ~ 1,800
```

直接把 1,820 列全部拼进主模型风险很高。

更合理的处理方式是先压成少量生物模块，例如：

- accessibility
- active promoter / enhancer
- transcription
- heterochromatin
- chromatin remodeling / repair

所以 chromatin 暂时作为一条**独立支线**。

---

## 2.3 mismatch / off-target 数据目前不能和主序列模型直接连接

mismatch 数据：

- 29,496 行
- 347 个 source group

但缺少：

- canonical spacer
- PBS
- RTT
- target sequence window

因此它目前适合做自己的 mismatch/off-target 模型。

现阶段不适合把它硬接进 F0/F1 或 sequence encoder。

---

## 2.4 完整 pegRNA RNA folding 还缺一块关键数据

当前只有：

```text
scaffold_class
```

还没有完整注册：

- exact scaffold sequence
- 3' motif
- linker
- U6 leader
- epegRNA motif 等

所以目前可以计算：

- PBS
- RTT
- extension

的局部结构。

完整 pegRNA 的 folding、scaffold integrity、PBS accessibility 等分析，要等 exact scaffold registry 补齐后再做。

---

# 3. 第一主线：把 F1 升级成 F2-mechanistic

这是当前优先级最高的一步。

思路很简单：

**保留现有 F1 中有用的物理量，同时围绕 prime editing 的生物步骤重新组织和补充特征。**

建议先做 5 组。

---

## 3.1 PBS priming / self-inhibition

核心问题：

**PBS 到底更愿意和目标 DNA 配对，还是更容易和 pegRNA 自己发生配对？**

可以计算：

- PBS:target DNA 的 ΔG / Tm
- PBS:spacer 的自互补强度
- PBS 3' 末端配对质量
- `|Tm - 37°C|`
- 最长连续互补区
- terminal-weighted pairing

一个很直观的量可以定义为：

```text
B = -ΔG

priming_margin
= B(PBS : target DNA)
- B(PBS : spacer)
```

直觉上：

```text
priming_margin 越大
→ PBS 更偏向目标 DNA
→ 越有利于正常 priming
```

真正的方向仍然由数据验证。

---

## 3.2 RT burden：逆转录负担

核心问题：

**RT 从 PBS 开始后，要多困难才能真正写过编辑位点并完成 RTT？**

可以加入：

- edit 在 RTT 中的位置比例
- edit 后剩余 homology 长度
- RHA fraction
- RTT 局部二级结构强度
- 最强 hairpin
- homopolymer
- 潜在 pause motif
- write distance

这些信息比一个单独的 `RTT_length` 更接近“RT 实际需要完成多少工作”。

---

## 3.3 flap competition

prime editing 后会出现 edited 3' flap 与原有序列之间的竞争。

可以分别计算：

- edited 3' flap 长度
- competing flap 长度
- 两边的 ΔG
- terminal pairing
- RHA terminal pairing
- `ΔΔG_flap`

例如：

```text
ΔΔG_flap
= ΔG(edited 3' flap annealing)
- ΔG(unedited competing flap)
```

这里暂时保留原始量和差值。

数据会告诉我们什么范围真正有利。

---

## 3.4 MMR substrate

不同编辑会产生不同类型的 heteroduplex。

建议把当前粗粒度的 edit type 拆开成：

- mismatch 类型
- insertion / deletion loop 类型
- bubble length
- mismatch 连续性
- 距 nick 的距离
- 距 PAM / seed 的距离
- 编辑后是否破坏 PAM
- 编辑后是否破坏 seed
- MMR status × substrate interaction

特别适合利用：

```text
K562
vs
K562-MLH1dn
```

这类天然条件差异。

如果某个所谓的“M​​MR 机制特征”真的合理，它在 MMR 正常和抑制条件下应该产生可解释的交互差异。

---

## 3.5 editor_system 拆成机制部件

直接把：

```text
editor_system = PEmax-xxxx
```

作为类别特征，很容易让模型记住数据来源。

建议尽量拆成真正影响机制的部件：

- PEmax 与否
- MLH1dn 与否
- PAM variant
- RT generation
- epegRNA protection
- delivery mode

这样更适合跨数据集和跨细胞迁移。

---

# 4. 第二主线：把原始序列真正塞进模型

这部分和当前 F1 是互补关系。

## 4.1 输入不要只做一条混合字符串

建议明确分成五个对象：

```text
1. target before edit
2. target after edit
3. spacer
4. PBS
5. RTT
```

并额外告诉 encoder：

- 每一段是什么角色
- 正反链方向
- nick 位置
- edit span
- PAM 位置

也就是做成 **edit-aware、segment-aware** 的输入。

---

## 4.2 target before / after 特别适合做差分表示

可以分别得到：

```text
E_ref  = encoder(target before edit)
E_edit = encoder(target after edit)
```

再计算：

```text
ΔE = E_edit - E_ref
```

这样模型直接获得“这次编辑让局部序列发生了什么变化”的表示。

---

## 4.3 第一轮别急着端到端训练大模型

建议第一轮只做 frozen encoder。

流程：

```text
原始序列
  ↓
冻结 encoder
  ↓
embedding
  ↓
训练折内降维
  ↓
8 / 16 / 32 维
  ↓
TFM / XGBoost / MLP
```

第一轮至少比较：

| 实验 | 输入 |
|---|---|
| A | F1 |
| B | 16-d embedding |
| C | F1 + 16-d embedding |

如果 C 在严格 target split 和跨细胞测试中稳定优于 A，说明序列 embedding 真正提供了新信息。

随后才值得尝试：

- LoRA
- 小型 CNN / Transformer
- encoder 的监督训练
- 更深的端到端结构

---

## 4.4 encoder 的优先顺序

### 第一优先：自建 edit-aware paired encoder

输入就是：

```text
target before/after
+ spacer
+ PBS
+ RTT
+ edit / nick / PAM marker
```

优势是完全针对 prime editing 的任务结构设计。

---

### 第二优先：DNABERT-2 / Nucleotide Transformer

把它们作为冻结的 DNA feature extractor。

最值得测试：

- 74-nt target embedding
- edited-reference embedding difference
- spacer / PBS / RTT 分段 embedding

目标维度先控制在：

```text
8 / 16 / 32
```

---

### RNA encoder 放到后面

RNA-FM、RiNALMo 之类可以测试 pegRNA 的 RNA 表示。

当前缺 exact scaffold，因此先做 PBS/RTT/extension 局部实验。

完整 pegRNA RNA encoder 等 scaffold registry 完成后再进入正式比较。

---

# 5. 第三主线：把机制特征组织成自己的算法

原报告提出了一组可以逐步实现的项目算法。

这些目前属于**待验证假设**。

最有价值的地方在于：每个算法都对应 prime editing 的一个步骤，并且可以单独被证伪。

| 简称 | 想回答的问题 |
|---|---|
| AICI | PBS–spacer 自抑制有多强？ |
| PRI | PBS 对目标 DNA 的 priming 条件有多好？ |
| RTBI | RT 完成 RTT 的负担有多大？ |
| FCV | edited / unedited flap 竞争关系如何？ |
| MRSV | heteroduplex 对 MMR 来说是什么样的底物？ |
| SIPE | scaffold 和 3' extension 是否稳定？ |
| CMMS | chromatin 环境是否支持编辑？ |
| MKR | 把以上步骤连成最终成功概率 |

建议第一版只输出原始向量。

例如：

```text
AICI:
- PBS-spacer ΔG
- pairing probability
- longest complementary run
- 3' weighted pairing
```

等这些变量在多个 split、多个细胞中都稳定后，再考虑合成为单一指数。

---

# 6. 最终原创模型：Mechanistic Kinetic Rate Graph

等前面的机制特征稳定后，可以进一步建立：

```text
Target recognition
       ↓
PBS priming
       ↓
Reverse transcription
       ↓
Flap incorporation
       ↓
MMR retention
       ↓
Successful editing
```

每一步对应一个正值 rate：

```text
k_target
k_priming
k_RT
k_flap
k_MMR
```

再通过一个小型：

- Markov graph
- ODE
- competition model

计算最终编辑概率。

这里最关键的研究问题不只是预测精度，还包括：

- 哪一步是 limiting step？
- rate 参数能否稳定估计？
- 换细胞后哪些参数变化？
- MMR inhibition 后模型是否预测到正确方向？
- 前瞻湿实验干预能否验证？

如果这部分成功，它会成为整个项目里最有原创性的算法部分。

---

# 7. Chromatin 单独走一条支线

当前 chromatin 任务的数据量较小。

推荐从最简单的 baseline 开始。

原报告建议先测试 ePRIDICT-light 相关的 6 类信号：

- HDAC2
- H3K4me1
- H3K4me2
- H3K9me3
- H3K27me3
- DNase-seq

然后再把大量 track 压缩成少量机制模块：

```text
accessibility
active promoter/enhancer
transcription
heterochromatin
chromatin remodeling / repair
```

还可以计算多尺度差值，例如：

```text
log1p(signal_100bp)
-
log1p(signal_5000bp)
```

它可以区分：

- 很尖锐的局部开放峰
- 更宽的染色质背景

这条线目前只在 chromatin task 内验证。

要迁移回主 on-target 数据，还需要：

- 染色体坐标
- reference genome build
- 细胞匹配的 track
- endogenous / integrated reporter 的明确区分

---

# 8. 验证方案比模型本身更重要

这个项目最容易出现的假提升来自数据泄漏。

## 8.1 所有 on-target 数据按 target 分组

核心规则：

```text
同一个 target_locus_id
不能同时出现在 train 和 test
```

因为同一个 target 往往对应很多 pegRNA design。

随机按行切分会让模型提前见过测试 target。

---

## 8.2 所有预处理只在训练折拟合

包括：

- PCA
- embedding 降维
- feature selection
- scaling
- imputation
- category encoding
- supervised projection

例如 PCA 应该这样：

```text
train embedding
    ↓
fit PCA
    ↓
transform train/test
```

不要先拿整个数据集 fit PCA 再切分。

---

## 8.3 跨细胞分别报告

至少同时看：

- 每个 cell 的 Spearman
- MAE / RMSE
- cell-macro
- worst-cell
- 多随机种子区间

因为总体 pooled 指标会被 HEK293T 主导。

---

## 8.4 标签本身也高度偏斜

原数据中：

- 至少约 25% label 为 0
- 中位编辑效率约 0.203%

所以只看 RMSE 不够。

建议同时评估：

- rank correlation
- absolute error
- zero / non-zero
- high-efficiency top-k

---

# 9. 最小实验矩阵

不需要一开始把所有东西同时训练。

推荐按下面顺序推进。

| 阶段 | 实验 | 目的 |
|---|---|---|
| 0 | F0_core | 最小基线 |
| 1 | 原版 F1 | 固定正式基线 |
| 2 | F1-pruned | 看清理冗余和重新参数化有没有价值 |
| 3 | + PBS priming / self-inhibition | 验证第一组机制特征 |
| 4 | + RT / flap | 得到 F2_mechanistic_v0 |
| 5 | + MMR / editor decomposition | 测跨细胞机制 |
| 6 | 16-d edit-aware embedding | 测原始序列是否补充显式特征 |
| 7 | 16-d DNABERT-2 / NT | 测外部预训练知识是否有增量 |
| 8 | chromatin modules | 独立支线 |
| 9 | full RNA / rate graph | 最后阶段 |

---

# 10. 推荐的实际实施顺序

## 阶段 1：F2_mechanistic_v0

先做：

- F1 去常数 / 去明显冗余
- PBS–spacer competition
- PBS target priming
- RT burden
- flap competition
- MMR substrate
- editor mechanism decomposition

建议总特征宽度先控制在大约 **80–100**。

目标是用更有信息量的变量替换冗余变量，而不是无限增加列数。

---

## 阶段 2：受控 encoder

做：

- edit-aware paired encoder
- DNABERT-2 / Nucleotide Transformer frozen embedding
- 8 / 16 / 32 维消融
- embedding cache
- 计算成本记录

只有在严格 split 下稳定增加性能，才继续训练 encoder。

---

## 阶段 2b：chromatin

独立完成：

```text
six-track baseline
        ↓
预定义 chromatin modules
        ↓
全部 track 的 regularized baseline
```

比较：

- 精度
- 跨折稳定性
- 特征数量

---

## 阶段 3：完整 RNA + rate graph

前置条件：

- exact scaffold registry
- motif / linker
- delivery metadata
- 更清楚的实验条件
- prospective wet-lab design

然后做：

- full pegRNA folding
- SIPE
- MKR
- 参数不确定性
- 前瞻湿实验验证

---

# 11. 当前几个明确的坑

### 1. 随机按行切数据

会让相同 target 泄漏到 train / test。

### 2. 直接把 1,820 个 chromatin 特征拼进主模型

当前样本量支撑不足，优先做低维模块。

### 3. 现在就计算“完整 pegRNA folding”

缺 exact scaffold / motif / linker，结果会混入人为假设。

### 4. 把 mismatch 表硬接 sequence encoder

当前缺 canonical sequence。

### 5. 在全数据上先 PCA 再 CV

属于数据泄漏。

### 6. 一开始就端到端训练大 encoder

如果 frozen embedding 都没有稳定增益，大规模 fine-tuning 很难说明真正学到了新信息。

### 7. 用一次 SHAP 排名直接宣称生物机制

真正值得保留的机制特征，应该在：

- 不同 target split
- 不同 cell
- 不同模型
- matched-target 分析
- 最终湿实验

中保持相对稳定。

---

# 12. 目前最推荐的项目版本

如果现在就冻结一版路线，我会把项目收敛成：

```text
prime_editing_unified v1.1
        ↓
F1-pruned
        ↓
F2_mechanistic_v0
  ├─ PBS competition / priming
  ├─ RT burden
  ├─ flap competition
  ├─ MMR substrate
  └─ editor mechanism
        ↓
+ 16-d edit-aware sequence embedding
        ↓
TFM / interpretable baseline
        ↓
跨 target + 跨细胞验证
        ↓
Mechanistic Rate Graph
        ↓
前瞻湿实验验证
```

这条路线的优势很清楚：

- 数据现在就能支撑大部分工作
- 原始序列能够进入模型
- 保留可解释性
- 每个机制假设都能单独消融
- 后面能够自然连接湿实验
- 最终有机会形成自己的机制算法，而不是只换一个预测器

---

# 13. 下一步真正需要补的数据

按优先级：

1. **exact scaffold / motif / linker registry**
2. 明确每个 editor system 的机制部件
3. 更多可信 genomic coordinate + genome build
4. endogenous / integrated reporter 标记
5. 更统一的 delivery metadata
6. 为 HeLa、HepG2、mouse hepatocyte 等前瞻实验预注册候选

---

# 14. 最后压缩成一句研究路线

**先用机制知识重写特征，再让小型序列 encoder 补充人工特征遗漏的信息，最后把两者组织成一个能够解释 prime editing 各步骤瓶颈的机制模型，并用严格跨 target、跨细胞和湿实验验证证明它。**

---

## 附：原调研中的证据层级

原报告将依据大致分为三类：

- **A：prime editing 直接证据**
  - ePRIDICT
  - DTMP-Prime
  - epegRNA
  - PBS–spacer auto-inhibition
  - PE structural studies
  - MMR studies
- **B：邻近领域的 foundation model / encoder 证据**
  - DNABERT-2
  - Nucleotide Transformer
  - RNA-FM
  - RiNALMo
- **C：本项目提出、仍需验证的算法**
  - AICI
  - PRI
  - RTBI
  - FCV
  - MRSV
  - SIPE
  - CMMS
  - MKR

其中 OptiPrime 在原报告中被作为方向性先例引用，但目前仍属于预印本证据。

---

## 附：原始数据边界速查

| 数据组件 | 当前状态 | 适合做什么 |
|---|---|---|
| clean on-target | 465,067 rows | F1/F2、encoder、跨细胞 |
| F1 | 73 sequence features | 机制重构、解释 |
| chromatin | 1,202 rows / 1,820 cols | 独立低维模块 |
| mismatch/off-target | 29,496 rows | 独立任务 |
| full pegRNA RNA | 缺 exact scaffold sequence | 暂缓 full-fold |
| genomic context | 缺通用坐标 | 暂缓 AlphaGenome/Borzoi 类迁移 |

