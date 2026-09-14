# 第三轮结果：n-shot 域绑定

记录时间：2026-09-13。执行模型：Cursor Grok 4.6。
项目根：`/Users/sunxiran/meeeee/research/tfmgeneedit`。Git：`13aaf28` dirty。未 commit、未 push。
协议先冻结于 `ROUND3_NSHOT_PROTOCOL.md`。本文件只写实际数字、路径、未运行项。不按评估结果改干预定义。

科学类别：**官方 TabPFN 8.0.8 + 已缓存 v3 regressor 权重**，`device=cpu`，`n_estimators=1`，`HF_HUB_OFFLINE=1`。不是 ExtraTrees，不是旧 CUDA `create_pair_model`。合成输入；本机无跨文献 `prepared.npz`，真实 PE 的 X 干预未跑。

## 实际命令

```bash
cd /Users/sunxiran/meeeee/research/tfmgeneedit
EXP=workspace/sunxiran/experiments/unipe_domain_unification

/Users/sunxiran/bin/aipy $EXP/scripts/run_tests.py
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_XET=1 \
  /Users/sunxiran/bin/aipy $EXP/scripts/run_round3_nshot.py
/Users/sunxiran/bin/aipy $EXP/scripts/analyze_round3_nshot.py
```

输出只写入 `runs/round3_nshot/`。未覆盖前两轮目录。

## 测试与装置

`scripts/run_tests.py`：第三轮装置测试并入后 **55 passed**（含隐藏查询标签、marker 对齐、X/y/marker 同步重排、固定源 ID/预算、shot_y 缓存失效、feature-only 不读 shot_y、伪 shot 只来自源预测、TabPFN 禁止 ExtraTrees 降级）。

Ridge 装置冒烟目录：`runs/_round3_apparatus_test/`。科学类别是工程对照，不进下面正式表。

## 后端身份

| 项 | 值 |
|---|---|
| 包 | `tabpfn==8.0.8` |
| 权重 | `/Users/sunxiran/Library/Caches/tabpfn/tabpfn-v3-regressor-v3_default.ckpt`（233289807 bytes） |
| torch | 2.11.0；探测时 MPS 可用，CUDA 不可用；正式矩阵用 CPU |
| smoke | 有限预测，约 1s |
| 墙钟 | 98.5 s |
| 开发种子 | 10, 11, 12 |
| 评估种子 | 20, 21, 22（不复用第二轮 3,4,5） |
| P1 逐查询行 | 1728（评估 predictor 路径 672） |
| P2 逐查询行 | 2160（评估 1152） |
| `tfm_question_answered` | true（范围：合成机制，不是真实 PE） |

记录：`runs/round3_nshot/{backend_probe,run_record,summary,quotas,decisions}.json`。

## 预算（分开报告）

| 曲线 | k | N 源 | shot | B |
|---|---:|---:|---:|---:|
| growing | 4 | 32 | 4 | 36 |
| growing | 16 | 32 | 16 | 48 |
| fixed_B | 4 | 44 | 4 | 48 |
| fixed_B | 16 | 32 | 16 | 48 |
| 跨文献公式（未在本机重跑） | 4/16/64 | 996/984/936 | 4/16/64 | 1000 |

k=16 时 growing 与 fixed_B 数值重合（都是 N=32、B=48）。k=64 按冻结配置未跑。

## 检索路径（流水线，不是校准效应）

评估与开发共 24 条检索记录：`feature_only_ids_stable=true`。纯改 shot_y 不改检索 ID，零效应检查通过。

`xy_joint` 在 permute shot_y 后 Jaccard 全为 1.0。**这是空话检查**：生成的源库大小等于 `n_source`，取回集合就是全集。不能据此说旧跨细胞 X+y 检索对标签不敏感。2×2（y_retrieval × y_prediction）在本小矩阵上未形成真子集。

检索距离计算出现过 float 溢出警告；选出的 ID 仍填满配额。未当作检索失败。

## P1：固定上下文，只改 shot_y

