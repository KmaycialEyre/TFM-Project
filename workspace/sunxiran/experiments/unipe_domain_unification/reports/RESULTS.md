# 结果

> 第一轮历史记录，保留不改写。k=0 Spearman 更正与第二轮实验见 `ROUND2_RESULTS.md`、`STORYLINE_V2.md`。

记录时间：2026-09-12。Git：`644bf8ec`，dirty（本实验新文件 + `workspace/sunxiran/README.md`）。未 commit。
环境：`/Users/sunxiran/bin/aipy`（`ai_env_1`）。后端科学类别除非另行标明，均为 `engineering_not_tabpfn3`。

## 1. 既有公开结果重算（不是新的 TabPFN3 运行）

### 跨文献 64-shot（真实 TabPFN3 历史运行）

文件：`cross_literature_calibration/results/real_batched_64shot_7gpu_20260910/calibration_metrics.csv`。
协议：DeepPrime HEK293T PE2 → PRIDICT2 HEK293T PE2；B=1000；N=20000；k=64；共享 `target_locus_id` 排除为 0；校准/测试位点不重叠。该 split 已经用于开发。

| 方法 | Spearman 均值 | MAE 均值 |
|---|---:|---:|
| target-only | 0.7407 | 0.1586 |
| in_context_policy（源+64 shot） | 0.6785 | 0.1975 |

与报告四项核对全部为 True。  
`V_MAE = 0.1586 - 0.1975 = -0.0389`  
`V_{-Spearman} = -0.7407 - (-0.6785) = -0.0622`  

加入该源域在此协议下提高风险，即负迁移。五个种子全部如此。这不是“任意域偏移都负迁移”的证据。

更早的同协议 k 扫描（`real_batched_v2_final_20260909`）在 k=32 也是负迁移：混合源 0.5909 < target-only 0.6044。

逐行预测 parquet 在 `analysis/` 中存在，本次未再从预测重算（汇总文件已足够且与原核查一致）。

### HeLa cross_cell_context（已有 TabPFN3 汇总，B=8023 对齐）

`workspace/xudongran/reports/cross_cell_context/result.json`：分层统一池 0.7113；Policy 适应 0.7265（+0.0152）；仅 HeLa 标签 0.5206；完整 TL-ANDI 0.4853（−0.226）。这是另一套 Q_rank 协议，已用于开发。

### 跨细胞 formal_v1（汇总重算）

`per_run_metrics.csv` 排除 HepG2 后宏平均与 `ranking.csv` 最大绝对差 `3.25e-13`。  
PolicyContext（B=1000）比 random HEK 上下文（B=8023）高约 0.1085 Spearman。  
这是相对随机源上下文的收益，**不是**与跨文献 64-shot 可归因比较的同一实验；预算也不匹配。逐行预测不在本机。

### OptiPrime 179

从 `optiprime_per_locus.csv` 重算成功率。cheap Top-K 的 b4 成功率高于 `unipe_in_context_bo`。  
`pool_manifest.json`：179/179 组含多种 `design_categories`，179/179 组 `unique_feature_rows < n_candidates`。  
**不是同 intended edit 面板。** 原 verification：BO 相对 cheap 最终最好效率 5 组更高、125 相同、49 更低。

### A549 同编辑回放资产

12 个 `edit_key`，每个 4 条候选；**4 个全零/常量编辑**。这些组的第 75 百分位为 0，任一测量都算命中，会抬高汇总命中率。发布 CSV 无模型特征，本次不重跑模型。原实验无无-cheap 消融；原报告中 BO 未优于 oneshot。

### Sousa 真值 vs 合成 CFTR

`sousa_cftr_replay`：16 个 16HBE 条件，215 条 HEK 源条件；细胞 + 递送同时变化。  
`cheap_to_expensive_optimization/data.py::load_sousa_cftr_paired`：贵细胞标签由公式生成，且特征含 `cheap_efficiency_prior`。其 `cftr_f508del` 结果**不是**正式 Sousa / TabPFN3 生物结论。

## 2. 本机工程闭环（半合成 ExtraTrees）

首次 `local_pilot_control`（30 组）中 k=16 超过校准组数，shots 被静默取空。已改为显式 `infeasible_k_exceeds_calibration_groups`，并提高组数后重跑 `local_pilot_control_v2`（108 job）与 `mechanism_stress_v2`。

这些数字**不能**写成 TFM 或真实 PE 效果。

### 对照（无偏移）v2 要点

- k=0：target-only 为 N/A，符合协议。
- k=4：`source_count_only` / `similarity_only` 的 Spearman 约 0.88，高于 `full`/`conflict_info`/`target_only` 的约 0.29。完整方法在 k=4 退回到 target-only（V_MAE=0）。
- k=16：target-only 约 0.79；随机加源仍可到约 0.83。完整方法仍等于 target-only。

**结论（工程）：** 在无冲突对照上，当前可靠度阈值过于保守，完整方法并不优于“只改源样本数”。不预设该方法必胜，此结果与该预设相反。

### 机制压力测试 v2（每种机制 9 job）

| 机制 | 得到支持？ | 观察 |
|---|---|---|
| 纯尺度偏移 | **部分支持（排序）** | k=0 的 scale_calibration Spearman 与 control 同为 0.840；MAE 因尺度压缩下降。符合命题 1 的排序可恢复。完整方法仍退回 target-only。 |
| 覆盖不足 | **支持 fallback** | k=0 源排序降至 ~0.34–0.43。k=4/16 上只做尺度校准伤害很大（V_MAE −0.51/−0.33）。完整方法等于 target-only（0.84/0.89）。 |
| 局部反转 | **部分支持** | k=0 源 Spearman 为负。完整方法与 target-only 相同（V=0），即退路触发。target-only 在 k=4 本身很弱（−0.02）。 |
| 额外噪声 | **未显示完整方法优于校准** | scale_calibration 在 k=4 有小的正 V_MAE（0.052）。完整方法仍复制 target-only。 |
| 无偏移 control | **不支持“完整方法更好”** | 见上。 |

归因保持相关、非因果：这是已知干预下的压力测试。

## 3. 应用接口（真实 Sousa 16 条件，工程后端）

任务：`CFTR_F508del_CTT_rescue`，16 候选，阈值=目标池第 75 百分位（0.260，预注册）。细胞+递送联合迁移。特征无 cheap 泄漏列。8/16 行特征碰撞。单任务，5 个种子是选择重复。

| 策略 | 首次命中（截尾均值） | 命中率 | 最终最好 | regret |
|---|---:|---:|---:|---:|
| cheap_topk / oneshot / target_only 首步 / bo_like / conflict_aware | 1.0 | 1.0 | 0.510 | 0 |
| random | 1.4 | 1.0 | 0.335 | 0.175 |

**新方法没有赢过 cheap Top-K，只是打平。** 不改阈值。不能外推。A549 因缺特征未跑模型策略。

## 4. 测试

`scripts/run_tests.py`：25 项通过。覆盖 DLD1 fail-closed、标签置乱不改变首轮 context/动作、常量 Spearman undefined、截尾命中、k=0/1、禁止 `source_study`/`cheap_efficiency_prior`、校准/测试组不重叠、强制纳入 shots、跨文献/formal 数字重算。

## 5. 未完成 / 不能声称

- 本机无统一宽表，未跑新的 TabPFN3。
- 未启动远程/GPU 大作业。
- 未使用 DLD1 标签。
- 完整 N×B×k×来源矩阵未跑。
- 缺少合格的大候选、同 intended edit、便宜/贵配对面板。
- ExtraTrees 树方差若塌缩，不把它当可信 BO 不确定度。
