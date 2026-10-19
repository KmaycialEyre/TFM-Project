# PrimeTab HeLa Prime Editing 实验 Protocol

**版本：2026-09-16 更新版｜FANCF-2 已到货｜2 块 24 孔板｜2 次生物学重复｜Sanger + NGS 并行**

---

## 0. 本轮最终实验规模

FANCF-2 已到货，因此恢复完整设计：

- 4 个基因：FANCF、DNMT1、HEK3、EMX1
- 每个基因 5 组：
  1. Control：PE2 + 原始 pU6
  2. RNA1：PE2 + pegRNA-1 plasmid
  3. RNA2：PE2 + pegRNA-2 plasmid
  4. RNA3：PE2 + pegRNA-3 plasmid
  5. RNA4：PE2 + pegRNA-4 plasmid
- 2 次独立生物学重复：R1、R2

因此：

- 每块 24 孔板：**20 个正式样本**
- 两块板：**40 个正式样本**
- 16 种 pegRNA plasmid 均参与实验

### 24 孔板布局

R1、R2 完全相同：

|  | Control | RNA1 | RNA2 | RNA3 | RNA4 | 备用 |
|---|---|---|---|---|---|---|
| **FANCF** | FANCF-Control | FANCF-1 | FANCF-2 | FANCF-3 | FANCF-4 | 空 |
| **DNMT1** | DNMT1-Control | DNMT1-1 | DNMT1-2 | DNMT1-3 | DNMT1-4 | 空 |
| **HEK3** | HEK3-Control | HEK3-1 | HEK3-2 | HEK3-3 | HEK3-4 | 空 |
| **EMX1** | EMX1-Control | EMX1-1 | EMX1-2 | EMX1-3 | EMX1-4 | 空 |

---

# 第一部分：铺板和转染

## 1. Day 0：铺板

沿用既定条件：

- 每孔约 **5 × 10^4 HeLa cells**
- 每孔最终体积：**500 μL**
- 每孔：
  - **20 μL 细胞悬液**
  - **480 μL 完全培养基**

### 每块板实际 20 个实验孔

- 细胞悬液：20 × 20 μL = **400 μL**
- 完全培养基：20 × 480 μL = **9.60 mL**

### 两块板

- 细胞悬液：**800 μL**
- 完全培养基：**19.20 mL**

建议细胞悬液和培养基实际多准备少量操作余量。

### 操作

1. 对应 20 个正式孔各加入 480 μL 完全培养基。
2. 充分但轻柔混匀细胞悬液。
3. 每孔加入 20 μL 细胞悬液。
4. 每铺 4–6 孔重新轻柔混匀细胞悬液。
5. 轻轻前后、左右晃动板子，使细胞均匀分布。
6. 37°C、5% CO₂ 培养过夜。
7. 次日转染前确认细胞状态，目标约 **60–70% confluence**。

---

## 2. Day 1：每孔转染条件

固定为：

| 成分 | 每孔 |
|---|---:|
| PE2 plasmid | **375 ng** |
| pU6 / pegRNA plasmid | **125 ng** |
| 总 DNA | **500 ng** |
| GoldenTran-DM | **1.00 μL** |
| DNA 稀释液 | **10 μL** |
| GoldenTran-DM 稀释液 | **10 μL** |
| 最终复合物 | **20 μL** |

### 已知 DNA 浓度

- PE2：**192.79 ng/μL**
- 原始 pU6：**53 ng/μL**
- 所有 pegRNA plasmid：**0.1 mg/mL = 100 ng/μL**

因此：

- PE2：375 ng → **1.95 μL/孔**
- pU6：125 ng → **2.36 μL/Control 孔**
- 任意 pegRNA plasmid：125 ng → **1.25 μL/孔**

---

# 3. 转染当天准备多少管

## 每块板

### A. 20 个 DNA dilution tubes

分别编号：

- FANCF-Control、FANCF-1、FANCF-2、FANCF-3、FANCF-4
- DNMT1-Control、DNMT1-1、DNMT1-2、DNMT1-3、DNMT1-4
- HEK3-Control、HEK3-1、HEK3-2、HEK3-3、HEK3-4
- EMX1-Control、EMX1-1、EMX1-2、EMX1-3、EMX1-4

### B. 20 个 GoldenTran recipient tubes

与上述 20 个 DNA tubes 一一对应编号。

### C. Master tubes

每块板另准备：

- 1 管 PE2 Master
- 1 管 Control-pU6 Add Mix

