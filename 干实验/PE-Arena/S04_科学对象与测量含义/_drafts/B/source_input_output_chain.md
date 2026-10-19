# 来源—输入—输出证据链（S04 Agent B）

日期：2026-09-23。decision：提案 / 未验证。  
本文件回答：缓存/个人克隆里**哪些来源**为哪些变体提供**可消费事实**；这些事实恢复后**增加**了哪些合法任务；哪些终点仍不可识别因而**必须限定用途**。

不宣称原生复现。S03 keys-only ≠ `load_state_dict` ≠ 官方函数输出。个人克隆 = `personal_clone_inspected_not_frozen`。工程试跑 ≠ 正式母集。

---

## 1. 链的读法

| 层 | 本步可写 | 本步不可写 |
|---|---|---|
| 来源 | 文件/脚本/权重角色（S03 已冻结） | 把 ClinVar 写成 PRIDICT2 新监督 |
| 输入事实 | 模型实际读哪一列、哪一窗、哪一方向 | 用默认值补未知窗/方向/表观 |
| 输出量 | 头名称、变换顺序、不是什么量 | 把接口能跑写成终点合同已验收 |
| 任务 | 仅提案挂 `S01.ST.*` | S05 投影定稿、S06 资格 |

「恢复后增加」= 第一层把对象/终点隔离解除后，该变体**才可能**合法消费该事实。当前未解除则保持 `required_missing` 或任务阻断。

---

## 2. 来源族 → 模型输入事实 → 输出量

### 2.1 DeepPrime / Genet 缓存

| 来源 | 提供给模型的输入事实 | 模型输出量 | 恢复后可能增加 | 当前限定 |
|---|---|---|---|---|
| `genet_PrimeEditor.py` | 恰好 74 nt `target`；PBS RC 配对；`rtpbs=rtt+pbs`；`select_cols` 24 维；`mean_231124.csv` 列名；`exp(mean)-1` | `PE2max_score` 类连续分数 | 第一层交出 E1 通过的 74 nt 与 PBS/RTT 5-to-3 后，GuideRNA/FT **可以**对已有候选做 R0/潜在 B1–B3 | 无 74 nt 不得 hg38 补；Feat8 分母未冻 → 不得与 D16 共同 MAE |
| `dp_utils_data.py` | 训练侧 `PBSlen`/`Tm2new`；标签 `dp_mean`/`dp_std` | 训练目标缩放，不是推理列 | 列名对齐后避免错位仍高相关 | 不得与 Genet mean 文件混用 |
| Feat8 首行（未复制全表） | `WT74_On` 74 nt；`Measured_PE_efficiency`；`Fold=Test` | 训练/R0 身份 | 第一层冻结 Feat8 分子分母后可谈同源 B2 | `engineering_identity_only` 直至合同；Test 列 ≠ 序列未见 |
| TP53 `p53_design.csv` + oligo 线索 | 展示 PBS/RTT、`PBS_RTT_5to3`、60 nt sensor、chr17 坐标 | 不直接等于 DeepPrime 输入 | E1 方向 + 74 nt 恢复后可喂 GuideRNA | 60 nt 不是合法 target；坐标不是整合位置 |
| TP53 D16 counts | 不进入模型张量 | 不是 DeepPrime 头 | 可作为**标签**候选，须状态字典 | `peg_0` aligned=0 不是 y=0 |
| ClinVar/Feat8 全表 | DeepPrime 历史监督 | 连续效率 | 无「新增」 | **不得**当 PRIDICT2 新监督 |

权重：个人克隆集成/FT = `personal_clone_inspected_not_frozen`。S03 keys-only 仅 model_0。ViennaRNA / 官方函数输出 = 缺件，保留潜在资格。

### 2.2 PRIDICT v1 / PRIDICT2

| 来源 | 输入事实 | 输出量 | 恢复后可能增加 | 当前限定 |
|---|---|---|---|---|
| `pridict2_predict.py` / `dataset.py` | 字面列 `wide_initial_target`；`wsize` 默认 20、上限 150 bp；HEK/K562 decoder；`exp` / `expm1` | 细胞特异相对分数；可选作者百分位 | 第一层裁定发布权重拟合物理窗还是 train 窗后，**该视图**可进入 R0 | 选错列仍可能高相关；接口能跑 ≠ 科学兼容 |
| 正式补表 sheet2 | 物理 `wide_initial_target`、`wide_initial_train`、spacer 20 nt、location 19 nt | 同上 | 两视图分存后可做对照 R0，不是合并 | 22,956 对同名 target 全部不同 |
| Diverse splits 表 | 其 `wide_initial_target` = 正式表 train 窗 | 同上 | 仅当明知传入的是 splits 表 | 不得按列名与正式表互换 |
| `panel_counts.csv` | 保守全窗 `n_groups_ge2=0` | 无 B1 组 | 第一层证明可忽略侧翼后才可能定义 B1 | 当前该窗 **B1 无定义**；随机参照同样无定义 |
| sheet 7 | reporter vs 内源百分比 + 预测列 | 预测列不是 y | 配对键认证后可提案 B5 | 不得写成尺度已统一 |
| sheet 12 | barcode + chr + position + PE/BE/Cas9 列 | ePRIDICT 位置候选证据 | LUT 认证后位置模型可消费**该行** | ≠ 完整整合 LUT；不得与 BE 列混真值 |
| `decoder_HEK.pkl` keys-only | `W_mu (3,72)` | 三维未命名 | 官方函数给出头名后可写 output_contract | 不得继承 v1 intended/unintended/unedited |
| PRIDICT v1 pkl | 同形状 decoder | 提案三类产物 | 补推理源码与窗口后可谈 B6 派生 | 窗口不得继承 99 nt |
| 百分位 CSV | 作者文库参考分布 | 展示派生 | 仅查找，不重定义 | 禁止在 PE Arena 测试集重算百分位 |

