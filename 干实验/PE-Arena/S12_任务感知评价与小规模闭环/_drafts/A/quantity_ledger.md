# 数量账（S12 Agent A 小面板）

- 日期：**2026-10-05**。Agent A。**decision：提案 / 未验证。**
- 对象：`du.TP53.6fe4c6a6e78512a0.ctx.A549.D16.no_nutlin.unfiltered`（`BM.S09.cand.TP53.D16/v0`，unfiltered）。
- 粒度分列。失败仍在分母。有效点预测 **0**。不得把失败填成零效率，不得 inner join 成功子集。
- 就地复算 S09 parquet；未拷贝源表。未编造模型分数。未数值拟合。

`python = /Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python`

## 1. 分列总数

| 粒度 | n | 是否独立实验／已验收 N |
|---|---:|---|
| 候选 \(N_g\)（去重 `candidate_id`） | **9** | 否。不是已验收 N |
| 观测（去重 `observation_id`） | **27** | 否。9×3 技术重复 |
| 测量（去重 `measurement_id`） | **3** | R1／R2／R3 分列 |
| 设计（去重 `design_id`） | **9** | 与候选 1:1 |
| unique `request_id`（预期请求数） | **10** | 1 个 B1 组请求 + 9 个 B2 候选请求 |
| `task_manifest` 关系行 | **54** | **不是** 54 个实验：B1 27 + B2 27，同一 27 观测 |
| B1∩B2 新增独立实验 | **0** | 多任务引用不复制实验 |
| 技术重复新增候选 | **0** | |
| backsub 并入本选优池 | **0** | 兄弟组另账，不进本池 |
| 实际有效点预测（`status=ok` 且 `score` 非空有限） | **0** | S11 无真实模型分数 |
| 失败键（请求粒度，仍在分母） | **10** | 每个必需 `request_id` 均为缺失或资产失败，`score` 空 |
| 失败键（候选点预测槽） | **9** | B1 排序与 B2 终点消费同一 9 个候选身份；不另增 9 次实验 |
| `metric_status` | incomplete | 不是 ok；不是把失败填零后可算 |

预期请求数 **10**。实际有效点预测数 **0**。失败键数 **10**（请求粒度）。候选数 **9**。观测数 **27**。

若 B1 `ranking_score` 与 B2 匹配终点头按 S10 计划分列，候选×头的预测键最多 **18**，仍是这 9 个科学候选；本步两者都没有 ok 分数，全部失败、全部留在分母。**不要**再乘以 18 个未跑通的模型族做成排行榜分母。工程试跑三人组不是正式母集。共同面板事先合格对象数仍为 0。

## 2. 预期请求（unfiltered 本组）

| `request_id` | 任务 | 覆盖 |
|---|---|---|
| `req.data.BM.S09.cand.TP53.D16.v0.B1.unfiltered.6fe4c6a6e78512a0` | `S01.ST.B1.exact_edit_candidate_selection` | 组级 1 键；消费 9 候选，27 观测 |
| `req.data.BM.S09.cand.TP53.D16.v0.B2.unfiltered.peg_2` | `S01.ST.B2.matched_endpoint_precise_edit_prediction` | peg_2；R1／R2／R3 三观测 |
| `…B2.unfiltered.peg_3` | 同上 | peg_3 |
| `…B2.unfiltered.peg_4` | 同上 | peg_4 |
| `…B2.unfiltered.peg_5` | 同上 | peg_5 |
| `…B2.unfiltered.peg_6` | 同上 | peg_6 |
| `…B2.unfiltered.peg_7` | 同上 | peg_7 |
| `…B2.unfiltered.peg_11` | 同上 | peg_11 |
| `…B2.unfiltered.peg_12` | 同上 | peg_12 |
| `…B2.unfiltered.peg_13` | 同上 | peg_13 |

B2：9 个 `request_id` × 3 重复 = 27 关系行，请求数仍是 9。B1：1 个 `request_id` × 9 候选 × 3 重复 = 27 关系行，请求数仍是 1。

## 3. 实际预测

| 项 | n | 合同 |
|---|---:|---|
| S11 真实 `predictions.parquet` 行（本面板） | **0** | S11 `this_step_emits_real_prediction_rows=false` |
| S11 `attempted_runs` 中 `status=ok` 且非空 `score` | **0** | 19 行尝试全部 `score` 空 |
| `status=ok` 且非空有限 `score`（本面板） | **0** | 失败 `score` 为空，**不是 0** |
| DeepPrime 本组预期 | 全部请求 | `missing_input` + `required_missing_wt74`；兼 `asset_unavailable` |
| 其他已登记族 | 全部请求 | `runtime_error` + `asset_unavailable` |
| 为凑指标而填写的假分数 | **0** | 禁止 |

失败键 **全部**留在预定分母。缺少预期键时留下失败行且 `score` 空，不能只留下成功行。本步成功行为空集，分母仍是上面的 10 个请求／9 个候选槽。

## 4. 不计入本选优池、但必须看见的兄弟账

| 项 | n | 处置 |
|---|---:|---|
| backsub 兄弟 DU 候选 | 9 | 同一测量的标签版本；**不进**本 unfiltered 选优池 |
| backsub unique `request_id` | 10 | 换终点合同换 `request_id`，不换设计，不升格 B1 |
| backsub 观测 | 27 | 不得与 unfiltered 27 相加当 54 次实验 |
| 本组 `aligned==0` | 0 | 政策：若在组内标 `BLK.TP53.ZERO`，不当实测零，不进真值池 |
| `model_inputs` 行 | 18 | 无 `corr_perc`；18／18 WT74 `required_missing` |
| 资格行 | 54 | `scope=data`；`task_eligible` 全 false；B1 需确定性恢复，B2 可直接纳入≠已验收 |
| `split_manifest` 行（按 `observation_id` 连接） | 27 | `development_candidate_not_sealed`；查询未封 |

普查（独立观察，**不是**本面板、不是已验收 N）：TP53 B1 unfiltered 组 3850；\(N_g\ge 2\) 3740。本 \(N_g=9\) 的一小组不能改写那些普查，也不能被那些普查当成已经验收。

## 5. \(k\) 与分母

k 报告 **[1, 3, 5]**。\(N_g=9\)，三个 k 的**尺寸**均可适用。指标仍 **incomplete**。若他组 \(N_g<k\)，该 k 记 **不适用**，禁止 `min(k,N_g)`。禁止在看过分数后丢掉失败组来缩小分母。校准修不了分母。

Feat8／D16／Diverse 禁止共同 MAE。MinsePIE 不进绝对率面板。本组不得拉进那些对象凑一个可算总榜。

## 6. 复算要点

```text
DU = du.TP53.6fe4c6a6e78512a0.ctx.A549.D16.no_nutlin.unfiltered
N_g = nunique(candidate_id)          # 9
n_obs = nunique(observation_id)      # 27
n_req = nunique(request_id)          # 10
n_rel = len(task_manifest rows)      # 54 = 27 B1 + 27 B2
valid_point_predictions = 0
failure_keys_at_request_grain = n_req  # 10; remain in denominator
do not min(k, N_g)
```

`obs.TP53.D16.R1.unfiltered.peg_2`：aligned=**1431**，correct=**23**，corr_perc=**1.607267645003494** = 100×23/1431。真值不进输入。
