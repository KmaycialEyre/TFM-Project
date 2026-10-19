# PrimeTab HeLa：明日实验 Protocol  
## gDNA 分装 → PCR → 电泳 QC → PCR 产物纯化 → 测序送样准备

**适用日期：2026-09-20**  
**样本：40 个正式 gDNA；2 个生物学重复；4 genes × 5 groups × 2 repeats**  
**设备：24 孔离心机；48 孔 PCR 仪**  
**PCR 试剂：2× SparkHiFi Max Master Mix (with dye), AF0802**

---

# 0. 明天的目标

明天结束时应得到：

1. **40 管保留完好的 master gDNA**
2. **40 管 PCR working gDNA**
3. **40 个正式 PCR 产物**
4. **4 个 NTC**
5. **4 个风险样本备用 PCR**
6. 所有 PCR 完成琼脂糖凝胶 QC
7. 合格的正式 PCR 产物完成 PCR clean-up
8. 得到：
   - 40 个独立、可用于 Sanger 的 purified amplicons
   - 40 个独立、可用于 NGS pooling 的 purified amplicons
   - 10 个 NGS pool 的混样来源
   - 单样本 PCR/gDNA backup

**48 孔 PCR 仪正好全部利用：40 正式 + 4 NTC + 4 风险样本备份 = 48 reactions。**

---

# 1. 开始前：先整理 40 个 gDNA

## 1.1 不重新统一到 20 ng/μL

本批 gDNA 最终浓度约 29–131 ng/μL，全部足以直接投入 PCR。

本次采用：

> **每个正式 PCR 固定投入名义 100 ng gDNA。**

这样避免把 40 个样本全部再次稀释，减少额外移液误差。

唯一例外：

- **FC-1 = 131.017 ng/μL**
- 直接取 100 ng 只需 0.76 μL，体积太小
- 因此先做 **1:2 working dilution**：
  - 5 μL FC-1 原液
  - 5 μL EB
  - 得到约 65.51 ng/μL
  - PCR 取 1.53 μL

---

# 2. gDNA 分装

## 2.1 每个样本先重新混匀

鉴于昨天 NanoDrop 已经证明“混匀不足”会造成明显异常读数：

每管在打开前：

1. 室温短暂解冻（若已冻存）。
2. 轻柔吹打混匀 **8–10 次**。
3. 避免产生大量气泡。
4. quick spin 数秒，把液体收到底部。

不要直接从静置后的上层取样。

## 2.2 分成 Master 与 Working 两部分

每个样本建议：

- **Master gDNA：保留主体，-20°C**
- **PCR working aliquot：取 10 μL 到新编号管**

10 μL working aliquot 对本批所有样本均足够：
- 正式 PCR 一次
- 必要时重做
- 风险样本备用反应

Master tube 完成分装后立刻放回 -20°C，明天 PCR 只操作 working tubes。

---

# 3. 四个风险样本额外准备 1:4 工作液

建议把 PCR 仪剩余 4 个孔全部用于风险样本备用反应。

选择：

- DNMT1：**D4-1**（曾洒到打印纸后回收）
- FANCF：**FC-2**（A260/A230≈1.01）
- EMX1：**E1-1**（浓度最低，且 A260/A230≈1.23）
- HEK3：**H1-2**（A260/A280≈3.12、A260/A230≈0.79）

每个风险样本配一个 **1:4 dilution**：

- 2 μL gDNA working aliquot
- 6 μL EB
- 总计 8 μL

此 1:4 工作液仅用于备用 PCR。

备用 PCR 只投入 **50 ng gDNA**，用于降低模板/潜在抑制物的总投入量；1:4 稀释本身主要是为了让移液体积更可靠。

---

# 4. 正式 PCR 加样表

每个正式 PCR 固定组分：

- 25 μL 2× SparkHiFi
- 2 μL Forward primer (10 μM)
- 2 μL Reverse primer (10 μM)
- gDNA：按下表
- ddH₂O：按下表
- 总体积 50 μL

其中固定部分共 **29 μL**，所以：

> `水 + gDNA = 21 μL`