> R1 和 R2 独立配制，已形成的转染复合物不跨板共用。

---

# 4. 每块板配 PE2 Master

每个 DNA tube 需要通过 PE2 Master 获得：

- PE2 = 375 ng
- 体积 = 5.00 μL

按 **21 reactions** 配，为 20 个实际样本留 1 个 reaction 的移液余量。

### 每块板 PE2 Master

| 成分 | 用量 |
|---|---:|
| PE2 stock，192.79 ng/μL | **40.85 μL** |
| Opti-MEM | **64.15 μL** |
| 总体积 | **105.00 μL** |

轻柔混匀。

向该板的 **20 个 DNA tubes 各加入 5.00 μL**。

两块板 PE2 stock 总消耗约：

**81.70 μL**

对应 PE2 质量约 15.75 μg，低于现有 80.97 μg 库存。

---

# 5. 4 个 Control 怎么配

每块板有 4 个 Control。

每个 Control DNA tube 已有：

- PE2 Master：5.00 μL

再加入：

- 原始 pU6（53 ng/μL）：**2.36 μL**
- Opti-MEM：**2.64 μL**

最终：

| 成分 | 每个 Control tube |
|---|---:|
| PE2 Master | 5.00 μL |
| pU6 | 2.36 μL |
| Opti-MEM | 2.64 μL |
| **总量** | **10.00 μL** |

也可以每块板配 4.5× Control-pU6 Add Mix：

| 成分 | 4.5× |
|---|---:|
| pU6 | **10.62 μL** |
| Opti-MEM | **11.88 μL** |
| 总量 | **22.50 μL** |

再向 4 个 Control DNA tubes 各加入 5.00 μL。

---

# 6. 16 个 pegRNA 条件怎么配

所有 pegRNA plasmid 均为：

**100 ng/μL**

所以每一个 pegRNA DNA tube 都完全一致：

| 成分 | 每管 |
|---|---:|
| PE2 Master | **5.00 μL** |
| 对应 pegRNA plasmid | **1.25 μL** |
| Opti-MEM | **3.75 μL** |
| **总量** | **10.00 μL** |

对应：

- PE2 = 375 ng
- pegRNA plasmid = 125 ng
- 总 DNA = 500 ng

### 每块板需要加入的 16 种 pegRNA

- FANCF-1、FANCF-2、FANCF-3、FANCF-4
- DNMT1-1、DNMT1-2、DNMT1-3、DNMT1-4
- HEK3-1、HEK3-2、HEK3-3、HEK3-4
- EMX1-1、EMX1-2、EMX1-3、EMX1-4

每种：

- R1：1.25 μL
- R2：1.25 μL

每种 pegRNA plasmid 两板总共使用：

**2.50 μL = 250 ng**

---

# 7. GoldenTran-DM：严格按 1 μL/孔

现有 GoldenTran-DM 约 **45 μL**。

本轮：

- 40 个正式孔
- 每孔 1.00 μL
- 总理论用量：**40 μL**
- 剩余约 **5 μL**

由于库存正好只允许 40 μL 实际使用，不建议把 GoldenTran-DM 先配成一个需要额外体积余量的大 Master Mix。

最稳妥的方法是逐个 recipient tube 配制：

### 每个 GoldenTran recipient tube

- Opti-MEM：**9.00 μL**
- GoldenTran-DM：**1.00 μL**

合计：

**10.00 μL**

### 每块板

20 个 recipient tubes：

- Opti-MEM：180 μL
- GoldenTran-DM：20 μL

### 两块板

- Opti-MEM：360 μL
- GoldenTran-DM：**40 μL**

---

# 8. 形成 DNA–GoldenTran complex

严格遵循组内 SOP：

> **核酸加入转染试剂中。**

即：

**DNA dilution → GoldenTran-DM dilution**

建议按基因分 4 批，每批 5 管：

1. FANCF：5 管
2. DNMT1：5 管
3. HEK3：5 管
4. EMX1：5 管

### 每批操作

1. 确认 5 个 DNA tubes 均已配成 10 μL。
2. 对应 5 个 GoldenTran recipient tubes 均已含：
   - 9 μL Opti-MEM
   - 1 μL GoldenTran-DM
3. 将对应 DNA tube 中的 **10 μL DNA dilution 全部加入 GoldenTran recipient tube**。
4. 轻柔吹打混匀 2–3 次。
5. 最后一管混合完成后开始计时。
6. 室温静置 **10 min**。
7. 每管全部 **20 μL complex** 缓慢滴加到对应孔中。
8. 轻轻前后、左右晃动培养板。
9. 再开始下一基因批次。

