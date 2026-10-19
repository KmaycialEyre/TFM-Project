# n-shot 作用路径审计

日期：2026-09-13。代码引用相对于仓库根 `/Users/sunxiran/meeeee/research/tfmgeneedit`。
本文件只描述**实际进入模型的输入**，不把注释或愿望当路径。

## 1. 跨文献当前路径（feature-only 检索）

文件：`workspace/xudongran/experiments/cross_literature_calibration/context_builder.py`。

检索：

- `exact_neighbors(source, queries)` 只用特征欧氏距离（约 L31–42）。
- `source_indices` 的 probe 邻域注释写明 “Feature-only anchors … (no target evaluation labels)”（约 L92–94）。
- `y_source` 只用于 floor 的标签分位排序（L71–75），**不**进入 query/shot 邻域距离。
- 因此：**纯改 shot_y、不改 shot_X，检索 ID 不应变。** 这是 P1 的零效应检查，不是校准效应。

组装：

- `arrays` 把源行与 `probe_x/probe_y` 纵向拼接（L99–103）。
- 查询本身无标签；查询是另一路 `predict` 的 X。
- **没有** source/shot/query 域标记列。

配额 `compute_quota(k, total=1000)`（L19–28），要求 `0 <= k < total`：

| k | 源行 | shot | floor | query NN | joint anchors | B |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1000 | 0 | 300 | 700 | 0 | 1000 |
| 4 | 996 | 4 | 249 | 558 | 189 | 1000 |
| 16 | 984 | 16 | 246 | 552 | 186 | 1000 |
| 64 | 936 | 64 | 234 | 528 | 174 | 1000 |

k=B 被公式拒绝。第二轮 k=B 空源不能再解释成冲突识别。

预测：`run_calibration.py` 的 `infer_policy` 把每个评估行的独立上下文送给 `create_pair_model` → `TabPFN3ContextBatchRegressor.predict_pairs`。同一 k 的 shots 来自该 seed 的校准顺序前缀（`order[:k]`），标签是目标真值。**没有**把 “这些行是给下面查询定标的” 写成模型输入。

`numeric_clean.py` 在全有限数值时替换 TabPFN 的 `clean_data`：被推断为类别的列会按**当前上下文**的 unique 值重编码。这是真实预处理路径。本轮主实验的 0/1 marker 若被当成类别，编码依赖该 context 的取值集合；正式表使用默认推断，不私改包内归一化。

`models.py::create_pair_model` 拒绝非 `cuda:0-7` 设备（L42–43）。这是**旧实验封装**，不是官方 `tabpfn.TabPFNRegressor` 的本机能力。

`prepared.npz` 只在服务器运行目录；本机分析 parquet 无特征。已有逐行预测不能回答新的 shot_y / marker 干预。

## 2. 旧跨细胞 PolicyContext（X+y joint）

`retrieval/policy_context.py` 与 `policy_context_per_query.py`：

- 查询邻域：只在 `source_x` 上 KNN（feature-only）。
- shot 邻域：`source_joint = [X, w*(y-μ)/σ]`，`shot_joint` 同样拼接标准化 **shot_y**（policy_context.py 约 L122–159）。
- 缓存签名包含 `shot_y`。改 shot_y 会改 shot 检索集合。
- `test_labels_used: False`，`shot_labels_used: True`。
- 仍无 query-domain 列。查询是无标签 X。

**不能**把这套检索与跨文献 feature-only 当成同一算法，也不能把两套检索差解释成校准效应。P1 对 joint 路径单独做 y_retrieval × y_prediction 的 2×2。

## 3. 正式 F1 编码

`pipelines/generator_ranker/feature_encoding.py`：73 列原始 F1 → 107 列数值。不含 `source_study`，不含 query-relative domain marker。本轮 marker 是单独实验契约，不改旧 F1。

## 4. cheap→expensive 应用封装

`cheap_to_expensive_optimization/strategies.py`：cheap 行 marker=0，已测 expensive 行 marker=1，查询在 `models.py` / `tabpfn3_surrogate.py` **固定再接 1**。

- 有“有标签上下文 vs 无标签查询”，也有 cheap vs expensive 列。
- **从不**做 query_swap、random_marker、consistent_recode。
- `TabPFNInContextSurrogate` 在 import 失败时**静默**落到 ExtraTrees（models.py L132–141）。本轮禁止这条降级。
- `tabpfn3_surrogate.py` 再次要求 CUDA，查询永远标 1。

因此：应用封装证明“有人曾经把 0/1 列拼进去”，**不**证明模型把 n-shot 识别为对下面查询的定标证据。

## 5. 第二轮 v2 方法

`unipe/methods_v2.py` 的 ExtraTrees 混合 / shot-CV 选择器回答的是“用不用源”，不是“TFM 是否绑定 shot 与 query 的域关系”。本轮暂停继续堆可靠度。

## 6. 本机官方 TabPFN 接口（与旧 CUDA 封装分离）

已检查，**未下载**：

- `tabpfn==8.0.8` 在 `ai_env_1` / `aipy`
- 权重 `/Users/sunxiran/Library/Caches/tabpfn/tabpfn-v3-regressor-v3_default.ckpt`（约 233MB）
- `torch` 2.11.0；本机 MPS 可用，CUDA 不可用
- 官方构造函数接受 `device='cpu'|'mps'|'auto'` 与显式 `model_path`
- 离线 CPU smoke：32+4 上下文、8 查询、`n_estimators=1`，约 1.0s，预测有限

旧 `tfm/tabpfn3.py` 只允许 `cuda:4-7`，不能用来断言本机不能跑 TFM。

## 7. 本轮实验装置如何固定路径

`unipe/nshot/`：

- 检索与预测器拆开；同 k 冻结源 ID、shot_X、query_X、顺序。
- feature-only 函数签名不接收 shot_y。
- 预测缓存键包含 `X_ctx, y_ctx, X_query`；改 shot_y 必须失效。
- marker 作为最后一列进入 `fit/predict`；`blind_concat` 无此列。
- TabPFN 失败则 `BackendUnavailable`，不换成 ExtraTrees。

## 8. 仍缺的真实 PE 路径

本机没有跨文献 `prepared.npz` 的 X。不能在真实 DeepPrime→PRIDICT2 行上做新的 shot_y 或 marker 干预。旧预测文件只是已完成推理的输出。

第三轮正式矩阵已用本节第 6 条的官方接口在 CPU 上跑完（`runs/round3_nshot/`，约 99s）。feature-only 零效应检查通过。X+y joint 的 Jaccard 因源库大小等于 N 而是空话，不能用来描述旧跨细胞检索。
