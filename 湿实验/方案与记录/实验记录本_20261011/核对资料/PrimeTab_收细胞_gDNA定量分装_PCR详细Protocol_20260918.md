# PrimeTab HeLa：收细胞 → gDNA 提取 → 定量与分装 → PCR 详细 Protocol

**版本：2026-09-18｜40 个正式样本｜R1、R2 两次生物学重复**

---

## 0. 总体安排

### 样本规模
- R1：20 个样本
- R2：20 个样本
- 总计：**40 个样本**

每块板均为：
- FANCF：Control、1、2、3、4
- DNMT1：Control、1、2、3、4
- HEK3：Control、1、2、3、4
- EMX1：Control、1、2、3、4

### 设备
- 金属浴：32 孔
- 离心机：24 孔
- PCR 仪：48 孔

### 推荐批次
gDNA 提取按“整块板”为一个 batch：
- Batch 1：R1，20 个样本
- Batch 2：R2，20 个样本

这样每批 20 个样本可一次进入 32 孔金属浴，也可一次进入 24 孔离心机。

PCR：
- 40 个正式 PCR
- 4 个 NTC
- 共 44 管

可一次放入 48 孔 PCR 仪完成。

---

# 第一部分：实验前准备

## 1. 试剂和耗材检查

使用 **SPARKeasy Blood/Tissue/Cell DNA Kit（AA0902）**。

开始前确认：
- Proteinase K 已解冻；
- WB 已按说明书加入无水乙醇；
- EB 准备好；
- 异丙醇准备好；
- 1× PBS 足量；
- 40 根 AC column；
- 40 个 collection tube；
- 40 个收细胞用 1.5 mL tube；
- 40 个 gDNA master tube；
- 40 个 PCR working tube；
- 金属浴提前设置为 **70°C**；
- EB 另行预热至 **65–70°C**。

## 2. 样本命名

统一使用：

`Replicate_Gene_Group`

例如：
- R1_FANCF_Control
- R1_FANCF_1
- R1_FANCF_2
- ...
- R2_EMX1_4

建议在收细胞前一次性把：
1. cell tube
2. gDNA master tube
3. PCR working tube

全部预先编号。

---

# 第二部分：收细胞

## 3. 推荐处理顺序

先处理 R1 20 个孔，再处理 R2 20 个孔。

如果希望两块板收样时间尽量接近，可先把两块板都收成 cell pellet，再按 R1 → R2 进行提取；等待提取的 pellet 暂置冰上并尽快处理。

## 4. 每孔收细胞

### 4.1 去培养基
吸去培养基，避免枪头碰到细胞层。

### 4.2 PBS 清洗
每孔加入：
- **500 μL 1× PBS**

轻轻晃动后完全吸去。

### 4.3 胰酶消化
每孔加入：
- **100 μL 胰蛋白酶**

37°C 约 **1–3 min**。

观察到细胞变圆、轻敲后明显脱落即可。

### 4.4 终止并收集
每孔加入：
- **400 μL 完全培养基**

轻柔吹打数次，使细胞充分悬浮。

将约 500 μL cell suspension 全部转入对应编号 1.5 mL tube。

若孔底仍有明显残留细胞，可用少量 PBS 冲洗后并入同一管。

---

# 第三部分：gDNA 提取

## 5. 每批固定处理 20 个样本

建议始终保持固定 tube order：

1–5 FANCF  
6–10 DNMT1  
11–15 HEK3  
16–20 EMX1

整个提取过程不要改变顺序。

---

## 6. 收集细胞 pellet

20 管对称放入 24 孔离心机。

离心：
- **12,000 rpm（约 13,400 × g）**
- **10 s**
- 室温

离心后吸去上清。

保留：
- cell pellet
- 约 10–20 μL 残余液体

不要为追求完全吸干而碰散 pellet。

---

## 7. PBS 洗涤

每管加入：
- **200 μL 1× PBS**

充分但轻柔重悬。

再次：
- 12,000 rpm
- 10 s

完全吸去上清。

---

## 8. PBS 重悬

每管加入：
- **180 μL 1× PBS**

充分重悬，尽量看不到大块细胞团。

---

## 9. 加 Proteinase K

每管加入：
- **20 μL Proteinase K（20 mg/mL）**

轻柔混匀。

此时总体积约：
- 180 μL PBS
- 20 μL Proteinase K
- 合计 **200 μL**

---

## 10. 加 CB

每管加入：
- **200 μL CB**

加入后**立即充分混匀**。

建议逐管完成：
1. 加 CB；
2. 立即吹打或涡旋混匀；
3. 再处理下一管。

