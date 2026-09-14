# 第二轮结果

记录时间：2026-09-13（会话日 2026-09-12 起）。执行模型：Cursor Grok 4.6。
项目根：`/Users/sunxiran/meeeee/research/tfmgeneedit`。Git：`13aaf28` dirty。未 commit、未 push。
环境：`/Users/sunxiran/bin/aipy`（`ai_env_1`）。除跨文献再分析外，后端科学类别均为 `engineering_not_tabpfn3`。

科学目标：保留正迁移并限制负迁移，而不是永远回退 target-only。本轮没有新的 TabPFN3 运行。

## 实际命令

```bash
cd /Users/sunxiran/meeeee/research/tfmgeneedit
EXP=workspace/sunxiran/experiments/unipe_domain_unification

/Users/sunxiran/bin/aipy $EXP/scripts/run_tests.py
/Users/sunxiran/bin/aipy $EXP/scripts/run_diagnosis.py
/Users/sunxiran/bin/aipy $EXP/scripts/run_application_r2.py
/Users/sunxiran/bin/aipy $EXP/scripts/run_round2.py
```

`run_round2.py` 因 k=B 空源回退修过一次后整表重跑，输出仍只写 `runs/round2_mechanisms/`，未覆盖第一轮目录。

## 测试

`scripts/run_tests.py`：**43 passed**。新增：v1 标签量纲/特征复制敏感性、v2 稳定性、target-only k=1 为 N/A、k=1 源权重极性、配套不确定度、Sousa PE6c 去碰撞、target-only 首轮不看 cheap、shot-CV 尺度归一、空源回退、诊断 inventory 缺 source-only。

## 保留的第一轮目录

`runs/evidence_audit/`、`local_pilot_control/`、`local_pilot_control_v2/`、`mechanism_stress/`、`mechanism_stress_v2/`、`application_pilot/`。
`reports/RESULTS.md` 只加了指向本文件的历史保留说明。

## R0 验收修复（v1 保留）

### 可靠度

反例已做成回归测试：

- 标签 ×100：v1 的 `tanh(raw MAE)` 改变 weight；v2 用 MAE / IQR，weight 与归一残差不变。
- 整块复制特征：v1 标准化后欧氏距离仍变，coverage 变；v2 距离 / √d，coverage 不变。

`reliability_from_shots` 仍是 v1。`predict_method` 未改。新实验走 `predict_method_v2`。

### 方法语义

- v1 `full` 的 k=1 是 `(1-w)·source + w·shot`，与 k≥2 的 `w·source_like + (1-w)·target_like` 极性相反。历史实现保留。
- v2 k=1 与 k≥2 统一为源权重。`always_target` / target-only 在 k<2 为 NaN + `n_a`。
- 均值与标准差不是同一拟合模型时，`uncertainty=None` 且 `uncertainty_status=unavailable`。v1 仍可能把 mixed 树方差挂到别的均值上，这是已知历史行为。

### Sousa

v1 特征漏 `editor`/`PE6c`，16 行中 8 行碰撞。v2 加入 `editor_pe6c`/`editor_pemax` 后 16/16 唯一。配对审计：

| 规则 | n |
|---|---:|
| 精确 pair-key | 4 |
| 特征 NN | 12 |
| 其中多并列 | 3 |

NN 距离为 1 或 √2，不是实测同条件配对。字段完整。规则等距 tie-break 仍不能当生物优势。

target-only 首轮改为 seed 控制的无标签随机，不再用 cheap 排序。新旧回放对比（阈值仍是目标第 75 百分位 0.260，不改）：

| 策略 | 第一轮 `application_pilot` 首中 | 第二轮 `application_pilot_r2` 首中 | 第二轮 regret |
|---|---:|---:|---:|
| cheap_topk / oneshot / bo_like / conflict_aware | 1.0 | 1.0 | 0 |
| target_only | 1.0（偷用 cheap） | 1.4 | 0.075 |
| random | 1.4 | 1.4 | 0.175 |

修复后 target-only 不再与 cheap 打平。conflict_aware 仍只是打平 cheap，没有赢。不是方法胜利。

### k=0 Spearman 更正

`MATHEMATICAL_FRAMEWORK.md` 文末已加更正。k=0 未校准的 Spearman 不变只支持单调变换下排序保持，不能写成“学会了校准”。第一轮机制表里 scale_calibration 与 control 在 k=0 同 Spearman，应读作排序可恢复。

## R1 真实预测冲突诊断