| Gene | 样本 | 原液浓度 (ng/μL) | PCR使用浓度 (ng/μL) | 100 ng模板体积 (μL) | 水 (μL) | 备注 |
|---|---|---:|---:|---:|---:|---|
| DNMT1 | DC-1 | 56.891 | 56.891 | 1.76 | 19.24 |  |
| DNMT1 | D1-1 | 56.913 | 56.913 | 1.76 | 19.24 |  |
| DNMT1 | D2-1 | 66.170 | 66.170 | 1.51 | 19.49 |  |
| DNMT1 | D3-1 | 46.728 | 46.728 | 2.14 | 18.86 |  |
| DNMT1 | D4-1 | 45.941 | 45.941 | 2.18 | 18.82 |  |
| FANCF | FC-1 | 131.017 | 65.508 | 1.53 | 19.47 | 先取 5 μL 原液 + 5 μL EB 配成 1:2 工作液；按该工作液加样 |
| FANCF | F1-1 | 56.081 | 56.081 | 1.78 | 19.22 |  |
| FANCF | F2-1 | 37.679 | 37.679 | 2.65 | 18.35 |  |
| FANCF | F3-1 | 32.484 | 32.484 | 3.08 | 17.92 |  |
| FANCF | F4-1 | 32.994 | 32.994 | 3.03 | 17.97 |  |
| EMX1 | EC-1 | 58.570 | 58.570 | 1.71 | 19.29 |  |
| EMX1 | E1-1 | 28.953 | 28.953 | 3.45 | 17.55 |  |
| EMX1 | E2-1 | 54.361 | 54.361 | 1.84 | 19.16 |  |
| EMX1 | E3-1 | 54.913 | 54.913 | 1.82 | 19.18 |  |
| EMX1 | E4-1 | 52.836 | 52.836 | 1.89 | 19.11 |  |
| HEK3 | HC-1 | 35.847 | 35.847 | 2.79 | 18.21 |  |
| HEK3 | H1-1 | 55.088 | 55.088 | 1.82 | 19.18 |  |
| HEK3 | H2-1 | 61.638 | 61.638 | 1.62 | 19.38 |  |
| HEK3 | H3-1 | 60.100 | 60.100 | 1.66 | 19.34 |  |
| HEK3 | H4-1 | 51.258 | 51.258 | 1.95 | 19.05 |  |
| DNMT1 | DC-2 | 79.600 | 79.600 | 1.26 | 19.74 |  |
| DNMT1 | D1-2 | 62.610 | 62.610 | 1.60 | 19.40 |  |
| DNMT1 | D2-2 | 66.472 | 66.472 | 1.50 | 19.50 |  |
| DNMT1 | D3-2 | 57.862 | 57.862 | 1.73 | 19.27 |  |
| DNMT1 | D4-2 | 57.535 | 57.535 | 1.74 | 19.26 |  |
| FANCF | FC-2 | 54.624 | 54.624 | 1.83 | 19.17 |  |
| FANCF | F1-2 | 47.225 | 47.225 | 2.12 | 18.88 |  |
| FANCF | F2-2 | 61.277 | 61.277 | 1.63 | 19.37 |  |
| FANCF | F3-2 | 57.712 | 57.712 | 1.73 | 19.27 |  |
| FANCF | F4-2 | 64.396 | 64.396 | 1.55 | 19.45 |  |
| EMX1 | EC-2 | 67.501 | 67.501 | 1.48 | 19.52 |  |
| EMX1 | E1-2 | 66.915 | 66.915 | 1.49 | 19.51 |  |
| EMX1 | E2-2 | 58.235 | 58.235 | 1.72 | 19.28 |  |
| EMX1 | E3-2 | 68.472 | 68.472 | 1.46 | 19.54 |  |
| EMX1 | E4-2 | 59.181 | 59.181 | 1.69 | 19.31 |  |
| HEK3 | HC-2 | 61.401 | 61.401 | 1.63 | 19.37 |  |
| HEK3 | H1-2 | 85.684 | 85.684 | 1.17 | 19.83 |  |
| HEK3 | H2-2 | 55.134 | 55.134 | 1.81 | 19.19 |  |
| HEK3 | H3-2 | 53.745 | 53.745 | 1.86 | 19.14 |  |
| HEK3 | H4-2 | 56.566 | 56.566 | 1.77 | 19.23 |  |