不要先给 20 管全部加完再回来混匀。

---

## 11. 70°C 裂解

20 管全部放入 70°C 金属浴。

条件：
- **70°C**
- **10 min**

32 孔金属浴可一次容纳本批 20 管。

最后一管放入后统一开始计时。

---

## 12. 冷却并加异丙醇

从金属浴取出，短暂冷却至接近室温。

每管加入：
- **100 μL 异丙醇**

立即充分混匀。

出现絮状沉淀属于正常现象。

**絮状物不要丢弃。**

---

## 13. AC column 预平衡

每个样本准备：
- 1 根 AC column
- 1 个 collection tube

每根 column 膜中央加入：
- **100 μL 平衡液**

离心：
- **12,000 rpm**
- **1 min**

弃废液，column 放回 collection tube。

20 根 column 可一次进入 24 孔离心机。

---

## 14. 上柱

将样本中的全部混合物，包括可能的絮状物，加入对应 AC column。

离心：
- **12,000 rpm**
- **60 s**

弃废液。

---

## 15. IR 去抑制物

每根 column 加：
- **500 μL IR**

离心：
- 12,000 rpm
- 30 s

弃废液。

---

## 16. WB 洗涤两次

第一次：
- 600 μL WB
- 12,000 rpm，30 s
- 弃废液

第二次：
- 600 μL WB
- 12,000 rpm，30 s
- 弃废液

确认 WB 已加入无水乙醇。

---

## 17. 空柱去残余乙醇

column 放回空 collection tube。

离心：
- **12,000 rpm**
- **2 min**

这一步不要省略，残留乙醇可能抑制后续 PCR。

---

## 18. gDNA 洗脱

### 18.1 EB 预热
EB 预热至：
- **65–70°C**

### 18.2 第一次洗脱
将 column 转移到对应编号的干净 gDNA master tube。

向膜中央加入：
- **50 μL 预热 EB**

室温静置：
- **3–5 min**

离心：
- 12,000 rpm
- 1 min

### 18.3 重复洗脱
把第一次得到的洗脱液重新加到同一 column 膜中央。

室温：
- **2 min**

再离心：
- 12,000 rpm
- 1 min

最终得到约：
- **50 μL gDNA**

---

# 第四部分：gDNA 定量

## 19. 定量前处理

每管：
1. 轻柔吹打混匀 3–5 次；
2. 短暂瞬时离心；
3. 再测浓度。

不要剧烈 vortex 高分子 gDNA。

## 20. NanoDrop

Blank：
- 使用 **EB**

每个样本取：
- **1–2 μL**

记录：
- DNA concentration（ng/μL）
- A260/A280
- A260/A230

推荐记录表：

| Sample | Conc. ng/μL | A260/A280 | A260/A230 | PCR template volume |
|---|---:|---:|---:|---:|
| R1_FANCF_Control |  |  |  |  |
| ... |  |  |  |  |

---

# 第五部分：gDNA 分装

## 21. 每个样本至少分成两管

### A. Master gDNA
用途：
- 永久备份
- PCR 失败时重做
- 后续补测

保存：
- **-20°C**

尽量减少冻融。

### B. PCR working gDNA
专门用于本轮 PCR。

---

## 22. 推荐 working concentration：20 ng/μL

若原始浓度 `C > 20 ng/μL`，建议配：

- **20 μL**
- **20 ng/μL**

总 DNA：
- 400 ng

计算：

`Vstock = 400 / C`

`VEB = 20 - Vstock`

### 示例
若原始浓度：
- 80 ng/μL

则：
- Vstock = 400/80 = 5 μL
- EB = 15 μL

得到：
- 20 μL × 20 ng/μL

足够进行 4 次 PCR，每次 5 μL。

---

## 23. 若 gDNA 低于 20 ng/μL

不要强行统一。

直接保留原浓度。

PCR 时：

`Vtemplate = 100 / C`

其中：
- Vtemplate：μL
- C：ng/μL

例如：
- C = 12.5 ng/μL
- Vtemplate = 8 μL

PCR 中相应减少水量。

---

# 第六部分：PCR 前准备

## 24. PCR 数量

正式样本：
- FANCF：10
- DNMT1：10
- HEK3：10
- EMX1：10

共：
- **40 个正式 PCR**

另加：
- FANCF NTC
- DNMT1 NTC
- HEK3 NTC
- EMX1 NTC

总计：
- **44 reactions**

48 孔 PCR 仪可一次完成。

---

## 25. 建议 PCR 管顺序

每个基因连续放 11 管。

