# S10 Agent A 数据侧面板与资格草稿

- 日期：**2026-09-30**。Agent A。`protocol_id=PROT.S08.draft`。`eligibility_version=ELIG.S10.model.v0`。
- **decision：提案 / 未验证。** 全部 `task_eligible=false`。`accepted_benchmark=false`。`fit_executed=false`。`batch_corrected=false`。`in_S=false`（`not_yet_run`）。`C_task`／`C_end`：**未核定**。
- 从 S09 数据快照派生**面板与对象资格**，不覆盖 S09 `scope=data` 行，不写回 S09 包内。不跑模型。S 尚未取得。静态可用 ≠ 原生运行通过 ≠ 实际可评。
- 只写入本目录。未改 S01–S09、四份指南、架构图、可行性审计、baselines、其他成员 workspace。未读目录名含「v1.0」的旧版存档。未 git commit。未复制 Feat8／FASTQ／xlsx／`.pt/.pkl/.sav`／S09 parquet 整包。未下载 SRA。未数值拟合。未跑模型。未跑 DataSAIL。

## 范围

对应技术路线 S10 与第一层指南 S10.1–S10.2。书面合同优于架构图勾选。S11 只作边界（本步不验收原生运行）。

共同面板 = 固定模型组**事先合格**的科学对象交集，不是成功预测行的交集。工程试跑名单（DeepPrime、PRIDICT2、SimpleFixedReference）不是正式母集，不是已验收主面板。变体清单听 B；族名复用 S02。

数据快照（只读）：`BM.S09.cand.TP53.D16/v0`、`BM.S09.cand.INS.MinsePIE/v0`、`BM.S09.cand.Diverse.B1/v0`。

## 交付清单

| 文件 | 内容 |
|---|---|
| `README.md` | 本导航 |
| `panel_definitions.yaml` | 面板与模型组机读定义 |
| `共同面板与专项面板.md` | 人读：空交集与专项 |
| `object_panel_membership.yaml` | 对象进／不进哪些面板；规则行 + 计数 + 例行 id |
| `group_size_audit.md` | TP53 `N_g` 与 k=1,3,5 |
| `blocked_objects.md` | 硬阻断 |
| `数据侧创新审计草案.md` | C1 |
| `snapshots/README.md` | 只读路径 |
| `eligibility_model_scope.yaml` | `scope=model` 规则行；不写回 S09 |
| `model_information_ledger.yaml` | 静态预期消费；实际未验证 |
| `audits/group_size_counts.yaml` | 可 `yaml.safe_load` 的组数 |

`scientific_task_id` 只用 `S01.ST.*`。T01–T15 不是 `task_id`。

## 面板结论

**共同面板 `PAN.S10.common.prequalified.v0` 状态：`empty_prequalified_intersection`。事先合格对象数 0。** 未放宽规则凑非空。窄支持走专项，不缩小主面板，不缩小 S09 本体。

## TP53 组数（独立观察，不是已验收 N）

B1 unfiltered，按 `decision_unit_id`，`N_g`＝去重 `candidate_id`：

| k | `N_g≥k` | `N_g<k` 不适用 |
|---:|---:|---:|
| 1 | 3850 | 0 |
| 3 | 3578 | 272 |
| 5 | 2599 | 1251 |

`N_g≥2`＝3740。见到多候选组 ≠ B1 已成立。DeepPrime 输入交集后全部 `N_g'=0`，3740 组不再支持 B1 主指标（`required_missing`，不是 `data_missing`）。aligned>0 已测池下，323 组由多候选变成单候选，不再支持 B1 主指标；3054 仍 ≥2。

## 硬默认（必须保持）

- 可直接纳入 ≠ 已验收 ≠ `task_eligible=true`。
- Diverse 该窗 B1 组数 0，不得放宽侧翼。本步不解析 xlsx。
- MinsePIE ≠ B1／B2。40436 与 27362 禁止相加。
- ClinVar 不进 PRIDICT2 新监督或共同未见；R0 是另一张回放面板。
- backsub 不是新实验。HEK／K562 不得合并、不得校正掉细胞。B3 不是净效应已证明。
- 455 行 WT_sensor 缺失不进合法传感器池，不要填序列。
- 启发式 74 nt ≠ WT74。禁止 hg38。公共 Tm 不替换原生 Tm。
- 禁止共同 MAE。两种零分列。PBS=13。HAP1 ≠ 原代 T。Easy-Prime 四行 ≠ 四候选。
- PE3 是背景；ngRNA 是 B7。Track A/B ≠ B1–B7 ≠ B-data/B-method/B-feature。
- 禁止 `batch_corrected: true`。缺权重不得变成能力外。
- 零分母不适用；未知分母未核定。普查 12445、3740、3054、56/56/54 不是已验收 N。
- 不宣称原生已复现、模型可比较、主分析已开放。
- `model_variant_id` 在模型作用域不得为空；空键不互配。本步用 `VARIANT_LIST_LISTEN_TO_B` 哨兵。

## C1 decision 词表

本草稿只用 **提案** 或 **未验证**。禁止支持／部分支持／不支持。

## 没做什么

S11 原生运行；S13 封存；物化 S；计算 `C_task`／`C_end`；写回 S09；把试跑三人组写成已验收主面板；逐行物化 17 万行。