---

# 9. 转染后培养

- 转染时保持正常完全培养基。
- 转染后约 24 h 观察细胞状态。
- 建议约 24 h 后统一更换为 **500 μL 新鲜完全培养基/孔**。
- 继续培养至转染后约 **72 h** 收样。

---

# 第二部分：收样、gDNA 提取和定量

## 10. 样本数

现在恢复为：

**40 个独立样本**

每孔始终保持独立。

---

## 11. 收细胞与 gDNA 提取

按既定 AA0902 培养细胞流程执行：

1. 吸去培养基。
2. PBS 轻柔洗 1 次。
3. 胰蛋白酶消化。
4. 完全培养基终止。
5. 整孔细胞转入对应编号 1.5 mL tube。
6. 12,000 rpm 离心 10 s，收细胞。
7. 200 μL 1× PBS 重悬洗涤。
8. 再离心 10 s。
9. 去上清，以 180 μL 1× PBS 重悬。
10. 加 20 μL Proteinase K。
11. 加 200 μL CB，立即充分混匀。
12. 70°C 10 min。
13. 冷却后加 100 μL 异丙醇。
14. 加入预平衡 AC column。
15. 12,000 rpm 60 s。
16. 500 μL IR，离心 30 s。
17. 600 μL WB，离心 30 s，重复一次。
18. 空柱离心 2 min。
19. 加 50 μL 65–70°C 预热 EB。
20. 室温 3–5 min，离心 1 min。
21. 洗脱液重新加回柱，室温 2 min，再离心 1 min。

---

## 12. gDNA 定量和留样

建议：

- 建立 **20 ng/μL gDNA working aliquot**
- PCR 每管使用 **5 μL = 100 ng gDNA**
- master gDNA 至少保留 50%
- -20°C 保存

---

# 第三部分：PCR

## 13. PCR 样本数

- FANCF：10
- DNMT1：10
- HEK3：10
- EMX1：10

正式 PCR：

**40 管**

另加 4 个 NTC：

**总计 44 reactions**

所有样本始终 **分开 PCR**。

---

## 14. 已订购 PCR 引物

继续使用已订购的 4 对、共 8 条完整 PCR primers。

### FANCF

F：
`ACACTCTTTCCCTACACGACGCTCTTCCGATCTATGGATGTGGCGCAGGTAG`

R：
`GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCTCGTATCATTTCGCGGATGTTCC`

### DNMT1

F：
`ACACTCTTTCCCTACACGACGCTCTTCCGATCTCACATGTGAACGGACAGATTGAC`

R：
`GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCTTGTTACTCGCCTGTCAAGTGG`

### HEK3

F：
`ACACTCTTTCCCTACACGACGCTCTTCCGATCTCGCCCATGCAATTAGTCTATTTCTG`

R：
`GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCTACCAGGAGCTGCACATACTAGCC`

### EMX1

F：
`ACACTCTTTCCCTACACGACGCTCTTCCGATCTGCCTCCTGAGTTTCTCATCTGTG`

R：
`GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCTTGCCCACCCTAGTCATTGGAG`

---

## 15. PCR 体系：50 μL

每个正式 reaction：

| 成分 | 每管 |
|---|---:|
| 2× SparkHiFi Max Master Mix | **25 μL** |
| Forward primer，10 μM | **2 μL** |
| Reverse primer，10 μM | **2 μL** |
| gDNA，20 ng/μL | **5 μL** |
| ddH₂O | **16 μL** |
| **总计** | **50 μL** |

---

# 16. PCR Master Mix：四个基因各配一管

每个基因：

- 10 个正式样本
- 1 个 NTC
- 实际 11 reactions

按 **12 reactions** 配：

| 成分 | 12× |
|---|---:|
| 2× SparkHiFi | **300 μL** |
| 对应 Forward primer，10 μM | **24 μL** |
| 对应 Reverse primer，10 μM | **24 μL** |
| ddH₂O | **192 μL** |
| **总量** | **540 μL** |

每个正式 PCR tube：

- 45 μL Master
- + 5 μL gDNA

NTC：

- 45 μL Master
- + 5 μL nuclease-free water

---

## 17. PCR reagent 库存

4 个 gene Master 总消耗：

**1.20 mL 2× SparkHiFi**

现有：

**2.00 mL**

完成本轮后理论剩余：

**约 0.80 mL**

---

## 18. PCR 程序

