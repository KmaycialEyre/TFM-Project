# 交接：in-silico 多轮 BO 回放

负责人：孙熙然  
目录：`workspace/sunxiran/experiments/in_silico_bo/`  
状态：**可跑的计算协议，不是湿实验。** 任何人写结果时必须写 “historical replay / in-silico”，禁止写成 “我们做了多轮湿实验 BO”。

---

## 1. 这是什么

把已经有标签的 pegRNA 历史行当成「还没测」。每轮只揭开采集函数选出的 K 条，把真实效率写进 context，再选下一批。用来比较：

| 策略 | 做什么 |
|---|---|
| `oneshot` | 一开始就按当前信息一次选满总预算 |
| `random` | 每轮随机选 K 条 |
| `rule` | 每轮按简单几何启发式选（有 `pbs_length` / `rt_overhang_length` 列时用；否则用特征到均值的距离） |
| `bo` | 每轮：预测均值 + 不确定性 + 多样性 |

默认预算：5 轮 × 8 条 = **40**。协议冻在 `protocol.yaml`，看完曲线后不要改权重再挑最好看的那条。

当前代理模型是 **ExtraTrees**（sklearn），不需要 GPU，也不加载 TabPFN。这是为了别人能在笔记本上复现闭环。接上冻结 TabPFN3 + PolicyContext 是下一步，不是这一步。

---

## 2. 别人怎么跑

一律从**仓库根目录**执行。需要仓库已有依赖：`numpy`、`pandas`、`scikit-learn`、`pyyaml`、`pyarrow`（主环境 `uv sync` 已包含）。

### 2.1 先跑自带 demo（不需要内部数据）

```bash
python workspace/sunxiran/experiments/in_silico_bo/run_replay.py --demo
```

写出：

`workspace/sunxiran/experiments/in_silico_bo/output/demo/`

Demo 只用来确认程序能跑通。合成池上 BO 不必赢，不要拿这张表当科学结论。

### 2.2 跑检查（不依赖 pytest）

```bash
python workspace/sunxiran/experiments/in_silico_bo/tests/test_replay.py
```

有 pytest 时也可以：

```bash
PYTHONPATH=workspace/sunxiran/experiments/in_silico_bo \
  python -m pytest workspace/sunxiran/experiments/in_silico_bo/tests -q
```

### 2.3 用真实历史表回放

表必须是 CSV 或 Parquet，至少有：

| 列 | 必须 | 含义 |
|---|---|---|
| `candidate_id` | 是 | 唯一 ID |
| `y` | 是 | 已有实测效率；回放时对未选中的行保密 |
| 至少一个数值特征列 | 是 | 其余数值列都会当特征 |
| `locus_id` | 否 | 位点；没有则填 `locus_0` |
| `cell` | 否 | 细胞名 |

```bash
python workspace/sunxiran/experiments/in_silico_bo/run_replay.py \
  --input path/to/hela_or_a549_pool.parquet \
  --output-dir workspace/sunxiran/experiments/in_silico_bo/output/hela_seed42
```

**DLD1 行会被直接拒绝。** 不要解封，不要把 DLD1 放进这张表。

---

## 3. 输出怎么读

| 文件 | 内容 |
|---|---|
| `REPORT.md` | 四条策略的最终命中一览 |
| `curves.csv` | 每轮累积 `best_y` / `n_hits` / `hit_rate` |
| `selections.csv` | 每轮揭开了谁、真实 `y` |
| `context_log.csv` | 每轮结束后 context 里有谁 |
| `summary.csv` | 最后一轮摘要 |
| `manifest.json` | 协议版本、预算、细胞列表 |

评价用的命中阈值：若 `protocol.yaml` 里 `hit_threshold` 为空，则用**整池** `y` 的 0.75 分位。这是离线回放的 oracle 阈值，只用于画曲线，不进入选点。写进报告时必须写明。

---

## 4. 红线（跑之前读完）

1. 未选中的 `y` 不能进代理模型。代码里 context 和 query 的 ID 不允许重叠。  
2. 选过的点必须离开待选池，不能用自己的标签评自己。  
3. DLD1 密封。  
4. 看完 `curves.csv` 后不要回头改 `beta` / `lambda_div` / 轮次再重跑「挑最好的」。要改协议就升 `version`，旧结果作废。  
5. 这不是 Fig. 1 主榜，也不是配对湿实验。

---

## 5. 下一步该谁做什么

交接给接下 BO 的人，建议按这个顺序，不要并行乱改协议：

1. **接真实 HeLa / A549 历史 query 表**  
   从 `formal_v1` 的拆分和特征宽表做一张符合上面 schema 的 pool。只读已公开/已授权的历史标签。不要碰 DLD1。

2. **把 ExtraTrees 换成冻结 TabPFN3**  
   接口保持 `fit(X, y, ids)` / `predict(X, ids) -> (mean, std)`。  
   context 构造继续用已冻结的 PolicyContext（64-shot + 936 行 HEK293T，总 1000 行）。  
   不确定性优先用 TabPFN 回归的预测分布；不要为了 BO 微调权重。

3. **固定对照不变**  
   同一总预算下必须保留 oneshot / random / rule / bo。缺对照的图不要当主结果。

4. **湿实验仍按配对方案，不按这个回放**  
   真湿实验最小单元仍是 3 位点 × 8 候选 × 3 重复。BO 回放不能代替它。

---

## 6. 代码地图

| 路径 | 职责 |
|---|---|
| `protocol.yaml` | 冻结预算和采集权重 |
| `run_replay.py` | 别人要跑的唯一入口 |
| `insilico_bo/data.py` | 读表、demo 池、DLD1 拒绝 |
| `insilico_bo/surrogate.py` | ExtraTrees 均值 / 树间标准差 |
| `insilico_bo/acquisition.py` | `ŷ + βσ + λ·diversity` 贪心组批 |
| `insilico_bo/strategies.py` | 四条策略 |
| `insilico_bo/replay.py` | 揭标签、追加 context、防泄漏检查 |
| `insilico_bo/metrics.py` | 累积命中 |
| `insilico_bo/report.py` | 写 CSV / REPORT |
| `tests/test_replay.py` | 预算、去重、DLD1、context 不泄漏 |

---

## 7. 和主项目的关系

- 主结果仍是八细胞 64-shot、TabPFN3-Policy、宏平均 Spearman 0.757。  
- 本目录只回答：「同样 40 次测量，滚动选点是否比一次选完更早命中高效候选」。  
- 共享代码继续放在 `src/tfm_pe/`，这里不要复制生成器或 TabPFN 包装。

有问题先看 `protocol.yaml` 和本文件，再改代码。