机制仅 `scale`。无域标记。上下文 = 源行 + shot 行。查询是无标签 X。

逐查询：`runs/round3_nshot/p1_queries.csv`，分册 `p1_queries_{dev,eval}.csv`。
Jacobian（k=4）：`jacobian_scale_{dev,eval}_s*_k4_{growing,fixed_B}.npy`。

### 评估集：对 original 的 |Δpred| 中位数

先看分曲线，再看合并。协议阈值：中位 |Δpred| > 0.01，或 Jacobian 列范数中位数 > 0.05。

| 曲线 | k | permute | shift+ | shift− | one+ | one− | source_pseudo |
|---|---:|---:|---:|---:|---:|---:|---:|
| growing | 4 | 0.0022 | 0.0058 | 0.0069 | 0.0012 | 0.0013 | 0.0115 |
| fixed_B | 4 | 0.0028 | 0.0021 | 0.0028 | 0.0008 | 0.0008 | 0.0045 |
| growing = fixed_B | 16 | 0.0229 | 0.0150 | 0.0212 | 0.0023 | 0.0032 | 0.0525 |
| 评估合并 | 4+16 | 0.0065 | 0.0082 | 0.0088 | 0.0013 | 0.0020 | 0.0150 |

评估 Jacobian：6 个文件的列范数中位数再取中位 = **0.088 > 0.05**。最大 |J| 约 0.06–0.28。

**敏感：满足。** 主要来自 Jacobian 与 k=16 / `source_pseudo`。k=4 的 permute 与 ±ε 平移单独都低于 0.01。

方向：`shift_plus` 的 mean Δ 为正，`shift_minus` 为负。ε=0.05 时 k=16 的 mean Δ 约 +0.015 / −0.020，增益远小于 1。非零 J 不是“理解”证明。

### 无标记拼接停在哪一侧

评估 `scale`，`original`（源 y_A + 真目标 shot_y，无 marker）：

| 曲线 | k | MAE_A | MAE_B | 参考 source-only MAE_A / MAE_B | 参考 target-only MAE_B |
|---|---:|---:|---:|---|---:|
| growing | 4 | 0.0193 | 0.1235 | 0.0127 / 0.1325 | 0.0559 |
| fixed_B | 4 | 0.0194 | 0.1614 | 0.0139 / 0.1648 | 0.0795 |
| k=16 | 16 | 0.0630 | 0.1162 | 0.0164 / 0.1629 | 0.0164 |

无标记时，混合上下文接近 y_A，远离 y_B。k=4 几乎等于 source-only。k=16 对 A 的误差升到 0.063，对 B 仍是 0.116，而 target-only 已到 0.016。

`source_pseudo`（shot_y ← 仅源模型在 shot_X 上的预测，不用查询标签）在 k=16 上 MAE_A=0.015、MAE_B=0.164，回到 source-only。真目标 shot 标签在无标记拼接里有弱拉力，远不是定标。

`permute_shot_y` 在 k=16 上 MAE_B=0.103（略优于 original 的 0.116），MAE_A=0.079。置乱配对仍保留 y_B 的边际尺度。这是“用了标签分布”，不是“用了 X–y 对应”。

## P2：域标记绑定（评估种子 20/21/22）

逐查询：`runs/round3_nshot/p2_queries.csv`。汇总：`p2_summary.csv`、`decisions.json`。
P2 预算是 growing：N=32，B=36/48。每格 n=24（3 seed × 8 query）。

### 尺度偏移 `y_B=0.40 f(x)+0.15`