| Step | Temperature | Time | Cycles |
|---|---:|---:|---:|
| Initial denaturation | 95°C | 3 min | 1 |
| Denaturation | 95°C | 15 s | 30 |
| Annealing | **56°C** | 15 s | 30 |
| Extension | 72°C | 15 s | 30 |
| Final extension | 72°C | 5 min | 1 |
| Hold | 4°C | ∞ | — |

---

# 第四部分：电泳 QC

## 19. 所有 PCR 都跑胶

- 2% agarose
- 1× TAE
- 100 bp ladder
- 每个 PCR product：5 μL
- 120 V
- 约 20–25 min

预计：

| Gene | PCR product |
|---|---:|
| FANCF | ~287 bp |
| DNMT1 | ~270 bp |
| HEK3 | ~272 bp |
| EMX1 | ~286 bp |

目标：

**约 270–290 bp 的单一清晰主带**

---

# 第五部分：Sanger + NGS 并行

## 20. PCR 后分流

```text
50 μL PCR
↓
5 μL 电泳 QC
↓
剩余约 45 μL
↓
PCR purification
↓
定量
├── Sanger aliquot
├── NGS pooling aliquot
└── Backup aliquot
```

---

# 第六部分：Sanger 一代测序

现在 FANCF-2 恢复，因此：

- FANCF：10
- DNMT1：10
- HEK3：10
- EMX1：10

总计：

**40 个独立 Sanger samples**

全部分开送，不混样。

---

# 第七部分：NGS 二代测序

PCR、QC、纯化、定量完成后再混样。

最终形成 **10 个 NGS pools**：

### R1

- R1_Control：FANCF + DNMT1 + HEK3 + EMX1
- R1_RNA1：FANCF-1 + DNMT1-1 + HEK3-1 + EMX1-1
- R1_RNA2：**FANCF-2 + DNMT1-2 + HEK3-2 + EMX1-2**
- R1_RNA3：FANCF-3 + DNMT1-3 + HEK3-3 + EMX1-3
- R1_RNA4：FANCF-4 + DNMT1-4 + HEK3-4 + EMX1-4

### R2

同理：

- R2_Control
- R2_RNA1
- R2_RNA2
- R2_RNA3
- R2_RNA4

现在所有 10 个 pool 都完整包含 **4 个基因**。

推荐等摩尔 pooling。

---

# 第八部分：关键库存核算

## GoldenTran-DM

- 40 孔 × 1 μL = **40 μL**
- 当前约 45 μL
- 预计剩余约 **5 μL**

## PE2

- 40 孔 × 375 ng = **15 μg**
- 当前 80.97 μg
- 充分

## pU6

- 8 个 Control × 125 ng = **1.0 μg**
- 当前 23.85 μg
- 充分

## 16 种 pegRNA plasmid

每种两板总共使用：

**250 ng**

16 种总消耗：

**4.0 μg**

## SparkHiFi 2× Mix

本轮预计消耗：

**1.20 mL**

现有 2.00 mL，预计剩余约：

**0.80 mL**

---

# 第九部分：最终 Checklist

## 转染

- [ ] 两块板均为完整 20 个正式样本
- [ ] FANCF-2 已恢复
- [ ] 每孔 PE2 375 ng
- [ ] Control：pU6 125 ng
- [ ] pegRNA：100 ng/μL，每孔 1.25 μL
- [ ] GoldenTran-DM：1.00 μL/孔
- [ ] 40 个 recipient tubes 各自 9 μL Opti-MEM + 1 μL GoldenTran-DM
- [ ] **10 μL DNA dilution 加入 10 μL GoldenTran dilution**
- [ ] 室温复合 10 min
- [ ] 每孔加入全部 20 μL complex

## gDNA

- [ ] 40 个样本独立提取
- [ ] 定量
- [ ] master gDNA -20°C 留存
- [ ] PCR working aliquot 建议统一到 20 ng/μL

## PCR

- [ ] 40 个正式 PCR 全部分开
- [ ] 4 个 NTC
- [ ] 每管 50 μL
- [ ] 每管 100 ng gDNA
- [ ] 预计条带 270–290 bp

## Sanger

- [ ] **40 个样本单独送**
- [ ] 不混样

## NGS

- [ ] PCR、QC、纯化、定量后再混
- [ ] 2 replicates × 5 groups = **10 pools**
- [ ] 每个 pool 都包含完整 **4 个基因**
- [ ] 优先等摩尔混样
- [ ] Group 由独立 library/index 区分
- [ ] Gene 由 amplicon sequence 区分
