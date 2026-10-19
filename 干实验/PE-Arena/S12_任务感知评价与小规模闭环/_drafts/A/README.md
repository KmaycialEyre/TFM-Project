# S12 Agent A 数据侧小面板与身份核回草稿

- 日期：**2026-10-05**。Agent A。`protocol_id=PROT.S08.draft`。S09 包内 `panel_id=unassigned`。
- **decision：提案 / 未验证。** 全部 `task_eligible=false`。`accepted_benchmark=false`。`fit_executed=false`。`batch_corrected=false`。共同面板仍是空交集。不打开主分析。`C_task`／`C_end`：**未核定**。S 未取得。B1 不升格为已成立。
- 本步交出：**一个真实 TP53 D16 unfiltered 决策组**的身份核回与数量账。S11 **没有**真实模型分数。预测状态是缺失或资产失败，`score` 空。指标状态是 **incomplete**，不是模型排行榜。
- 只写入本目录。未改 S01–S11、四份指南、架构图、可行性审计、baselines、其他成员 workspace。未写本步目录根级正式文件。未写 `_drafts/B/`。未读目录名含「v1.0」的旧版存档。未 git commit。未复制 Feat8／FASTQ／xlsx／权重／S09 parquet 整包。未下载。未数值拟合。未编造模型分数。未宣称学习收益或领域泛化。

## 范围

对应技术路线 S12 与第一层指南 S12。第三层 S12 的指标状态词表只作合同（`ok`／`undefined`／`not_applicable`／`incomplete`／`invalid_contract`），不得覆盖 S11 六类运行状态。S13 只作边界：本步不封存、不锁定双赛道。书面合同优于架构图勾选。

数据快照（只读，不拷进本目录）：`BM.S09.cand.TP53.D16/v0` 的 `task_manifest` 与 `sealed_truth`（及就地核回用的 `model_inputs`、`eligibility`、`split_manifest`）。

`scientific_task_id` 只用 `S01.ST.*`。T01–T15 不是 `task_id`。

## 交付清单

| 文件 | 内容 |
|---|---|
| `README.md` | 本导航 |
| `small_panel.yaml` | 机读小面板：组、\(N_g\)、请求、预测失败、incomplete |
| `小面板身份核回.md` | 人读：重复、多任务、backsub、零对齐、真值隔离、k |
| `quantity_ledger.md` | 预期请求／有效点预测 0／失败键／候选／观测分列 |
| `数据侧创新审计草案.md` | C1 |
| `snapshots/README.md` | 只读路径，不拷大文件 |

YAML 必须能被 `yaml.safe_load` 读回。组内数字由指定 Python 对 S09 parquet **就地复算**。

## 本步核回（不是模型分数）

`python = /Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python`

就地读取 S09 parquet（不复制）：

| 对象 | 核回 |
|---|---|
| 决策组 | `du.TP53.6fe4c6a6e78512a0.ctx.A549.D16.no_nutlin.unfiltered` |
| \(N_g\) | **9**（去重 `candidate_id`；R1／R2／R3 不另计） |
| 观测 | **27** |
| unique `request_id` | **10**（1 B1 + 9 B2） |
| `obs.TP53.D16.R1.unfiltered.peg_2` | aligned=**1431**，WT=**1216**，correct=**23**，byproduct=**192**，corr_perc=**1.607267645003494** |
| B1∩B2 | 同一观测两任务，独立实验 **+0** |
| backsub | 兄弟组，同一测量的标签版本，不进本选优池 |
| 零对齐 | 本组 **0** 行；政策保留 `BLK.TP53.ZERO` ≠ 实测零 |
| 输入 | 无 `corr_perc`；WT74 全 `required_missing` |
| 有效点预测 | **0**；失败键 **10** 仍在分母 |
| `metric_status` | **incomplete** |
| k=1／3／5 | 尺寸均可适用（\(N_g=9\)）；禁止 `min(k,N_g)` |

## 硬默认（必须保持）

- 可直接纳入 ≠ 已验收 ≠ `task_eligible=true`。共同面板空交集，本步不开放主分析。
- 普查组数不是已验收 N。这一个小组也不是。
- Feat8／D16／Diverse 禁止共同 MAE。MinsePIE 不进绝对率面板。
- `fit_executed=false`。禁止 `batch_corrected=true`。
- 失败 `score` 为空，不是 0。禁止填假分数让指标变成可算。
- \(N_g<k\) 记不适用，禁止 `min(k,N_g)`。
- 小规模身份核回只支持工程正确性，不证明领域泛化。
- decision 词表只用 **提案** 或 **未验证**。

## C1 decision 词表

本草稿只用 **提案** 或 **未验证**。禁止支持／部分支持／不支持。

## 没做什么

未跑模型；未装载权重；未写 `status=ok` 分数；未拟合；未计算本组 MAE／选优收益；未开放共同面板；未封查询；未把 S09 parquet／Feat8／xlsx／权重拷进本目录；未 git commit。
