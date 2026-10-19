# PrimeTab HeLa Prime Editing 实验 Protocol

**版本：2026-09-16｜两块 24 孔板｜两次独立生物学重复｜无 barcode｜Sanger 与 NGS 并行**

---

## 0. 本轮实验设计

### 0.1 实验规模

本轮先完成 **2 块 24 孔板**，记为：

- **R1：Biological replicate 1**
- **R2：Biological replicate 2**

每个基因原则上包含 5 组：

1. Control：PE2 + 原始 pU6
2. RNA1：PE2 + pegRNA-1 plasmid
3. RNA2：PE2 + pegRNA-2 plasmid
4. RNA3：PE2 + pegRNA-3 plasmid
5. RNA4：PE2 + pegRNA-4 plasmid

由于 **FANCF-2 plasmid 尚未到货**：

- FANCF：Control、1、3、4，共 **4 组**
- DNMT1：Control、1、2、3、4，共 **5 组**
- HEK3：Control、1、2、3、4，共 **5 组**
- EMX1：Control、1、2、3、4，共 **5 组**

因此：

- 每块板：**19 个正式样本**
- 两块板：**38 个正式样本**

---

## 0.2 PCR、Sanger、NGS 三者的关系

本轮采用以下固定逻辑：

### PCR

**38 个样本全部分开 PCR。**

每个样本保持独立身份，不进行任何 PCR 前混样。

### Sanger 一代测序

**38 个 PCR 产物全部分开送一代测序。**

每个 PCR 产物对应一次独立 Sanger 测序，不混样。

### NGS 二代测序

PCR、电泳 QC、纯化、定量完成后，再进行 NGS pooling。

**同一个 Replicate、同一个实验组中的不同基因混在一起。**

例如：

`R1_RNA1 = FANCF-1 + DNMT1-1 + HEK3-1 + EMX1-1`

由于 FANCF、DNMT1、HEK3、EMX1 的 amplicon 序列本身不同，测序后可以分别比对到四个 reference，从而按基因拆分。

因此：

- **没有 barcode**
- Gene 身份由 amplicon sequence 本身确定
- Group 身份由不同 NGS pool / library index 确定
- R1、R2 保持独立

最终形成：

**2 replicates × 5 groups = 10 个 NGS pools**

其中 RNA2 pool 因 FANCF-2 缺失，只含 DNMT1、HEK3、EMX1 三个基因。

---

# 第一部分：铺板与转染

## 1. 24 孔板布局

R1、R2 两块板使用完全相同布局。

|  | Control | RNA1 | RNA2 | RNA3 | RNA4 | 备用 |
|---|---|---|---|---|---|---|
| **FANCF** | FANCF-Control | FANCF-1 | **NA** | FANCF-3 | FANCF-4 | 空 |
| **DNMT1** | DNMT1-Control | DNMT1-1 | DNMT1-2 | DNMT1-3 | DNMT1-4 | 空 |
| **HEK3** | HEK3-Control | HEK3-1 | HEK3-2 | HEK3-3 | HEK3-4 | 空 |
| **EMX1** | EMX1-Control | EMX1-1 | EMX1-2 | EMX1-3 | EMX1-4 | 空 |

FANCF-RNA2 对应孔不进行正式转染。

---

# 2. Day 0：铺板

沿用此前已经确定的铺板条件：

- 每孔约 **5 × 10^4 HeLa cells**
- 每孔最终培养体积 **500 μL**
- 每孔加入：
  - **20 μL 细胞悬液**
  - **480 μL 完全培养基**

## 每块板

19 个正式孔理论需要：

- 细胞悬液：19 × 20 μL = **380 μL**
- 完全培养基：19 × 480 μL = **9.12 mL**

实际按 20 孔准备：

- 细胞悬液：**400 μL**
- 完全培养基：**9.6 mL**

## 两块板

建议准备：

- 细胞悬液：约 **800 μL**
- 完全培养基：约 **19.2 mL**

### 操作

1. 每个正式孔先加入 **480 μL 完全培养基**。
2. 轻柔充分混匀细胞悬液。
3. 每孔加入 **20 μL 细胞悬液**。
4. 每铺 4–6 孔重新轻柔混匀细胞悬液，防止细胞沉降造成孔间差异。
5. 轻轻前后、左右晃动培养板，使细胞分布均匀。
6. 37°C、5% CO₂ 培养过夜。
7. 次日转染前观察，目标约 **60–70% confluence**。

