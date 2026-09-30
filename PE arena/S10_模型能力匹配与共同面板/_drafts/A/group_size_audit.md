# group_size_audit（S10 Agent A）

- 日期：**2026-09-30**。`protocol_id=PROT.S08.draft`。
- **decision：提案 / 未验证。** 组数是**独立观察**，不是已验收 N，也不把 B1 升格为已成立。B1 `match_state` 仍是**需确定性恢复**。
- k 报告 **1、3、5**。只在 `N_g≥k` 的固定面板比较。`N_g<k` 为**不适用**。**禁止** `min(k,N_g)`。`k=N_g` 时完整评分方法都达观测最优，不能当有效证据。
- 就地只读 `BM.S09.cand.TP53.D16/v0/task_manifest.parquet`。未拷贝 parquet。未跑模型。机读：`audits/group_size_counts.yaml`。

## 1. 定义

- 只取 `scientific_task_id = S01.ST.B1.exact_edit_candidate_selection`（不是 T01–T15）。
- **决策组** = `decision_unit_id`（已含 construct × A549 × D16 × 未加 Nutlin × 终点合同／processing）。
- **`N_g`** = 该组 `candidate_id` 去重条数。R1／R2／R3 同行，不增加候选。`n_candidates_in_group` 列与此一致。
- unfiltered 与 backsub 是**不同** `decision_unit_id`，但是同一测量的标签版本，**不得相加当独立实验**。

## 2. 主报告：B1 unfiltered（3850 组）

与 S09 construct 键 3850、≥2 peg **3740** 线索一致。这是同一终点合同内的组池观察。

| k | `N_g≥k` 组数 | `N_g<k` 不适用组数 |
|---:|---:|---:|
| 1 | **3850** | **0** |
| 3 | **3578** | **272** |
| 5 | **2599** | **1251** |

补充：`N_g=0` 为 0；`N_g=1` 为 **110**（可进 k=1 计数，但 `k=N_g`，不是有效方法证据）；`N_g≥2` 为 **3740**。

例行 id：`N_g=1` 如 `du.TP53.01a71ab33669833b.ctx.A549.D16.no_nutlin.unfiltered`；`N_g≥5` 如 `du.TP53.00334e7111a7b82a.ctx.A549.D16.no_nutlin.unfiltered`；`obs.TP53.D16.R1.unfiltered.peg_2` 在 `du.TP53.6fe4c6a6e78512a0.ctx.A549.D16.no_nutlin.unfiltered`，组内 9 候选。

## 3. backsub（不是新实验）

B1 backsub 同样 3850 组，`N_g` 分布与 unfiltered 相同（k=1/3/5：3850／3578／2599）。**不**因为多一份对象进入共同面板，也**不**与 unfiltered 混组。

若把两套 `decision_unit_id` 并排得到 7700：k=1/3/5 为 7700／7156／5198，`N_g<k` 为 0／544／2502。这只是诊断，**禁止**写成 7700 个独立实验或已验收 N。

## 4. 规则：交集把多候选变成单候选后不再支持 B1 主指标

输入交集或已测池收缩之后，若 `N_g'<2`（或对给定 k 有 `N_g'<k`），该组**不再支持**相应选优主指标。标不适用，禁止改成 `min(k,N_g')`。

### 4.1 DeepPrime WT74 输入交集（`required_missing`）

`model_inputs.deepprime_wt74_status` 全是 `required_missing`（113331／113331）；`wt74_sequence` 非空 0；`heuristic_74nt_written` 全 false。

结果：全部 3850 个 unfiltered B1 组 `N_g'=0`。原 **3740** 个多候选组全部失去 B1 主指标。原因是 **`required_missing`，不是 `data_missing`**，也不是把整个 B1／B2 任务划出能力外。禁止 hg38 补侧翼。

### 4.2 R1 unfiltered、`aligned>0` 已测池（可从现有表计算）

在原 3850 组索引上，只保留 `aligned>0` 的 B1 成员后：

| k | `N_g'≥k` | `N_g'<k` 不适用 |
|---:|---:|---:|
| 1 | 3436 | 414 |
| 3 | 2774 | 1076 |
| 5 | 2035 | 1815 |

- 原 `N_g≥2` 变成单候选：**323**（例：`du.TP53.019b2c4215e7f419.ctx.A549.D16.no_nutlin.unfiltered`）→ 不再支持 B1 主指标。
- 原 `N_g≥2` 变成 0 候选：**363**。
- 仍保持 `N_g'≥2`：**3054**（与 S09「aligned>0 且 ≥2」线索一致，仍不是已验收 N）。

### 4.3 OptiPrime PBS=13（窄支持，不缩小主面板）

硬默认 PBS=13。若在专项里按 `PBS_length==13` 过滤 unfiltered B1：`N_g'≥2` 余 2564；原多候选变成单候选 **1074**，变成 0 的 **102**。这些数**只**说明窄模型会改变组内可评候选，**不得**用来缩小主面板或 S09 本体。

## 5. 其它快照

- Diverse 保守完整窗口：`n_groups_ge2=0`，指标无定义，全部 k 的选优分母**不适用**。本步不重解析 xlsx。
- MinsePIE 不是 B1 组池。`decision_unit_id` 在两视图间字符串重叠 27362，不得当一个 N。
- 12445 仍是「≥2 重复 aligned≥100」的敏感性观察，不是已验收过滤分母。

## 6. 复算要点

```text
python = /Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python
N_g = nunique(candidate_id) groupby decision_unit_id
对 k in {1,3,5}:  count(N_g>=k), count(N_g<k)
不要 min(k, N_g)
```

未计算 `C_task`／`C_end`。`in_S` 全 false。
