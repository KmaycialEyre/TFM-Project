# 评价单位约束（第三层 S04 正式）

日期：2026-09-23。Agent C 收束。评价单位听 B。`construct_id` 听 A。  
decision：提案 / 未验证。  
评分器**不自行修补标签或组键**。模型输入等价类只解释分辨力，**不减少实际候选**。不定稿 S05 任务卡，不做 S06 资格表。

---

## 1. 五类单位（不得混用）

| 单位 | 一条记录是什么 | 权威 | 本步真实行提醒 | 禁止 |
|---|---|---|---|---|
| `observation_id` | 一次测量中某设计、某终点、某处理版本的观测 | A | D16 R1 `peg_2` 的 counts 是一次观测；R2/R3 是另两次；backsub 是同一测量的 `requant_copy` | 把三重复行数当三个候选；把 backsub 当新实验 |
| `candidate_id` | 决策组内独特实际设计 | B 第三层 | `peg_0` 与 `peg_2` 是不同 PBS/RTT；Feat8 不同 `No.` 若 WT74/几何相同则可能是同输入、不同测量 | 按张量去重删候选；把 Easy-Prime 四组件行当四个候选 |
| `decision_unit_id` | 目标产物 × 实际构建 × 完整背景 × 测量合同 | B 第三层（构建键用 A 的 `construct_id`） | TP53 提案需固定变异+相同 WT/产物 sensor+A549+D16+未加 Nutlin+计数合同。Diverse 保守全窗 **0** 个多候选组 | 按 `Name`/`group` 组池；同编辑不同 reporter 直接 top-k |
| `construct_id` | 被编辑靶标构建，**不含** B1 可变 PBS/RTT | A | TP53 = `(WT_sensor, CorrectEdit_sensor)`；Diverse = 完整 99 nt 窗口对 | 把 PBS/RTT 打进 construct |
| 位点 `target_locus_id` | 可核实生物学位点 | A | TP53 `chr17:7578406` 是参考坐标；TRIP sheet12 `chr3:5775523` 是整合坐标。Feat8 WT74 **不是**基因组位点 | 空位点聚成一个全球位点；sensor 来源坐标冒充整合 |
| `source_family_id` | 独立原始实验来源族 | A | DeepPrime ClinVar 与 PRIDICT2 Diverse 是不同来源族，但 ClinVar 被 Model B 监督复用 | 四个审计研究族写成全领域；复用当新独立来源 |

`measurement_id`：混池测序样本一次测量可含多个设计。粒度从来源合同声明，不靠行号。

---

## 2. 对计划指标的硬约束

### 2.1 同名编辑不同 reporter：不能按名称 top-k

`deletion_0` 两个 barcode 两个 99 nt 窗。Diverse 各背景 `n_groups_ge2=0`（独立观察）。在第一层证明侧翼可忽略之前，**B1 选择指标在该保守窗口上无定义**。随机闭式同样无定义。不得为规模放宽对象。`BLK.DIVERSE.B1.FULLWIN`。

### 2.2 相同设计多细胞/时间：独立单位 ≠ 表行数

sheet 7 同行 K562/HEK/HepG2 的 reporter 与内源是**背景不同的观测**，不是六个候选。TP53 sensor 表 D3/D7 是时间点。MinsePIE HAP1 vs MLH1 缺失是修复背景。独立单位按生物重复/供体/条件合同计数，不按行数。

### 2.3 零读深 / 未检出 / 失败分列

见 `status_dictionary.md`。D16 R1 `peg_0` aligned=0 且 backsub WT%=100：**不是**实测零（`BLK.TP53.ZERO`）。unfiltered R1 零对齐独立观察 6386；backsub/设计子集 5934。Feat8 效率 0 另为 `AMB.DP.ZERO`。  
「至少两个重复各 ≥100」留下 12445 种 guide 是**敏感性规则观察**，必须记账若被采用；不是已验收筛选分母，也不是作者所有图的通用门槛。

### 2.4 百分数筛选后不自动共同 MAE

单位与取值域分开。下列量即使都像「百分比」也不得进入同一 MAE 面板：

- D16 `corr_perc`（`EC.TP53.D16.unfiltered_counts.v0`）
- Feat8 `Measured_PE_efficiency`（`EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0`）
- MinsePIE `percIns`（`EC.MINSEPIE.RESULTS.percIns.v0`）
- Diverse `HEKaverageedited`（`EC.PRIDICT2.DIVERSE.library_precise_edit.v0`）
- sheet 7 内源 `edited_percentage`
- OptiPrime `100*c6(t)`
- PEGG_score / 预测列 / 百分位

输出归一化不能解决分母错配。

### 2.5 位置缺失不得借轨道

ePRIDICT/PrimeNet 无实际受编辑位置 → `missing_input`。sheet12 行可作**候选位置证据**，LUT 未认证（`BLK.TRIP.LUT`）。同位点候选全并列应如实评价，不能靠虚构位置制造差异。

### 2.6 已筛选文库记录选择偏差

DeepPrime/PRIDICT2 训练与发布表已经作者筛选；TP53 ≥100 规则改变分母；Easy-Prime `topX` 已截取；MinsePIE 公开 percIns 含缩放与过滤。评价限定已测池。禁止先按隐藏效率删低活性再宣称前瞻选择。

---

## 3. 输入等价类 vs 候选计数

Feat8 Small 例：`No_test=1506` 与 `No_train=11` 共享 WT74/几何，y 不同。模型可能给出**相同张量、相同分数**。评价仍保留两条候选/观测身份。等价类用于解释「模型无法分辨」，**不得**用来删行、缩小组或报更高覆盖。

DeepPrime 生成器枚举的多条 PBS/RTT 是新设计，不是原 B1 请求成功。

---

## 4. 终点合同对评分的约束（提案挂任务，非正式资格）

| 观测类 | 提案可挂 | 评分器禁止 |
|---|---|---|
| TP53 D16 计数（非零深度） | 选择/比例任务的**候选**标签，合同已提案 | 用 PEGG_score 或 Nutlin 筛选冒充；把已核回方向写成任务已成立 |
| Diverse 保守全窗 | B2 单候选预测（若终点识别）；**非**该窗 B1 | 按 Name 组 top-k |
| MinsePIE percIns | 仅 `S01.ST.INS` | 改名为 B2；与绝对率共同 MAE |
| sheet 7 配对 | B5 分层/配对误差 | 写成尺度已统一 |
| sheet 12 PE 列 | 位置/染色质专项待 LUT | 与 BE/Cas9 列混成 PE 真值 |
| Feat8 Test 列 | R0 工程身份（须标 `engineering_identity_only`） | 独立科学测试；PRIDICT2 共同未见 |
| 预测列 | 历史重放 | 填补缺失测量 |

覆盖根因与运行六状态按第二层指南分列；运行失败不填成零效率。主分析默认必需预测完整，不得用成功行重写候选池。