---

# 3. Day 1：转染

## 3.1 每个正式孔的 DNA 条件

固定：

| 成分 | 每孔 |
|---|---:|
| PE2 plasmid | **375 ng** |
| pU6 / pegRNA plasmid | **125 ng** |
| 总 DNA | **500 ng** |

已知质粒浓度：

### PE2

- 浓度：**192.79 ng/μL**
- 每孔 375 ng 对应：

`375 / 192.79 = 1.95 μL`

### 原始 pU6 Control

- 浓度：**53 ng/μL**
- 每孔 125 ng 对应：

`125 / 53 = 2.36 μL`

### 所有 pegRNA plasmid

用户给定浓度：

**0.1 mg/mL = 100 ng/μL**

因此每孔 125 ng：

`125 / 100 = 1.25 μL`

即：

> **所有 pegRNA plasmid 均固定加入 1.25 μL/孔。**

本轮共有 **15 种可用 pegRNA plasmid**，每种在 R1、R2 中各使用一次。

---

# 4. 转染当天究竟准备多少管

## 每块板

准备：

### 19 个独立 DNA/complex tubes

分别标记：

1. FANCF-Control
2. FANCF-1
3. FANCF-3
4. FANCF-4
5. DNMT1-Control
6. DNMT1-1
7. DNMT1-2
8. DNMT1-3
9. DNMT1-4
10. HEK3-Control
11. HEK3-1
12. HEK3-2
13. HEK3-3
14. HEK3-4
15. EMX1-Control
16. EMX1-1
17. EMX1-2
18. EMX1-3
19. EMX1-4

### 另准备 3 个 Master 管

- PE2 Master
- Control-pU6 Add Mix
- GoldenTran-DM Dilution

所以：

- 每块板约 **22 管**
- 两块板约 **44 管**

R1 与 R2 **分别独立配制**。

---

# 5. 每块板具体配液

以下流程 R1 完整做一次，再对 R2 独立重复一次。

---

## 5.1 PE2 Master：一次覆盖整块板

目的：

使每个样本直接取 **5.00 μL PE2 Master**，其中恰好含 375 ng PE2。

按 **20 reactions** 配：

| 成分 | 每块板 |
|---|---:|
| PE2 stock，192.79 ng/μL | **38.90 μL** |
| Opti-MEM | **61.10 μL** |
| 总体积 | **100.00 μL** |

轻柔混匀。

然后向该板的 **19 个 DNA 管各加入 5.00 μL PE2 Master**。

每管此时含：

- PE2：375 ng
- 体积：5.00 μL

两块板 PE2 stock 总消耗：

`38.90 × 2 = 77.80 μL`

约等于 15.0 μg PE2，远低于现有 80.97 μg 库存。

---

# 6. Control 怎么配

每块板有 4 个 Control：

- FANCF-Control
- DNMT1-Control
- HEK3-Control
- EMX1-Control

每个 Control 管已经有：

**5.00 μL PE2 Master**

再加入：

- pU6，53 ng/μL：**2.36 μL**
- Opti-MEM：**2.64 μL**

因此每个 Control DNA tube：

| 成分 | 体积 |
|---|---:|
| PE2 Master | 5.00 μL |
| pU6 | 2.36 μL |
| Opti-MEM | 2.64 μL |
| **合计** | **10.00 μL** |

对应：

- PE2 = 375 ng
- pU6 = 125 ng
- 总 DNA = 500 ng

为了减少重复吸取，也可以每块板单独配一个 4.5× `Control-pU6 Add Mix`：

| 成分 | 4.5× |
|---|---:|
| pU6 | **10.62 μL** |
| Opti-MEM | **11.88 μL** |
| 总量 | **22.50 μL** |

然后向 4 个 Control 管各加 **5.00 μL**。

---

# 7. 15 个 pegRNA 条件怎么配

每个 pegRNA plasmid 浓度统一为：

**100 ng/μL**

所以每个 pegRNA 条件完全统一：

| 成分 | 每管 |
|---|---:|
| PE2 Master | **5.00 μL** |
| 对应 pegRNA plasmid | **1.25 μL** |
| Opti-MEM | **3.75 μL** |
| **总 DNA 稀释液** | **10.00 μL** |

对应：