数据：`cross_literature_calibration/results/real_batched_64shot_7gpu_20260910/analysis/`。
五个 `predictions_seed_42..46.parquet`（各 18199 行）、`evaluation.parquet`、`calibration_pool.parquet`、`source_pool.parquet` 均在。

**缺失（不能补造）：** 没有 source-only / k=0 预测列。`source_pool` 只有 `observation_id, target_locus_id, y_true`，无特征。不能把其他汇总表里的“仅源域”行当成这一次的逐行 source-only。本文件夹只有 k=64。评定位点与校准/源位点不重叠。

这是已经见过的发现集再分析，不是新的确认性 TFM 证明。种子是同一 split 上的技术重复，不是独立生物任务。推断单位是 `target_locus_id`。

输出：`runs/conflict_diagnosis_64shot/`。

### 全局（与第一轮汇总一致）

五种子均值：target-only Spearman 0.7407 / MAE 0.1586；`in_context_policy` 0.6785 / 0.1975。`V_MAE=-0.0389`，`V_{-Spearman}=-0.0622`。五种子全部 target-only 更好。

位点 bootstrap（每种子 400 次，重采样 15416 个位点）：每个种子的 95% 区间都不跨 0，且 400/400 次 mixed 的 MAE 更差、Spearman 更低。负迁移不是行伪重复造成的。

### 位点内排序 vs 全局

15416 个位点中 12829 个只有 1 条评估行。可做位点内 Spearman 的只有 2449 个。这些位点上 mixed 排序更差的比例约 13–18%，位点宏平均 ΔSpearman 随种子变号（约 −0.08 到 +0.09）。全局 Spearman 下跌主要来自跨位点排序，不能说成“多数位点内部反转”。

随机对的顺序反转率：mixed 约 0.256，target-only 约 0.226；mixed 新引入的反转约 0.129。有额外排序损伤，但幅度小于全局 ρ 差所暗示的“全面反转”。

### 残差 / 尺度 vs 高区失效

按 y 分箱（五种子平均 ΔMAE = mixed−target）：

| y 区间 | 约 n/种子 | ΔMAE | 含义 |
|---|---:|---:|---|
| [0, 0.05) | 7700+ | −0.058 | mixed 更好 |
| [0.05, 0.20) | 2500 | −0.057 | mixed MAE 更好，Spearman 略差 |
| [0.20, 0.50) | 2500 | +0.044 | mixed 开始变差 |
| [0.50, 1] | 5500 | +0.216 | mixed 严重低估 |

低效率区存在正迁移。负迁移集中在高效率区的低估，不是全局单调尺度能解释的。位点分组 2 折仿射（只在 develop 位点拟合 y~pred，evaluate 位点计分）：mixed 的斜率约 1.28–1.30，校准后 Spearman 不变（仿射单调），MAE 没有变好（0.211→0.217）。因此不能把这次负迁移叫做“只需学会校准”。

### 是否少数位点？

约 47–50% 位点 mixed 的 MAE 更差，但位点 ΔMAE 中位数略负（多数位点 mixed 略好），均值被右尾拉正。超额 MAE 质量的约 48–53% 来自最差的 10% 位点，最差 1% 只占约 8–10%。是厚尾，不是“两三个位点毁掉全局”。

`ridge_adapter` 的 Spearman 五种子几乎同为 0.7086，不能把它当成 source-only。`mlp_finetune` 不稳定，最低到 0.07，不作结论。

## R2 机制实验（开发 / 评估种子分离）

配置：`configs/runner_round2.yaml`。输出：`runs/round2_mechanisms/`。

| 项 | 值 |
|---|---|
| 数据 | 半合成 ExtraTrees，不是生物、不是 TabPFN3 |
| n_source / n_target / n_groups | 280 / 400 / 200 |
| calib_fraction | 0.4 → 80 校准组 / 120 测试组 |
| N / B | 200 / 64 |
| 可行 k | 4, 16, 64（k=64 不超过校准组数） |
| 开发种子 | 0, 1, 2（只在这里选 min_gap） |
| 评估种子 | 3, 4, 5 |
| 机制 | control, scale_shift, local_reversal, support_gap |
| 方法 | always_source, always_target, fixed_blend, reliability_v1, reliability_v2, risk_compare |
| 作业 | 216 dev + 216 eval + 144 strength = 576 |
| min_gap | 开发集上 conflict 相对 target 的 MAE 损失 ≤0.02，保持 0.0 |

**可行性边界：** k=B=64 时协议仍强制 shots 占满上下文，源槽为 0。`always_source` 为 N/A。其他方法回退 target。这不是“k=64 学不会源”，而是预算被 shots 吃完。主比较看 k∈{4,16}；k=64 单独当作该边界。