> 表中体积按 NanoDrop 原始记录计算。实际移液时可按移液器能力保留到 0.1–0.01 μL；不要为了“凑整数”大幅改变模板量。

---

# 5. 4 个备用 PCR

四个备用反应均使用风险样本的 **1:4 工作液**，投入 50 ng gDNA。

| Gene | 备份样本 | 1:4工作液浓度 (ng/μL) | 50 ng模板体积 (μL) | 水 (μL) | 原因 |
|---|---|---:|---:|---:|---|
| DNMT1 | D4-1-50ng | 11.485 | 4.35 | 16.65 | 样本曾洒到打印纸后回收 |
| EMX1 | E1-1-50ng | 7.238 | 6.91 | 14.09 | 本批最低浓度且 A260/A230≈1.23 |
| FANCF | FC-2-50ng | 13.656 | 3.66 | 17.34 | A260/A230≈1.01 |
| HEK3 | H1-2-50ng | 21.421 | 2.33 | 18.67 | A260/A280≈3.12、A260/A230≈0.79，光谱异常 |

每个备用反应同样为：

- 25 μL 2× SparkHiFi
- 2 μL 对应 Forward
- 2 μL 对应 Reverse
- 上表所列 1:4 gDNA working solution
- ddH₂O 补足至 50 μL

---

# 6. PCR Master Mix：按基因配 13× Core Master

因为每个基因恰好有：

- 10 个正式样本
- 1 个 NTC
- 1 个风险样本备份

= **12 个实际 PCR**

为了避免 Master Mix 分装损耗，按 **13 reactions** 配制。

**Core Master 中不加入水和 gDNA。**

## 每个基因的 13× Core Master

| 成分 | 13× |
|---|---:|
| 2× SparkHiFi Max Master Mix | **325 μL** |
| 对应 Forward primer, 10 μM | **26 μL** |
| 对应 Reverse primer, 10 μM | **26 μL** |
| **合计** | **377 μL** |

分别配：

1. FANCF Core Master
2. DNMT1 Core Master
3. HEK3 Core Master
4. EMX1 Core Master

每个 PCR tube 先分：

> **29 μL 对应 Gene Core Master**

再分别加入“水 + gDNA”。

### SparkHiFi 总消耗

4 × 325 μL = **1.30 mL**

现有 2.00 mL，预计实验后仍剩约：

**0.70 mL**

足够后续个别样本重 PCR。

---

# 7. PCR 管布局：48 孔一次跑完

建议每个 gene 连续放 12 管。

## DNMT1：12 管

1. DC-1  
2. D1-1  
3. D2-1  
4. D3-1  
5. D4-1  
6. DC-2  
7. D1-2  
8. D2-2  
9. D3-2  
10. D4-2  
11. DNMT1-NTC  
12. D4-1-50ng backup  

## FANCF：12 管

13. FC-1  
14. F1-1  
15. F2-1  
16. F3-1  
17. F4-1  
18. FC-2  
19. F1-2  
20. F2-2  
21. F3-2  
22. F4-2  
23. FANCF-NTC  
24. FC-2-50ng backup  

## EMX1：12 管

25. EC-1  
26. E1-1  
27. E2-1  
28. E3-1  
29. E4-1  
30. EC-2  
31. E1-2  
32. E2-2  
33. E3-2  
34. E4-2  
35. EMX1-NTC  
36. E1-1-50ng backup  

## HEK3：12 管

37. HC-1  
38. H1-1  
39. H2-1  
40. H3-1  
41. H4-1  
42. HC-2  
43. H1-2  
44. H2-2  
45. H3-2  
46. H4-2  
47. HEK3-NTC  
48. H1-2-50ng backup  

---

# 8. PCR 配液实际操作顺序

## 8.1 冰上准备

1. 2× SparkHiFi 解冻后充分混匀。
2. 10 μM primers 解冻、混匀、quick spin。
3. ddH₂O 准备好。
4. 48 根 PCR tubes/plate 按上面顺序提前编号。
5. gDNA working tubes 按顺序排好。

## 8.2 先配 4 管 Gene Core Master

按第 6 节配好后：

- 轻柔吹打充分混匀
- quick spin
- 放冰上

## 8.3 分装 Core Master