- PE2 = 375 ng
- pegRNA plasmid = 125 ng
- 总 DNA = 500 ng

### 每块板需要逐管加入的 pegRNA

#### FANCF

- FANCF-1：1.25 μL
- FANCF-3：1.25 μL
- FANCF-4：1.25 μL

#### DNMT1

- DNMT1-1：1.25 μL
- DNMT1-2：1.25 μL
- DNMT1-3：1.25 μL
- DNMT1-4：1.25 μL

#### HEK3

- HEK3-1：1.25 μL
- HEK3-2：1.25 μL
- HEK3-3：1.25 μL
- HEK3-4：1.25 μL

#### EMX1

- EMX1-1：1.25 μL
- EMX1-2：1.25 μL
- EMX1-3：1.25 μL
- EMX1-4：1.25 μL

合计：

**15 个 pegRNA tubes/plate**

每个管均为：

> 5.00 μL PE2 Master  
> + 1.25 μL 对应 pegRNA plasmid  
> + 3.75 μL Opti-MEM  
> = 10.00 μL

### pegRNA 总消耗量

每种 pegRNA：

- R1：1.25 μL
- R2：1.25 μL
- 合计：**2.50 μL**

即每种 pegRNA 总消耗：

`2.50 μL × 100 ng/μL = 250 ng`

15 种 pegRNA 总共只消耗约：

**3.75 μg DNA**

---

# 8. GoldenTran-DM 配制

本轮严格采用组内既定 SOP：

> **核酸稀释液加入 GoldenTran-DM 稀释液中。**

每孔维持说明书标准用量：

- 总 DNA：**0.50 μg**
- GoldenTran-DM：**1.00 μL**

GoldenTran-DM 现有约 45 μL，其中已经主动保留约 5 μL 作为余量，因此本轮两块板按 **40 μL 实际使用量**规划，不再降低单孔剂量。

---

## 8.1 每块板 GoldenTran-DM Master

每块板按 **20 reactions** 配：

| 成分 | 每块板 |
|---|---:|
| GoldenTran-DM | **20.0 μL** |
| Opti-MEM | **180.0 μL** |
| 总体积 | **200.0 μL** |

轻柔混匀。

19 个正式样本实际需要 190 μL，剩余约 10 μL 作为配液和移液余量。

两块板总 GoldenTran-DM 用量：

**20 μL × 2 = 40 μL**

---

# 9. 形成 DNA–GoldenTran complex：DNA 加入 GoldenTran

由于组内 protocol 明确采用 **“核酸加入转染试剂”** 的方向，因此不能把 GoldenTran-DM 稀释液加到已经装有 DNA 的管中。

每块板需要同时准备：

- **19 个 DNA dilution tubes**
- **19 个 GoldenTran recipient tubes**

DNA dilution tubes 中分别配好 10 μL DNA 稀释液；GoldenTran recipient tubes 中先加入 10 μL GoldenTran-DM 稀释液。

## 9.1 DNA dilution tubes

### Control 管

每管：

- PE2 Master：**5.00 μL**
- 原始 pU6：**2.36 μL**
- Opti-MEM：**2.64 μL**

合计：**10.00 μL**

### pegRNA 管

每管：

- PE2 Master：**5.00 μL**
- 对应 pegRNA plasmid（100 ng/μL）：**1.25 μL**
- Opti-MEM：**3.75 μL**

合计：**10.00 μL**

## 9.2 GoldenTran recipient tubes

从该板的 GoldenTran Master 中，向 19 个对应编号的 recipient tubes：

- 每管加入 **10.00 μL GoldenTran-DM dilution**

每管相当于含：

- GoldenTran-DM：**1.00 μL**
- Opti-MEM：**9.00 μL**

## 9.3 混合顺序

严格执行：

> **将 10 μL DNA dilution 全部加入对应的 10 μL GoldenTran-DM dilution 中。**

即：

`DNA dilution → GoldenTran-DM dilution`

最终每管得到：

- DNA：0.50 μg
- GoldenTran-DM：1.00 μL
- complex 总体积：20 μL

建议按基因分 4 批完成，避免 19 个样本的复合时间差过大。

### FANCF

4 个样本。

### DNMT1

5 个样本。

### HEK3

5 个样本。

### EMX1

5 个样本。

每批具体操作：