### FANCF
1. R1-Control
2. R1-1
3. R1-2
4. R1-3
5. R1-4
6. R2-Control
7. R2-1
8. R2-2
9. R2-3
10. R2-4
11. FANCF-NTC

### DNMT1
12–22：同样顺序

### HEK3
23–33：同样顺序

### EMX1
34–44：同样顺序

剩余 4 个 PCR 孔空置。

---

# 第七部分：PCR 体系

## 26. 每个 50 μL reaction

使用：
**2× SparkHiFi Max Master Mix（with dye）**

若 gDNA working concentration 已统一为 20 ng/μL：

| Component | Volume |
|---|---:|
| 2× SparkHiFi Max Master Mix | **25 μL** |
| Forward primer，10 μM | **2 μL** |
| Reverse primer，10 μM | **2 μL** |
| gDNA，20 ng/μL | **5 μL** |
| ddH₂O | **16 μL** |
| **Total** | **50 μL** |

模板总量：
- **100 ng gDNA**

---

## 27. 每个基因配一个 12× Master Mix

每个基因：
- 10 个正式样本
- 1 个 NTC
- 实际 11 reactions

按 **12 reactions** 配，留约 1 reaction 操作余量。

Master Mix 中**不加 gDNA**。

### 每个 gene 的 12× Master Mix

| Component | Volume |
|---|---:|
| 2× SparkHiFi | **300 μL** |
| Forward primer，10 μM | **24 μL** |
| Reverse primer，10 μM | **24 μL** |
| ddH₂O | **192 μL** |
| **Total** | **540 μL** |

轻柔混匀并短暂离心。

---

## 28. 分装

每个基因的 11 个 PCR tubes：

每管加入：
- **45 μL Master Mix**

### 正式样本
再加入：
- **5 μL gDNA（20 ng/μL）**

总量：
- 50 μL

### NTC
加入：
- **5 μL nuclease-free water**

总量：
- 50 μL

---

## 29. 如果某些 gDNA 未统一到 20 ng/μL

这类样本单独配置。

计算：
`Vtemplate = 100/C`

体系：
- 25 μL 2× Mix
- 2 μL Forward
- 2 μL Reverse
- Vtemplate μL gDNA
- `(21 - Vtemplate)` μL water

总量：
- 50 μL

---

# 第八部分：PCR 程序

## 30. 建议程序

| Step | Temperature | Time | Cycles |
|---|---:|---:|---:|
| Initial denaturation | **95°C** | **3 min** | 1 |
| Denaturation | **95°C** | **15 s** | 30 |
| Annealing | **56°C** | **15 s** | 30 |
| Extension | **72°C** | **15 s** | 30 |
| Final extension | **72°C** | **5 min** | 1 |
| Hold | 4°C | ∞ | — |

44 管一次进入 48 孔 PCR 仪完成。

---

# 第九部分：PCR 后立即处理

PCR 完成后：

1. 取出 PCR tubes；
2. 短暂瞬时离心；
3. 每管主体产物保留；
4. 每管后续取约 **5 μL** 做 2% agarose QC；
5. 剩余约 **45 μL** 用于 PCR purification；
6. purification 后再分：
   - Sanger aliquot
   - NGS pooling aliquot
   - backup aliquot

---

# 第十部分：推荐的一天工作顺序

## Batch 1：R1
1. 收 20 个孔细胞
2. 20 管同时离心
3. 20 管同时 70°C 金属浴
4. 20 根 column 同时洗涤、空甩、洗脱
5. 20 个 gDNA 定量
6. 建立 20 个 PCR working aliquot

## Batch 2：R2
完整重复 R1。

## PCR
40 个 gDNA 均准备完成后：

1. 配 FANCF 12× Master
2. 配 DNMT1 12× Master
3. 配 HEK3 12× Master
4. 配 EMX1 12× Master
5. 分装 44 tubes
6. 加 gDNA / NTC water
7. 44 管一次放入 48 孔 PCR 仪
8. 运行 PCR

---

# 第十一部分：最重要的原则

1. **gDNA 提取按 R1 20 个、R2 20 个两批做。**
2. **每批 20 个样本正好适配 24 孔离心机和 32 孔金属浴。**
3. **gDNA 一定先定量、再分 PCR working aliquot。**
4. **master gDNA 必须留存，PCR 失败不重新转染。**
5. **优先把可稀释样本统一为 20 ng/μL。**
6. **40 个正式 PCR + 4 个 NTC = 44 管，一次跑完。**
7. **PCR 和 Sanger 均分开；只有 PCR、QC、纯化和定量后，NGS 才进行四基因 pooling。**