每个对应 PCR tube：

> **29 μL Gene Core Master**

## 8.4 加水

按照正式 PCR 表逐管加入相应 ddH₂O。

NTC：

> 加 **21 μL nuclease-free water**

风险 backup：

按第 5 节表格加入相应水量。

## 8.5 最后加入模板

正式样本：

按第 4 节表格加入 gDNA。

风险 backup：

加入 1:4 工作液。

NTC：

**不加 DNA。**

模板全部加完后：

1. 轻轻吹打混匀或短暂低速混匀。
2. quick spin。
3. 立即放入 PCR 仪。

---

# 9. PCR 程序

采用：

| Step | Temperature | Time | Cycles |
|---|---:|---:|---:|
| Initial denaturation | **95°C** | **3 min** | 1 |
| Denaturation | **95°C** | **15 s** | 30 |
| Annealing | **56°C** | **15 s** | 30 |
| Extension | **72°C** | **15 s** | 30 |
| Final extension | **72°C** | **5 min** | 1 |
| Hold | 4°C | ∞ | — |

当前 primers 带 5′ universal tails；首轮退火温度仍依据 3′ gene-specific 区域，而不把 5′ 非配对序列计入 Tm。

---

# 10. PCR 结束后

1. 取出全部 48 管。
2. quick spin。
3. **不要立即把全部 PCR 产物用于电泳。**
4. 每个正式样本只取 **5 μL** 做 QC。
5. NTC 与 4 个 backup 同样取 5 μL。
6. 剩余 PCR product 暂置 4°C（当天处理）或冰上。

---

# 11. 琼脂糖凝胶电泳

## 11.1 胶浓度

使用：

> **2% agarose gel**

因为目标 PCR 产物约 **270–290 bp**。

## 11.2 上样

SparkHiFi Mix 已含 loading dye，因此 PCR 产物可以直接上胶。

每 lane：

- PCR product：**5 μL**
- 100 bp DNA ladder：按实验室常规

目标 band：

- FANCF：约 287 bp
- DNMT1：约 270 bp
- HEK3：约 272 bp
- EMX1：约 286 bp

## 11.3 排胶建议

每个 gene 有 12 个 PCR reactions：

- 10 正式样本
- 1 NTC
- 1 backup

再加 1 个 ladder：

> **13 lanes / gene**

如果胶梳 ≥13 孔，建议 **一个 gene 一块胶**，最不容易弄错样本。

## 11.4 电泳条件

建议：

- 1× TAE
- 2% agarose
- **120 V**
- **20–25 min**

---

# 12. PCR 是否合格的判断

## A. 直接进入纯化

正式样本出现：

- 单一清晰主带
- 大小约 270–290 bp
- 无明显强非特异条带
- 无明显强 primer dimer

→ 合格。

## B. 正式样本不佳但 50 ng backup 良好

对四个风险样本：

> 优先使用表现更干净的那一个反应进入后续纯化。

标准 100 ng 反应不必强行保留为测序样本。

## C. 多条明显强带

不要直接送 Sanger/NGS，也不要默认把整管 PCR 产物做普通 clean-up。

优先：

1. 保留 gDNA；
2. 重做 PCR / 调整退火温度；
3. 必要时才考虑胶回收正确条带。

## D. NTC 有明显目标大小条带

对应 gene 本批 PCR 需要警惕污染。

不要直接把该 gene 的结果送 NGS。

---


# 13. PCR 产物纯化：使用 SPARKeasy Gel/PCR Purification Kit（AE0101）

本次使用 **AE0101 胶回收/PCR 产物纯化试剂盒**。  
对于电泳显示为**单一、正确大小主带**的样本，直接做 PCR product purification；不要切胶。

该试剂盒可回收 **100 bp–20 kb** DNA，因此本项目约 **270–290 bp** 的 amplicon 完全在适用范围内。

## 13.1 纯化批次

最终只纯化每个正式样本中选定的 1 个 PCR 产物：

- 正式样本共 **40 个**
- 4 个 NTC：只做电泳 QC，**不纯化**
- 4 个风险样本 backup：先与对应正式反应比较电泳结果，只选择表现更好的那个进入纯化

因此最终最多仍是：

> **40 根 EC columns**