1. 对本批 GoldenTran recipient tubes，各加入 **10 μL GoldenTran-DM dilution**。
2. 将对应 DNA tube 中的 **10 μL DNA dilution 全部吸取**。
3. **把 DNA dilution 加入 GoldenTran recipient tube。**
4. 轻柔吹打混匀 2–3 次，避免剧烈涡旋。
5. 本批最后一管混合完成后开始计时。
6. 室温静置 **10 min**。
7. 将每管全部 **20 μL complex** 缓慢滴加到对应 24 孔板孔中。
8. 轻轻前后、左右晃动培养板。
9. 再开始下一基因批次。

> R1 和 R2 分别独立完成上述配制和复合过程，不共用已经形成的转染复合物。

---

# 10. 转染后培养

- 转染时培养基保持正常完全培养基。
- 转染后约 24 h 观察细胞状态。
- 建议约 24 h 后统一换为 **500 μL 新鲜完全培养基/孔**。
- 继续培养至转染后约 **72 h** 收样。

---

# 第二部分：收样与 gDNA

## 11. 收样

正式样本：

**38 份**

每个孔保持完全独立。

样本命名：

例如：

- R1_FANCF_Control
- R1_FANCF_1
- R1_FANCF_3
- R1_FANCF_4
- …
- R2_EMX1_4

操作：

1. 吸去培养基。
2. PBS 洗 1 次。
3. 胰蛋白酶消化。
4. 完全培养基终止。
5. 吹打均匀。
6. 整孔细胞转入对应编号 1.5 mL tube。
7. 立即进入 gDNA 提取。

---

# 12. gDNA 提取

使用：

**SPARKeasy Blood/Tissue/Cell DNA Kit（AA0902）**

按培养细胞说明书执行。

每个样本：

1. 12,000 rpm 离心 10 s，收细胞。
2. 弃上清。
3. 加 200 μL 1× PBS 重悬。
4. 12,000 rpm 离心 10 s。
5. 完全去上清。
6. 180 μL 1× PBS 重悬。
7. 加 **20 μL Proteinase K**。
8. 加 **200 μL CB**，立即充分混匀。
9. 70°C，10 min。
10. 冷却。
11. 加 **100 μL 异丙醇**。
12. 混匀后全部加入预平衡 AC column。
13. 12,000 rpm，60 s。
14. 加 **500 μL IR**，离心 30 s。
15. 加 **600 μL WB**，离心 30 s。
16. 重复 WB 一次。
17. 空柱离心 2 min。
18. 转移至干净 tube。
19. 膜中央加入 **50 μL 65–70°C 预热 EB**。
20. 室温 3–5 min。
21. 12,000 rpm，1 min。
22. 洗脱液重新加回 column。
23. 室温 2 min。
24. 再离心 1 min。

---

# 13. gDNA 定量与留样

建议：

- master gDNA 全部编号后 -20°C 保存
- 只取一部分制作 PCR working aliquot

目标 working concentration：

**20 ng/μL**

正式 PCR：

**100 ng gDNA / reaction**

即：

**5 μL × 20 ng/μL**

至少保留 **50% master gDNA**，避免 PCR 失败后重新转染。

---

# 第三部分：PCR

## 14. 已订购的 PCR 引物

附件订单中共订购 **8 条 PCR primers，4 对**。

这些引物：

- **没有 barcode**
- 5′端已经带有固定 universal sequencing/library overhang
- 3′端为 gene-specific primer

因此 PCR 时直接使用订购的完整序列，不需要再人为添加任何 barcode。

### FANCF

**FANCF_F**

`ACACTCTTTCCCTACACGACGCTCTTCCGATCTATGGATGTGGCGCAGGTAG`

**FANCF_R**

`GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCTCGTATCATTTCGCGGATGTTCC`

### DNMT1

**DNMT1_F**

`ACACTCTTTCCCTACACGACGCTCTTCCGATCTCACATGTGAACGGACAGATTGAC`

**DNMT1_R**

`GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCTTGTTACTCGCCTGTCAAGTGG`

### HEK3

**HEK3_F**

`ACACTCTTTCCCTACACGACGCTCTTCCGATCTCGCCCATGCAATTAGTCTATTTCTG`

**HEK3_R**

`GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCTACCAGGAGCTGCACATACTAGCC`

### EMX1

**EMX1_F**

`ACACTCTTTCCCTACACGACGCTCTTCCGATCTGCCTCCTGAGTTTCTCATCTGTG`

