# 第三轮协议：n-shot 域绑定（冻结）

冻结时间：2026-09-13，在机制实验开跑前写入。执行模型：Cursor Grok 4.6。
本文件之后不得按评估结果改 marker 编码、校准超参或干预定义。新增对照必须新开 run 目录。

## 问题分层（不要混为一谈）

1. 预测是否对 shot 标签敏感。
2. 模型是否利用 shot 与 query 的同域关系。
3. 这种关系是否变成未见候选上的正确校准或条件依赖适配。

预测随 shot 改变 ≠ 模型把 n-shot 识别为对下面目标查询的定标证据。

## 不做什么

- 不继续堆叠第二轮可靠度选择器。
- 不覆盖前两轮 `runs/`，不 commit/push，不读 DLD1，不下载大模型，不升级依赖，不启动远程/GPU 大作业。
- ExtraTrees/Ridge 只验证装置或作标明的工程对照，不得回答 TabPFN 是否理解域偏移。
- `source_study` 仍禁止进入正式 F1。本轮 query-relative domain marker 是**单独实验契约**。
- 已有逐行 64-shot 预测不能替代新输入上的新推理。本机 `prepared.npz` 不存在，真实 PE 的 X 干预本轮不跑。

## 作用路径（摘要，细节见 NSHOT_PATHWAY_AUDIT.md）

| 流水线 | 检索 | 预测器输入 | 域标记 |
|---|---|---|---|
| 跨文献当前 | feature-only anchors（shot_y 不进距离） | 源行 + shot 行拼接；查询无标签 | 无 |
| 旧跨细胞 PolicyContext | 查询邻域 feature-only；shot 邻域 X+y joint | 源行 + 强制 shots | 无 query-domain 列 |
| cheap→expensive 应用封装 | 不检索，整池 cheap + 已测 expensive | X 后接 0/1 列；查询固定标 1 | 有，但从不做 query_swap |
| 旧 `tabpfn3.py` / `create_pair_model` | — | 官方 TabPFN fit/predict | 设备硬编码 CUDA，不是本机能力的全部 |

跨文献 `compute_quota(k, B=1000)` 要求 `k < B`。k=4/16/64 时源行数为 996/984/936，shot 为 k，总预算 1000。禁止再把 k=B 空源解释成冲突识别。

## 预算曲线（必须分开报告）

- **growing**：固定源行数 `N=32`，`B=N+k`。k 增加时总预算增加。
- **fixed_B**：固定 `B=48`，`N=B-k`。只对 `k∈{4,16}`。k=64 需要 `B>64`，本轮小矩阵不自动扩到 k=64，除非 TFM smoke 单次预测 <30s 且内存正常。

同 k 的主对照冻结：相同源 ID、shot_X、query_X、行数、行顺序、随机状态。只改被点名的干预（shot_y 或 marker）。

## P1 干预（shot_y，固定上下文）

1. `original`：正确目标 shot_y。
2. `permute_shot_y`：只在 shots 内置乱 y，边际不变。
3. `source_pseudo`：用**仅源上下文**模型对 shot_X 的预测替换 shot_y（不用查询真值）。
4. `shift_plus` / `shift_minus`：全部 shot_y ±ε。
5. `one_shot_plus` / `one_shot_minus`：只扰动第 0 个 shot ±ε。
6. 参考：`source_only`、`target_only`（上下文规模不同，不是单因素严格干预）。

ε 预注册为 **0.05**（合成标签设计在大约 [0,1] 量级）。有限差分 `J[j,i]=(pred_j(y_i+ε)-pred_j(y_i-ε))/(2ε)`。非零 J 不是理解证明。

检索拆解：

- feature-only：纯 shot_y 干预的检索 ID 必须不变（零效应检查）。
- X+y joint：2×2（y_retrieval × y_prediction），报告检索集合 Jaccard。

## P2 域绑定（最重要）

构造 `p_A(x)=p_B(x)`，`y_A=f(x)`，`y_B=a f(x)+b` 或局部反转。评估器同时持有同一 `query_X` 上的 y_A 与 y_B。特征分布本身不编码域身份。

同数值、同预算、同随机状态比较：

| 条件 | source marker | shot marker | query marker |
|---|---|---|---|
| `blind_concat` | 无列 | 无列 | 无列 |
| `correct_binding` | 0 | 1 | 1 |
| `query_swap` | 0 | 1 | 0 |
| `random_marker` | 与真域无关的 Bernoulli(0.5)，按行、种子固定 | 同左 | 同左 |
| `consistent_recode` | 1 | 0 | 0 |
| `explicit_calibration` | 无标记；源模型 + 只在这些 shots 上拟合的仿射 | — | — |

`target_only` 单列。校准超参只在开发 episodes 上看一眼后冻结：仿射用普通最小二乘，无额外网格。

标记必须在拼接后进入模型输入。二元标记是类别关系，0/1 数值编码不保证被正确利用；主实验用最后一列连续 0/1，并声明 `categorical_features_indices` 变体若未跑则记 missing。

禁止：只给 shots=1、全部 query=0 还称正确关系。

顺序控制：同步重排 context 的 X/y/marker；比较 shots 放末尾 vs 打散。

## P3 机制

预先冻结：`none`（无偏移）、`scale`（a=0.40, b=0.15）、`local_reversal`（x0>0 时取 1-f）。`support_gap` 只作适用边界，不默认进评估矩阵。

开发 episodes/种子：`10,11,12`。评估：`20,21,22`。不复用第二轮评估种子 3,4,5 作新确认。

评价：源结构是否保留；目标修正方向/幅度/范围；query 归属能否切换函数；无偏移是否误伤；是否越出 shot 邻域；不同 shot 抽样的失败率。

标签置乱仍可能携带整体尺度。纯平移上 Spearman 不变是数学性质，不证明学会了校准。

## 后端决策

1. 先探测本机已安装 `tabpfn==8.0.8` 与 `/Users/sunxiran/Library/Caches/tabpfn/tabpfn-v3-regressor-v3_default.ckpt`。
2. 使用官方 `TabPFNRegressor(model_path=该文件, device=cpu|mps, n_estimators=1)`，`HF_HUB_OFFLINE=1`，禁止下载。
3. 旧封装 CUDA-only **不是**本机能力的结论；本轮 adapter 不得自动降级到 ExtraTrees。
4. 首轮 smoke：32 源 + 4 shot + 8 query，单 worker。若 >120s 或内存异常，停止扩张 TFM 矩阵，装置与测试继续。
5. 不可用则报告「TFM 机制实验未运行」，表格空着，不拿 Ridge 填正式 TFM 格。

## 决策标准（预先写下）

- **敏感**：同查询 |Δpred| 中位数 > 0.01，或 Jacobian 列范数中位数 > 0.05。
- **归属特异**：`query_swap` 相对 `correct_binding` 更接近 y_A（MAE_A 下降）且相对 y_B 变差。
- **正确适配**：`correct_binding` 的目标 MAE 低于 `blind_concat` 与 `random_marker`，且无偏移机制上不比 blind 差超过 0.02 MAE。
- **推广**：未见 query 中，距最近 shot 的特征距离大于 shots 中位两两距离的那些点，目标 MAE 仍低于 blind。

任一标准未满足就写未满足，不改定义去凑。