### 评估种子，k∈{4,16}（源还能进上下文）

有用源 = control / scale_shift。冲突源 = local_reversal / support_gap。保留率：相对 always-source 的 MAE 损失 ≤0.02。抑制率：相对 always-target 的 MAE 损失 ≤0.02。

| 方法 | 有用源保留率 | 相对 source 的 MAE 损失 | 冲突源抑制率 | 相对 target 的 MAE 损失 | 有用 ρ | 冲突 ρ |
|---|---:|---:|---:|---:|---:|---:|
| always_source | 1.00 | 0 | 0.42 | +0.102 | 0.928 | 0.251 |
| always_target | 0.50 | +0.059 | 1.00 | 0 | 0.651 | 0.373 |
| fixed_blend | 0.75 | −0.077 | 0.58 | +0.187 | 0.902 | 0.334 |
| reliability_v1 | 0.50 | +0.059 | 1.00 | 0 | 0.651 | 0.373 |
| reliability_v2 | 0.50 | +0.035 | 1.00 | 0 | 0.673 | 0.373 |
| risk_compare | 1.00 | −0.112 | 0.67 | −0.057 | 0.921 | 0.310 |

risk_compare 是唯一同时做到“有用源几乎不丢、冲突平均 MAE 不差于 target”的方法。它没有在冲突上赢排序（ρ 0.310 < target 0.373）。低风险不等于机制识别正确。

评估集 k∈{4,16} 上 risk_compare 的 shot-CV 选择（每机制 6 job）：

| 机制 | source | affine_source | blend | target |
|---|---:|---:|---:|---:|
| control | 2 | 4 | 0 | 0 |
| scale_shift | 0 | 5 | 1 | 0 |
| local_reversal | 3 | 0 | 2 | 1 |
| support_gap | 2 | 0 | 1 | 3 |

有用源侧选择正确。局部反转经常留源——这是明确失效边界。覆盖不足随强度升高才更多选 target（sweep：support_gap strength 0.5 时 1/6 target，2.0 时 4/6 target）。

reliability_v1 在能用源时仍全部 `target_only`，与 always_target 同数。v2 只在 control / scale_shift 上出现 6 次 `calibrated_blend`，冲突上仍全退回。v2 减轻了量纲伪冲突，但阈值仍过于保守，不能完成“保留正迁移”。

### 强度扫描（评估种子，k=4/16）

- scale_shift：strength 0.5 与 2.0 上 always_source ρ 都是 0.928；risk_compare 保持 0.90–0.93，并常选 affine_source。纯尺度不是拒绝源的理由。
- support_gap：strength 2.0 时 always_source ρ 掉到 0.105；risk_compare 升到更常选 target，ρ 回到 0.47–0.86。弱覆盖缺口上选择器仍会留源。
- local_reversal：strength 0.5 与 2.0 都经常选 source，ρ 为负。shot-CV 看的是 shots 上的风险，局部反转区若没被 shots 覆盖就会漏检。

### 不声称

- ExtraTrees ≠ TabPFN3。
- 半合成机制 ≠ 实验室/文献差异。
- risk_compare 未在局部反转上可靠拒源，也未在冲突上赢 Spearman。
- oracle（事后看 query 标签选 source/target）只作离线参照，未进入策略。

## 未完成

- 没有新的 TabPFN3 / GPU / 远程作业。
- 没有逐行 source-only 真实预测，不能做 k=0 vs k=64 的位点配对。
- 没有合格的大候选同编辑便宜/贵面板；Sousa 仍是 16 条件单任务。
- 未把选择器接到真实跨文献特征（本机 source_pool 无特征）。
- 未做 B>k 的 k=64 源保留实验（需要 B>64 或允许 shots 不占满 B）。
- 统一宽表仍未物化；DLD1 仍封存。

## 本轮判断

在本机可做的范围内：真实跨文献 mixed 的负迁移是发现集上稳健的、位点 bootstrap 支持的现象，且与高效率区低估共存、与低效率区正迁移共存。永远回退 target-only 会丢掉低 y 的正迁移。v1 可靠度因为量纲和过保守阈值，在对照上就是永远回退。v2 修了量纲，仍然太保守。shot-CV 风险比较在半合成上能保留有用源并部分限制负迁移，但局部反转是失效边界。下一步若做确认性声明，需要新的冻结 split 和真正的 TFM 运行，而不是再扫这一次的发现预测。
