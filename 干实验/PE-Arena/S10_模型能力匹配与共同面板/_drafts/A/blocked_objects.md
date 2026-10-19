# blocked_objects（S10 Agent A）

- 日期：**2026-09-30**。`protocol_id=PROT.S08.draft`。`eligibility_version=ELIG.S10.model.v0`。
- **decision：提案 / 未验证。** 阻断写进专项或保持空交集，不放宽主面板，不缩小 S09 基准本体。

## Diverse 保守完整窗口 B1

- S09 阻断包 `BM.S09.cand.Diverse.B1/v0`：`n_groups_ge2=0`，`metric_defined=false`。
- 组数 **0**，选优指标与随机闭式**无定义**。k=1,3,5 全是不适用，禁止 `min(k,N_g)`。
- **不得放宽侧翼。** S09 未重解析大表；本步也不解析 xlsx 凑组。
- 不因此抹掉 S06 对 Diverse B2／B3 的可直接纳入**资格词**；那两行未物化，只作 citation 面板，不是共同未见，也不是已验收 N。
- HEK 与 K562 可带背景分列，**不得**合并成一次观测，**不得**校正掉细胞。`batch_corrected: false`。B3 **不是**净效应已证明。

## MinsePIE 不进 B1／B2 面板

- 只能进 INS 专项：`PAN.S10.special.INS.MinsePIE.results`（**40436**）与 `.screendata`（**27362**）。
- **禁止**把 40436 与 27362 相加当一个 N，也禁止把 `sealed_truth` 67798 写成已验收样本量。
- 两视图 `decision_unit_id` 字符串重叠 **27362**；重叠 id **不得**塌缩成一个对象。
- 标准化／z／仿射进绝对率：未拟合，不冻乘数。HAP1 ≠ 原代 T。
- 不进 `PAN.S10.common.prequalified.v0`，不进 B1／B2 专项。

## ClinVar 不进 PRIDICT2 的新监督或共同未见面板

- S06 `EL.DP.CV.B2.P2UNSEEN`：**当前不合格**。S03 R015 复用边永久不是共同未见。
- 来源内 R0／`EL.DP.CV.B2.SOURCE` 可以是**另一张回放面板**（`PAN.S10.r0.source_internal.not_common_unseen`），**不是**共同未见。
- Feat8 未进目录、未拷贝。不得与 D16／Diverse 做共同 MAE。

## TP53 单基因；见到多候选组 ≠ B1 已成立

- B1 `match_state` 仍是**需确定性恢复**。本步 unfiltered 观察到 3850 组、3740 组 `N_g≥2`，仍不是已验收 N，不是已开放主分析。
- 不支持全基因组代表性。
- 启发式 74 nt ≠ DeepPrime WT74。TP53×DeepPrime 原因是 **`required_missing`**，不是 `data_missing`，也不是把整个任务划出能力外。禁止 hg38 补侧翼。
- 公共 Tm 不替换原生 Tm。`public_Tm_injected=false`。

## backsub 不是新实验

- unfiltered 86022 与 backsub 84657 共享测量关系。backsub **不**因为多一份对象进入共同面板。
- 禁止一个进训练、一个进最终查询。禁止与 unfiltered 混组。

## HEK 与 K562

- 可带背景分列，不得合并成一次观测，不得校正掉细胞。
- B3 不是净效应已证明。`batch_corrected: true` 禁止。

## 455 行 WT_sensor 缺失

- R1 unfiltered：455 行 `WT_sensor` 为 Python `None`（`astype(str)` 后为 `"None"`），`in_design=false`，`wt_sensor_len` 空。
- 三重复 B2 观察 **1365** 行，S09 eligibility 为**当前不合格**，**不进** B1 组，**不进**合法传感器池。
- **不要填序列。** 长度 60 的合法传感器是 112876 行（model_inputs 口径），仍不是 WT74。
- 例：`obs.TP53.D16.R1.unfiltered.peg_20761`。

## 其它硬默认（阻断误用）

- 两种零分列：`AMB.DP.ZERO` ≠ `BLK.TP53.ZERO`。`peg_0` 不是实测零。
- Feat8／D16／Diverse 禁止共同 MAE，不得进同一绝对误差面板。
- PBS=13。Easy-Prime 四行组件 ≠ 四个候选。
- PE3 是背景；ngRNA 是 B7。
- Track A/B ≠ B1–B7 ≠ B-data/B-method/B-feature。
- 缺权重 = `asset_unavailable`，不得变成能力外。
- 工程试跑三人组不是正式母集。
- 普查 12445、3740、3054、56/56/54 仍是观察或风险索引。