**EMX1_R4**

`GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCTTGCCCACCCTAGTCATTGGAG`

---

## 14.1 一个非常重要的变化：电泳条带会比 genomic amplicon 更长

这 8 条引物的 5′ universal tails 长度分别约为：

- Forward tail：33 nt
- Reverse tail：34 nt

PCR 完成后，这两段 tail 都会被写入最终双链 amplicon。

因此电泳时应按“genomic amplicon + 67 bp”判断条带。

预计：

| Gene | Genomic region | 加 5′ tails 后最终 PCR product |
|---|---:|---:|
| FANCF | ~220 bp | **~287 bp** |
| DNMT1 | ~203 bp | **~270 bp** |
| HEK3 | ~205 bp | **~272 bp** |
| EMX1 | ~219 bp | **~286 bp** |

所以跑胶时：

> **目标不是 200–220 bp，而是约 270–290 bp。**

这一点必须按本版执行。

---

# 15. Primer 工作液

如果订购的引物为冻干粉，建议：

1. 配成 **100 μM stock**
2. 再配 **10 μM working solution**

PCR 全部使用：

**10 μM primer working solution**

不要频繁冻融 100 μM stock。

---

# 16. PCR 数量

正式 PCR：

- FANCF：4 groups × 2 repeats = **8**
- DNMT1：5 × 2 = **10**
- HEK3：5 × 2 = **10**
- EMX1：5 × 2 = **10**

共：

**38 个独立 PCR reactions**

另建议：

- FANCF NTC × 1
- DNMT1 NTC × 1
- HEK3 NTC × 1
- EMX1 NTC × 1

总计：

**42 reactions**

每个样本始终独立 PCR。

---

# 17. PCR 体系：50 μL

使用：

**2× SparkHiFi Max Master Mix（with dye）**

每个正式 reaction：

| 成分 | 每管 |
|---|---:|
| 2× SparkHiFi Max Master Mix | **25.0 μL** |
| Forward primer，10 μM | **2.0 μL** |
| Reverse primer，10 μM | **2.0 μL** |
| gDNA | **100 ng** |
| ddH₂O | 补至 50 μL |
| 总体积 | **50.0 μL** |

如果 gDNA 已统一为 20 ng/μL：

| 成分 | 每管 |
|---|---:|
| 2× Mix | 25 μL |
| Forward，10 μM | 2 μL |
| Reverse，10 μM | 2 μL |
| gDNA，20 ng/μL | 5 μL |
| ddH₂O | 16 μL |
| **总计** | **50 μL** |

---

# 18. PCR Master Mix：按基因分别配

由于同一基因的不同实验组使用完全相同的一对 PCR primers：

> **每个基因单独配 1 个 PCR Master Mix。**

gDNA 不加入 Master Mix，而是最后逐管加入。

---

## FANCF Master

8 正式样本 + 1 NTC。

按 **10 reactions** 配：

| 成分 | 10× |
|---|---:|
| 2× SparkHiFi | **250 μL** |
| FANCF_F，10 μM | **20 μL** |
| FANCF_R，10 μM | **20 μL** |
| ddH₂O | **160 μL** |
| 总量 | **450 μL** |

每个 PCR tube：

- 45 μL FANCF Master
- + 5 μL gDNA working solution

NTC：

- 45 μL Master
- + 5 μL nuclease-free water

---

## DNMT1 Master

10 正式样本 + 1 NTC。

按 **12 reactions** 配：

| 成分 | 12× |
|---|---:|
| 2× SparkHiFi | **300 μL** |
| DNMT1_F，10 μM | **24 μL** |
| DNMT1_R，10 μM | **24 μL** |
| ddH₂O | **192 μL** |
| 总量 | **540 μL** |

---

## HEK3 Master

按 **12 reactions** 配：

| 成分 | 12× |
|---|---:|
| 2× SparkHiFi | **300 μL** |
| HEK3_F，10 μM | **24 μL** |
| HEK3_R，10 μM | **24 μL** |
| ddH₂O | **192 μL** |
| 总量 | **540 μL** |

---

## EMX1 Master

按 **12 reactions** 配：

| 成分 | 12× |
|---|---:|
| 2× SparkHiFi | **300 μL** |
| EMX1_F，10 μM | **24 μL** |
| EMX1_R4，10 μM | **24 μL** |
| ddH₂O | **192 μL** |
| 总量 | **540 μL** |