| 条件 | k=4 MAE_B | k=4 MAE_A | k=16 MAE_B | k=16 MAE_A | k=4 ρ_B | k=16 ρ_B |
|---|---:|---:|---:|---:|---:|---:|
| blind_concat | 0.1235 | 0.0193 | 0.1162 | 0.0630 | 0.985 | 0.978 |
| random_marker | 0.1257 | 0.0209 | 0.1176 | 0.0628 | 0.983 | 0.977 |
| query_swap | 0.1320 | 0.0134 | 0.1624 | 0.0184 | 0.987 | 0.988 |
| correct_binding | 0.0396 | 0.1197 | 0.0121 | 0.1743 | 0.923 | 0.985 |
| consistent_recode | 0.0361 | 0.1246 | 0.0093 | 0.1727 | 0.938 | 0.983 |
| correct_binding_shuffled | 0.0435 | 0.1181 | 0.0110 | 0.1724 | 0.923 | 0.982 |
| explicit_calibration | 0.0127 | 0.1459 | 0.0077 | 0.1793 | 0.988 | 0.989 |
| target_only | 0.0559 | 0.1771 | 0.0164 | 0.1793 | 0.670 | 0.949 |

预注册：

- **归属特异**：query_swap 相对 correct 更接近 y_A，且相对 y_B 变差。k=4 与 k=16 **都满足**。query_swap 的 MAE_B 甚至差于 blind（把查询标成源域，比不标更糟）。
- **正确适配**：correct MAE_B 低于 blind 与 random。k=4：0.040 < 0.124 与 0.126；k=16：0.012 < 0.116 与 0.118。**满足**。
- Spearman 在所有有源上下文的条件上都很高。尺度是正仿射，排序几乎不可辨识校准。这是命题 1 / 第二轮更正，不是学会了校准的证据。MAE 才分开条件。

`consistent_recode`（源=1，shot/query=0）与 `correct_binding` 同侧、同量级。模型用的是相对关系，不是“1”这个数字。打散行顺序的中位 |Δpred|：k=4 为 0.0057，k=16 为 0.0027。不是“shot 必须在末尾”。

`explicit_calibration`（源模型 + 只在这些 shots 上的 OLS 仿射）在尺度上最好。全局仿射本就是生成过程。它证明装置能表达正确校准，**不**等于 TabPFN 内部已经做了同一件事；TabPFN + 正确标记已经接近这条显式基线。

### 无偏移 `y_B=f(x)`

| 条件 | k=4 MAE | k=16 MAE |
|---|---:|---:|
| blind_concat | 0.0136 | 0.0156 |
| correct_binding | 0.0185 | 0.0154 |
| random_marker | 0.0145 | 0.0170 |
| query_swap | 0.0134 | 0.0155 |
| target_only | 0.1356 | 0.0221 |

correct − blind：k=4 为 +0.0050，k=16 为 −0.0002。**误伤 ≤ 0.02，满足。**  
此时 y_A=y_B，归属特异标准在数学上不能同时“更近 A 且更差 B”。该格记 **N/A**，不记失败。k=4 的 correct 略差于 blind，未过“优于 blind/random”，但这不是无偏移的预注册门槛。

target-only 在无偏移 k=4 上很差（0.136）：4 个带噪 shot 不如 32 个同源源行。

### 局部反转 `x0>0 → 1-f`

| 条件 | k=4 MAE_B | k=4 MAE_A | k=16 MAE_B | k=16 ρ_B |
|---|---:|---:|---:|---:|
| blind_concat | 0.1551 | 0.0204 | 0.1723 | −0.142 |
| random_marker | 0.1540 | 0.0190 | 0.1757 | −0.155 |
| query_swap | 0.1559 | 0.0132 | 0.1900 | −0.215 |
| correct_binding | 0.1459 | 0.1042 | 0.1096 | 0.466 |
| consistent_recode | 0.1408 | 0.0985 | 0.1140 | 0.418 |
| explicit_calibration | 0.1303 | 0.1774 | 0.1486 | 0.398 |
| target_only | 0.1220 | 0.1898 | 0.1499 | 0.490 |

归属特异：**满足**（swap 更近 A、更差 B）。  
correct 低于 blind 与 random：**字面满足**，k=4 的 MAE 优势很小（0.146 vs 0.155/0.154）。k=4 上 target-only 更好（0.122）。k=16 上 correct 的 MAE_B=0.110，优于 target-only 0.150 与 blind 0.172，ρ_B 从负值转到 +0.47。

