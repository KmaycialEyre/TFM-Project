# S11 Agent A 数据侧原生参考与字段消费草稿

- 日期：**2026-10-04**。Agent A。`protocol_id=PROT.S08.draft`。`panel_id=unassigned`。
- **decision：提案 / 未验证。** 全部 `task_eligible=false`。`accepted_benchmark=false`。`fit_executed=false`。`batch_corrected=false`。共同面板仍是空交集。不打开主分析。`C_task`／`C_end`：**未核定**。`in_S`／`S_m`：未取得。
- 本步交出：**真实来源记录 → 合法原生输入**的参考案例，以及被读取／忽略／缺失的字段证据。PE Arena 目录里**没有冻结权重**。没有权重就不能写 `status=ok` 的数值分数。拒绝本身是合法验收结果。
- 只写入本目录。未改 S01–S10、四份指南、架构图、可行性审计、baselines、其他成员 workspace。未写本步目录根级正式文件。未写 `_drafts/B/`。未读目录名含「v1.0」的旧版存档。未 git commit。未复制 Feat8／FASTQ／xlsx／`.pt/.pkl/.sav/.pth`。未从 `本地资源/第三方源码` 拷权重。未下载权重或 SRA。未数值拟合。未编造模型分数。未宣称原生已复现。

## 范围

对应技术路线 S11 与第一层指南 S11。第二层 S11.1–S11.3 只作**实施路径**（源码观察 ≠ 已经跑通）。S12 只作边界（本步不做指标闭环）。书面合同优于架构图勾选。

数据快照（只读，不拷进本目录）：`BM.S09.cand.TP53.D16/v0`、`BM.S09.cand.INS.MinsePIE/v0`、`BM.S09.cand.Diverse.B1/v0`。

## 交付清单

| 文件 | 内容 |
|---|---|
| `README.md` | 本导航 |
| `reference_cases.yaml` | 机读参考案例 |
| `参考案例.md` | 人读：来源行、合法投影、拒绝原因、未填字段 |
| `information_consumption.yaml` | 四态字段账；`consumption_evidence=not_run_no_weights` |
| `request_identity.md` | 乱序／分批、`request_id`、B1∩B2、backsub、生成器 |
| `数据侧创新审计草案.md` | C1 |
| `snapshots/README.md` | 只读路径，不拷大文件 |

`scientific_task_id` 只用 `S01.ST.*`。T01–T15 不是 `task_id`。

## 本步核回（不是模型分数）

就地读取 S09 `sealed_truth`／`model_inputs`（不复制 parquet）：

| 对象 | 核回 |
|---|---|
| `obs.TP53.D16.R1.unfiltered.peg_2` | aligned=**1431**，WT=**1216**，correct=**23**，byproduct=**192**，corr_perc=**1.607267645003494**。1216+23+192=1431。 |
| DeepPrime 入口 | `WT_sensor` 60 nt；`wt74_sequence` 空；`deepprime_wt74_status=required_missing`（113331／113331）；禁止 hg38。预期 `status=missing_input`，`score` 为空。 |
| 正链 `peg_7047` | `in_design=true`。`rev(RTT)+rev(PBS)==PBS_RTT_5to3`；字面 `PBS+RTT`／`RTT+PBS` 均否。 |
| 负链 `peg_2` | `PAM_strand=-`。`RTT+PBS==PBS_RTT_5to3`。 |
| 本步 `status=ok` 且非空模型分数 | **0** |

## 硬默认（必须保持）

- 可直接纳入 ≠ 已验收 ≠ `task_eligible=true`。共同面板空交集，本步不开放主分析。
- 键名对上 ≠ 原生复现。高相关不能当等价证据。本步不宣称原生已复现。
- PBS=13 是 OptiPrime 文库约束，不是 Gould 全表事实（`peg_2` PBS_length=10）。HAP1 ≠ 原代 T。MinsePIE ≠ B1／B2。两视图行数禁止相加。
- ClinVar 不是 PRIDICT2 新监督。
- `fit_executed=false`。不拟合 `b`。禁止 `batch_corrected=true`。
- 公共 Tm 不得替换 DeepPrime 原生 Tm。启发式 74 nt ≠ WT74。
- Easy-Prime 四行组件 ≠ 四个候选。PE2 没有 ngRNA：不适用，不是距离 0。PE3 是背景；ngRNA 是 B7。
- `BLK.TP53.ZERO` ≠ 实测零 ≠ `AMB.DP.ZERO`。未知 MMR 不得写成 0。
- 不得把 spacer_len 改成 19 来通过检查。GenET MFE 使用 `G+spacer[1:]`，保留 20 nt。
- TFM 未知是否读取不得写成 `ignored_by_model`。
- decision 词表只用 **提案** 或 **未验证**。

## C1 decision 词表

本草稿只用 **提案** 或 **未验证**。禁止支持／部分支持／不支持。

## 没做什么

未跑模型；未装载权重；未写 `status=ok` 分数；未拟合；未开放共同面板；未把静态预期写成已经消费；未把 S09 parquet／Feat8／xlsx／权重拷进本目录；未 git commit。