---

# 19. PCR reagent 库存核算

2× SparkHiFi 总消耗：

- FANCF：250 μL
- DNMT1：300 μL
- HEK3：300 μL
- EMX1：300 μL

总计：

**1,150 μL = 1.15 mL**

现有：

**2.00 mL**

预计剩余：

**约 0.85 mL**

因此足够：

- 本轮 38 个正式 PCR
- 4 个 NTC
- 少量失败样本重做
- 后续补 FANCF-2

---

# 20. PCR 程序

这些 PCR primers 含较长 5′ universal tail。

**退火温度应主要依据 3′ gene-specific 部分，而不是按整条 52–58 nt primer 的总 Tm 计算。**

四对核心 gene-specific primers 的 Tm 接近，因此本轮先统一：

| Step | Temperature | Time | Cycles |
|---|---:|---:|---:|
| Initial denaturation | **95°C** | **3 min** | 1 |
| Denaturation | **95°C** | **15 s** | 30 |
| Annealing | **56°C** | **15 s** | 30 |
| Extension | **72°C** | **15 s** | 30 |
| Final extension | **72°C** | **5 min** | 1 |
| Hold | 4°C | ∞ | — |

如果个别基因出现弱扩增或非特异：

- 优先针对该基因做 **54–60°C gradient PCR**
- 使用保留的 gDNA 重新 PCR
- 不重新转染

---

# 第四部分：电泳 QC

## 21. 所有 PCR 产物都跑胶 QC

PCR 后每个样本取：

**5 μL**

PCR Mix 本身含 loading dye，可直接上样。

建议：

- **2% agarose**
- 1× TAE
- 100 bp DNA ladder
- 120 V
- 约 20–25 min

判断：

### 目标

清晰、单一主带：

**约 270–290 bp**

### 不应进入 NGS pool 的情况

- 无带
- 多条明显强带
- 大量 primer dimer
- NTC 阳性

遇到上述情况，先重 PCR。

---

# 22. PCR 后分流

每管：

**50 μL PCR**

先取：

**5 μL → 电泳**

剩余约：

**45 μL**

若单一正确条带：

1. 对剩余 PCR product 做 PCR clean-up / purification。
2. 定量。
3. 分成三个用途：

```text
Purified PCR product
├── Sanger aliquot
├── NGS pooling aliquot
└── Backup aliquot
```

---

# 第五部分：Sanger 一代测序

## 23. 38 个样本全部分开送

Sanger：

- **不混样**
- 一个 PCR sample 对应一个独立 Sanger sample

总数：

**38 个 Sanger samples**

本轮首先做单向测序即可。

建议优先使用对应的 **Forward primer** 作为测序方向，以便所有样本方向统一。

### 关于已订购长 PCR primer

本批 PCR primers 长度约 52–58 nt，因为带 5′ universal tail。

第一轮 PCR 完成后，tail 已经成为最终 amplicon 的一部分，因此从模板互补关系上，这些完整 PCR primers 可以作为 sequencing primer。

但由于不同 Sanger 平台对 sequencing primer 长度要求可能不同：

> **正式送样前向生工确认是否接受这批 52–58 nt PCR primer直接作为 Sanger sequencing primer。**

若生工要求常规短 sequencing primer，则只需额外补订每个基因 1 条 core primer，共 **4 条**：

- FANCF：`ATGGATGTGGCGCAGGTAG`
- DNMT1：`CACATGTGAACGGACAGATTGAC`
- HEK3：`CGCCCATGCAATTAGTCTATTTCTG`
- EMX1：`GCCTCCTGAGTTTCTCATCTGTG`

无需重新 PCR。

---

# 第六部分：NGS 二代测序

## 24. 先分别 PCR，再四基因混样

关键顺序：

```text
38 个独立 gDNA
↓
38 个独立 PCR
↓
38 个独立电泳 QC
↓
38 个独立纯化
↓
38 个独立定量
↓
保留 Sanger aliquot
↓
再进行 NGS pooling
```

**绝对不要在 PCR 前混 gDNA，也不要在 PCR 未完成 QC 前混产物。**

---

# 25. 10 个 NGS pools

## R1

### R1_Control

混：

- FANCF-Control
- DNMT1-Control
- HEK3-Control
- EMX1-Control

### R1_RNA1

混：