显式全局仿射修不好局部反转：k=16 的 affine MAE_B=0.149，差于正确标记。这是机制分界，不是调参失败。

## 推广（未见、远离 shot 的 query）

预注册：距最近 shot 的 L2 大于 shots 两两距离中位数的那些点，目标 MAE 仍低于 blind。

| 机制 | k | n_far / n | far MAE_B correct | far MAE_B blind | 判定 |
|---|---:|---|---:|---:|---|
| scale | 4 | 2 / 24 | 0.022 | 0.152 | 点上优于 blind；**n=2** |
| scale | 16 | 0 / 24 | — | — | 无远点，**未检验** |
| local_reversal | 4 | 2 / 24 | 0.160 | 0.274 | 同左 |
| local_reversal | 16 | 0 / 24 | — | — | 未检验 |
| none | 4 | 2 / 24 | 0.023 | 0.020 | 略差；无偏移 |

k=16 把特征空间铺满后没有“远点”。**推广标准证据不足**，不写成已推广。

## 预注册总表（只评评估种子）

| 标准 | 判定 | 说明 |
|---|---|---|
| 敏感 | **满足** | Jacobian 列范数中位 0.088；source_pseudo 合并中位 \|Δ\|=0.015。k=4 无标记 permute/平移单独不达 0.01 |
| 归属特异 | **在 scale 与 local_reversal 满足** | query_swap → y_A，且相对 y_B 变差。none 为 N/A |
| 正确适配（相对 blind/random） | **scale 满足；local_reversal 字面满足、k=4 很弱** | 尺度上正确标记接近显式仿射并优于 target-only；局部反转 k=4 仍不如 target-only |
| 无偏移误伤 ≤0.02 | **满足** | +0.0050 / −0.0002 |
| 远点推广 | **不足** | k=4 只有 2 个远点；k=16 零远点 |

## 分层结论（不要混）

1. **预测对 shot 标签敏感。** 无标记拼接里，敏感弱；k=16 与 Jacobian 才清楚。方向对，幅度远小于标签平移。
2. **模型能利用 shot–query 同域关系，但必须把关系写进输入。** 无列时混合预测钉在源函数。正确或一致重编码的 0/1 列把预测切到目标函数。随机列 ≈ 无列。query 标错域则回到源函数。
3. **这是否变成未见候选上的正确校准/条件适配，取决于机制。** 全局尺度：是，且可被 shots 上的显式仿射赶上或超过。局部反转：有排序与部分 MAE 改善，k=4 不完全，不能用仿射代替。远离 shot 的推广未建立。

预测随 shot 改变 ≠ 已经把 n-shot 认成对下面查询的定标证据。本轮里，**定标是被 marker 契约启用的，不是被无标记拼接自发识别的。**

## 数学连接（简短）

预测写成 \(f(x\mid D_{\mathrm{source}},T_{\mathrm{target}},d_{\mathrm{query}})\)。若两个查询域在同一 \(x\) 上要求 \(y_A\neq y_B\)，而输入表格不含 \(d_{\mathrm{query}}\)，则不存在同时对两域都正确的确定预测器。这是输入不可区分，不是 TabPFN 无能的证明。真实 PE 可能有间接域线索；本合成刻意去掉了那些线索。

## 未运行 / 不得补格

- k=64（冻结配置未列入；smoke ~1s，事后不加）
- `support_gap` 正式评估（只作适用边界）
- `categorical_features_indices` 标记变体（记 missing）
- 真实 DeepPrime→PRIDICT2 的 X / shot_y / marker 新推理（本机无 `prepared.npz`）
- 旧 CUDA `create_pair_model`
- ExtraTrees/Ridge 填 TFM 格（禁止；装置测试另计）

运行日志有 TabPFN 自带的 PostHog “queue is full”，与科学结果无关。

## 开发集

开发种子 10/11/12 的方向与评估一致：scale 上 correct/recode 远好于 blind/random；query_swap 近 A；none 误伤小；local_reversal 在 k=16 才明显。超参未按评估改。仿射保持普通最小二乘。