### 2.3 MinsePIE

| 来源 | 输入事实 | 输出量 | 恢复后可能增加 | 当前限定 |
|---|---|---|---|---|
| `minsepie_modelling.py` / `dataprep.py` | insertion/spacer/PBS/HA；`percIns_z` 按 `axis_name` | `percIns_z` 预测 | 相对插入合同冻结后可评 `S01.ST.INS` | **不能**变成 B2；归一化不改分母 |
| `minsepie_screendata.csv` Gly4 | `percIns=1.875…`，重算 z≈3.232 | 标签 | 合法对应 mean/std 时可反变换为相对 percIns | 不得用查询集重算 z；`mmr=0` 不得填未知背景 |
| 批次缩放表 | Set2 乘数 | 处理历史 | 找回拟合成员后可解释发布 percIns | 当前交集不能重现 CLYBL/EMX1 乘数 |
| `.sav` | 部署权重 | 相对预测 | 取回后 R0 | `reconstructible_not_fetched`；≠ B2 |

### 2.4 其他方法（缺件保留资格）

| 来源族 | 模型可见事实（当前） | 输出 | 恢复后增加 | 限定 |
|---|---|---|---|---|
| DeepPE Code2 | 文献 47 nt 叙事，文件级未核 | 三子模型三头 | 文件-权重-窗口配对 | 不得填 74/99 nt；pth 禁冒充 |
| OptiPrime 脚本 | 表字段；禁止文件名路由 | `100*c6(t)` | weights/`pe_model.rx` | 默认时长 ≠ 观测时长；PBS=13 不扩空间 |
| OPED | BED `EndLocation` 点；`A(/T)` | 排序分 | 权重+字典+max-len | 通用 BED 解析器会错 |
| Easy-Prime | README：四组件行 | PE2/PE3 预测 | rawX/模型文件 | **blocked**；四行 ≠ 四候选；topX 已筛选 |
| PrimeNet processed/pth | schema 快照；pth 损坏 | 三类 / 未知 | 可读权重 + 真整合位置 | 表观填 0 forbidden |
| ePRIDICT | 位置+多尺度窗；轨道未下载 | 染色质分数 | light/full 轨道 | 不是 pegRNA 效率；不得与 P2 相乘称原生 |
| PrimeDesign | 规则语法 `(A/T)` | 方案，无效率头 | 源码取回 | ClinVar 计算库 designed_unmeasured |
| SimpleFixed | N,k 或几何 | 期望/次序/启发式 | 决策组多候选 | Diverse 保守窗公式无定义 |
| TFM | 无 | unknown | 仅研究内真实材料 | U01–U12 unknown |
| DeepPrime6/7 | 空壳/分叉 README | unknown | 论文/权重 | 不得继承 74 nt / ClinVar 配方 |

---

## 3. 关键终点不可识别 → 用途限定

| 终点 | 识别状态 | 限定用途 |
|---|---|---|
| Feat8 `Measured_PE_efficiency` | 分子/分母/窗口未冻结 | 仅 R0 工程身份；禁止与 D16 共同 MAE |
| D16 `corr_perc` | 计数合同候选（precise/aligned）已有真实行，正式 CO 待第一层 | 不得当纯度或功能；零深度分列 |
| MinsePIE `percIns` | 相对丰度已识别为非绝对率 | 仅 INS；B2 资格零是硬限制 |
| Diverse `HEKaverageedited` | 文库相对量，子实验合同待写 | 单候选预测待合同；该窗 B1 无定义 |
| sheet 7 reporter/内源 | 两量并存，配对未认证 | 分层；预测列不得补测量 |
| PRIDICT2 `W_mu` 三维 | 科学身份未冻 | 不写 v1 头名 |
| OptiPrime `c6(t)` | ODE 解释，权重未取 | 不得与 percIns/corr_perc 混单位 |
| ePRIDICT score | 染色质，非 PE | 不进效率 MAE |
| PEGG_score | 设计启发式 | 不当 y |
| TFM / DP6 / DP7 头 | unknown | 不预接入 B2/B6 |

输出归一化、百分位、z-score、名次**不能**把上表不同分母变成同一评分单位。

---

## 4. 暴露与「新事实」边界（承接 S03，不升级资格）

- DeepPrime ClinVar（含 Test 列）被 PRIDICT2 Model B 监督复用 → **不是**新监督、不是共同未见。  
- 工程试跑 DeepPrime / PRIDICT2 / 简单固定参照 ≠ 正式母集。  
- 模型输入等价类（Feat8 同 WT74 不同 `No.`）只解释分辨力，不减少候选。  
- 图勾选不导入。无 TFM 专属通道。

---

## 5. 本步未跑、因此链上仍缺的一环

官方函数可重复输出（R0）对所有学习器仍 **blocked**。因此：

- 不知 PRIDICT2 发布权重实际拟合哪一窗；  
- 不知 Genet `exp-1` 与论文 softplus 哪条是所用检查点的原生；  
- 不知 decoder 三维名称。  

这些是**入口合同未闭合**，不是用相关更高的列去闭合。