- FANCF-1
- DNMT1-1
- HEK3-1
- EMX1-1

### R1_RNA2

FANCF-2 缺失，只混：

- DNMT1-2
- HEK3-2
- EMX1-2

### R1_RNA3

混：

- FANCF-3
- DNMT1-3
- HEK3-3
- EMX1-3

### R1_RNA4

混：

- FANCF-4
- DNMT1-4
- HEK3-4
- EMX1-4

---

## R2

同理：

1. **R2_Control**：4 genes
2. **R2_RNA1**：4 genes
3. **R2_RNA2**：3 genes，无 FANCF-2
4. **R2_RNA3**：4 genes
5. **R2_RNA4**：4 genes

最终：

**10 个独立 NGS samples / pools**

后续由生工分别加入 library index。

---

# 26. 四个基因怎么混

先对 purified PCR products 定量。

因为四个最终 PCR products 长度约：

- FANCF ~287 bp
- DNMT1 ~270 bp
- HEK3 ~272 bp
- EMX1 ~286 bp

长度非常接近。

推荐采用：

**等摩尔 pooling**

双链 DNA 近似：

`C(nM) = C(ng/μL) × 10^6 / (660 × length(bp))`

先把各基因换算为 molar concentration，再加入相同 pmol。

如果时间非常紧，因四者长度只差约 17 bp，等质量混样也会非常接近等摩尔；但最终正式方案优先等摩尔。

---

# 27. NGS 后如何拆分

每个 NGS pool 的 group 已经由独立 library/index 决定。

pool 内的 reads 再分别比对到：

- FANCF reference
- DNMT1 reference
- HEK3 reference
- EMX1 reference

即可拆成不同基因。

因此本版的信息编码方式是：

| 信息 | 来源 |
|---|---|
| Biological replicate | R1 / R2 独立 library |
| 实验 Group | 10 个独立 NGS pool / index |
| Gene | amplicon sequence mapping |
| 编辑状态 | reads 内目标位点序列 |

**不需要 barcode。**

---

# 第七部分：必须保留的 backup

## gDNA

每个样本 master gDNA：

**-20°C 保存**

不要全部用于 PCR。

## 单样本 PCR product

每个纯化后的 PCR product：

- Sanger aliquot
- NGS aliquot
- Backup aliquot

均保留明确编号。

## NGS pools

10 个 pool 送样前各留一小份：

**-20°C backup**

---

# 28. 最终 Checklist

## 转染

- [ ] R1：19 个正式样本
- [ ] R2：19 个正式样本
- [ ] FANCF-2 标记 NA
- [ ] 每孔 PE2 375 ng
- [ ] Control：pU6 125 ng
- [ ] pegRNA：100 ng/μL，每孔 **1.25 μL = 125 ng**
- [ ] DNA 总量 500 ng/孔
- [ ] GoldenTran-DM：**1.00 μL/孔**
- [ ] 每块板配 20 μL GoldenTran + 180 μL Opti-MEM
- [ ] 每块板另准备 19 个 GoldenTran recipient tubes
- [ ] **10 μL DNA dilution 加入 10 μL GoldenTran-DM dilution**
- [ ] 两块板共消耗约 40 μL GoldenTran-DM

## PCR

- [ ] 38 个样本全部独立 PCR
- [ ] 4 个 NTC
- [ ] 使用附件中已经订购的 8 条完整 PCR primers
- [ ] 无 barcode
- [ ] 每管 50 μL
- [ ] gDNA 100 ng
- [ ] 56°C annealing 起始
- [ ] 预计电泳条带 **270–290 bp**
- [ ] SparkHiFi 预计消耗约 1.15 mL

## Sanger

- [ ] 38 个样本分别送
- [ ] 不混样
- [ ] 单向测序即可
- [ ] 优先统一用 Forward direction
- [ ] 先确认生工是否接受 52–58 nt PCR primer 直接作为 sequencing primer

## NGS

- [ ] 38 个样本分别 PCR、QC、纯化、定量
- [ ] Sanger aliquot 先留出
- [ ] 再按 Replicate × Group 混样
- [ ] 四个不同基因可混
- [ ] 同一个基因的不同 group 不能混
- [ ] R1/R2 不能混
- [ ] 最终 10 个 NGS pools
- [ ] RNA2 pool 只有 3 genes
- [ ] 优先等摩尔 pooling