考虑离心机只有 24 孔，建议按：

- Batch A：R1 20 个样本
- Batch B：R2 20 个样本

两批完成。

---

## 13.2 开始纯化前

确认：

- WB 已经按说明书加入无水乙醇
- 平衡液无沉淀；如有沉淀，37°C 加热至澄清
- EB 预热到 **65–70°C**
- 每个样本准备：
  - 1 根 EC column
  - 1 个 collection tube
  - 1 个干净 1.5 mL 洗脱管

所有柱和洗脱管必须提前按真实 Sample ID 编号。

---

## 13.3 EC column 平衡

每根 EC column 膜中央加入：

> **100 μL 平衡液**

离心：

> **12,000 rpm（约 13,400 × g），1 min**

弃废液，将 column 放回 collection tube。

每批 20 根 column 可一次进入 24 孔离心机。

---

## 13.4 PCR product 与 DB 混合

每个正式 PCR：

- 原始 PCR：50 μL
- 电泳取走：5 μL
- 剩余约：**45 μL**

按说明书：

> PCR product : DB = **1 : 1**

所以每个样本加入：

> **45 μL PCR product + 45 μL DB**

总量约：

> **90 μL**

充分混匀。

若某个样本因额外取样导致剩余体积不是 45 μL，则按实际 PCR product 体积加入**等体积 DB**。

---

## 13.5 上柱结合

将 PCR product + DB 的全部混合物加入对应 EC column。

室温静置：

> **1 min**

然后离心：

> **12,000 rpm，30–60 s**

弃废液。

---

## 13.6 第一次 WB 洗涤

每根 column 加：

> **600 μL WB**

因为这些产物将直接用于 Sanger / NGS，采用说明书针对直接测序/盐敏感下游的增强洗涤方式：

> **加入 WB 后室温静置 3–5 min，再离心**

离心：

> **12,000 rpm，30 s**

弃废液。

---

## 13.7 第二次 WB 洗涤

再次加入：

> **600 μL WB**

同样建议：

> **静置 3–5 min**

然后：

> **12,000 rpm，30 s**

弃废液。

---

## 13.8 空柱去乙醇

将 EC column 放回空 collection tube。

离心：

> **12,000 rpm，2 min**

目的：

> 彻底去除残余 WB / ethanol。

这一步对后续 Sanger、NGS 很重要，不要省略。

---

## 13.9 洗脱 PCR amplicon

将 EC column 转移到对应编号的干净 1.5 mL tube。

推荐本项目使用：

> **40 μL 预热 EB**

原因：

- 说明书允许 30–50 μL；
- 40 μL 在回收率和最终浓度之间比较平衡；
- 后续还要同时分给 Sanger、NGS 和 backup。

操作：

1. 将 **40 μL、65–70°C 预热 EB** 加到膜中央。
2. 室温静置 **2–3 min**。
3. 12,000 rpm，1 min。
4. 为提高回收率，可将得到的洗脱液重新加回同一 column 膜中央。
5. 再次 12,000 rpm，1 min。

最终得到约：

> **40 μL purified PCR amplicon**

---

# 14. 纯化后的定量与分装

每个样本：

1. 轻柔混匀
2. quick spin
3. NanoDrop 取 1–2 μL
4. 记录：
   - Sample ID
   - concentration
   - A260/A280
   - total volume
   - gel QC 结果

## 14.1 分装原则

不要马上把整管全部送出去。

每个 purified amplicon 至少保留：

### A. Sanger aliquot
独立样本，不混。

### B. NGS source aliquot
仍保持单样本状态，等 40 个浓度全部出来后再按等摩尔量 pooling。

### C. Backup
至少保留一部分于：

> **-20°C**

---

# 15. NGS pooling

只有在：

- PCR 单带正确
- NTC 无目标带
- 纯化后浓度合格
- 40 个单样本都完成记录

之后再混。

10 个 pools 仍为：

- R1-Control
- R1-RNA1
- R1-RNA2
- R1-RNA3
- R1-RNA4
- R2-Control
- R2-RNA1
- R2-RNA2
- R2-RNA3
- R2-RNA4

每个 pool 混：

> FANCF + DNMT1 + EMX1 + HEK3

优先等摩尔 pooling。

