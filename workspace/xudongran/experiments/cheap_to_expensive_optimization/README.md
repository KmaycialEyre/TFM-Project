# 便宜细胞先验加速贵细胞基因编辑优化实验包 ($Q_{accel}$)

> **交接对象**：徐东冉（服务器 `aietheia` 运行）  
> **协议版本**：v1.0  
> **科学定位**：从传统的无位点重叠跨细胞排序 ($Q_{rank}$)，转向临床/湿实验导向的**成本不对称同编辑加速优化 ($Q_{accel}$)**。

---

## 1. 核心科学设想与协议翻转

在基因治疗的实际研发中：
- 对**同一个目标编辑**（如囊性纤维化 `CFTR F508del` 3-bp 插入修复），在**便宜细胞（HEK293T）**中筛选低成本且通量极高（可轻松测数十到上百种 PBS/RTT 组合）；
- 但在**临床贵细胞/珍贵体系**（患者原代气道上皮细胞、iPSC、类器官、体内小鼠肝脏 delivery）中，实测成本极高、通量受限，通常只允许极少实测预算（如 2–4 轮，每轮 4 条，总预算 $B \le 16$）。

### 协议关键翻转
- **旧协议 ($Q_{rank}$)**：为了证明位点泛化，严格屏蔽 train 与 test 之间的相同位点。
- **新协议 ($Q_{accel}$)**：便宜细胞上已测过的同位点/同编辑数据**不再屏蔽，而是显式载入作为 In-Context 序列的强先验分布**。冻结表格模型（TabPFN3）无需微调更新梯度，即可结合每轮贵细胞的少量反馈动态标定域偏移，以最少的实测轮次锁定高活性候选。

---

## 2. 目录结构

```
workspace/xudongran/experiments/cheap_to_expensive_optimization/
├── README.md                  # 本交接与使用说明文档
├── launch.sh                  # 一键自动化执行脚本（支持单机 CPU 与服务器 GPU）
├── configs/
│   └── default.yaml           # 冻结的实验参数、轮次预算、采集超参及判定阈值
├── data.py                    # 数据加载与候选池封装（含 Sousa CFTR、PRIDICT2 体内肝、合成池）
├── models.py                  # 代理模型封装（ExtraTreesSurrogate 与 TabPFNInContextSurrogate）
├── strategies.py              # 采集策略（naive_cheap_topk, random, rule, unipe_bo, unipe_no_cheap）
├── replay.py                  # 多轮序贯决策仿真引擎（带严格的防标签泄漏与防重复检查）
├── metrics.py                 # 核心量化指标（首次命中所需预算、预算内成功率、累积曲线、Regret）
├── run_optimization.py        # 命令行执行主入口
├── summarize.py               # 多随机种子聚合与生成结果报表
├── visualize.py               # 出版级高分辨率作图脚本（PNG 格式）
├── tests/
│   └── test_optimization.py   # 独立单元测试套件（覆盖数据、模型、防泄漏、单调性与指标）
└── results/                   # 实验输出产物（CSV 数据、图表、Markdown 摘要）
    ├── cftr_f508del/
    └── pridict2_in_vivo/
```

---

## 3. 对照组与评估策略

每次实验在相同候选池、初始预算与随机种子下，严格对比 5 种决策策略：

| 策略代码 | 策略名称 | 机制与定位 |
|:---|:---|:---|
| `naive_cheap_topk` | 便宜细胞 Top-K 启发式 | 盲目选取便宜细胞预筛最高效的设计；湿实验常规做法，但极易因原代细胞的错配修复/染色质差异而失效。 |
| `random` | 随机无放回采样 | 相同总预算下的随机探索基线。 |
| `rule_heuristic` | 生物学规则启发式 | 优先选择经典 PBS 13 nt、推荐 RTT 长度及平衡 GC 比例的设计。 |
| `unipe_no_cheap_bo` | 无便宜先验的主动 BO | **消融对照**：仅利用贵细胞自身轮次反馈进行 BO 探索（不注入便宜细胞测量值），用于量化便宜细胞先验带来的加速增益。 |
| `unipe_in_context_bo` | **UniPE 上下文贝叶斯优化** | **本方法**：便宜细胞高通量测量作为上下文先验 + 每轮少量贵细胞实测动态校准 + UCB 与序列多样性贪心组批。 |

---

## 4. 支撑的基准数据集

1. **Sousa et al. (*Nature Biomedical Engineering* 2024, David Liu 组)**
   - **位点**：囊性纤维化 `CFTR F508del` CTT 插入修复。
   - **便宜细胞**：HEK293T 系统扫描 PBS (10–17 nt) 与 RTT (30–37 nt) 组合。
   - **贵细胞**：患者原代气道上皮细胞 (Primary CF patient airway cells) 及 16HBE 支气管上皮系。
2. **Mathis et al. (PRIDICT2, *Nature Biotechnology* 2024, Schwank 组)**
   - **规模**：17,081 对配对 pegRNA 设计（涵盖 12,252 个位点与多种突变类型）。
   - **便宜细胞**：体外 HEK293T 高通量文库筛选。
   - **贵细胞**：腺病毒 (AdV) 递送的小鼠体内肝脏实质细胞 (In vivo mouse hepatocytes)。
   - 已自动生成轻量级缓存：`data/expensive_cell_pe/interim/pridict2_paired.parquet`，读取耗时小于 0.2 秒。
3. **合成池 Demo 模式**
   - 包含真实的非线性域偏移与错配修复惩罚模拟，用于本地快速验证与持续集成。

---

## 5. 如何在服务器上运行

### 方式 A：一键跑通全套实验（推荐）

```bash
bash workspace/xudongran/experiments/cheap_to_expensive_optimization/launch.sh
```

脚本将依次自动执行：
1. 运行 6 项核心单元测试（确保环境与数据无泄漏）；
2. 运行 Sousa CFTR 原代气道上皮战役优化（5 个随机种子）；
3. 运行 PRIDICT2 体内小鼠肝脏多位点优化（5 个随机种子）；
4. 汇总表格并输出到 `results/`。

### 方式 B：使用命令行单独调用

```bash
# 1. 运行 Sousa CFTR 真实战役
python workspace/xudongran/experiments/cheap_to_expensive_optimization/run_optimization.py \
    --mode cftr \
    --output-dir workspace/xudongran/experiments/cheap_to_expensive_optimization/results/cftr_f508del

# 2. 运行 PRIDICT2 体内肝脏基准
python workspace/xudongran/experiments/cheap_to_expensive_optimization/run_optimization.py \
    --mode pridict2 \
    --output-dir workspace/xudongran/experiments/cheap_to_expensive_optimization/results/pridict2_in_vivo

# 3. 在具备 GPU 环境的机器上启用 TabPFN3 代理模型
python workspace/xudongran/experiments/cheap_to_expensive_optimization/run_optimization.py \
    --mode cftr \
    --surrogate tabpfn \
    --output-dir workspace/xudongran/experiments/cheap_to_expensive_optimization/results/cftr_tabpfn
```

---

## 6. 输出产物说明

执行完成后，在对应的输出目录（如 `results/cftr_f508del/`）中将获得：

1. **`summary_metrics.csv` & `SUMMARY.md`**：
   - `sr_at_b4` / `sr_at_b8` / `sr_at_b16`：在 4、8、16 次贵细胞实测预算内的成功命中率。
   - `mean_budget_to_hit`：首次命中高效候选所需实验次数（越低越好）。
   - `mean_final_best`：预算耗尽时找出的最佳候选效率（越高越好）。
   - `mean_regret`：与真实最优候选之间的差距。
2. **`trajectory_curves.csv`**：
   - 包含每种策略在第 1 至第 16 次实验的累积最优效率均值与标准差。
3. **`selection_records.csv`**：
   - 每次决策揭开的候选 ID、便宜细胞先验得分、贵细胞真实得分与判定结果。
4. **出版级图表**：
   - `Fig_cumulative_best_trajectory.png`：展示 UniPE 如何在 4 次实验内迅速爬升至峰值，而无先验对照与随机组持续滞后；
   - `Fig_budget_to_first_hit.png`：各策略命中所需实验预算的直方柱状图；
   - `Fig_domain_shift_landscape.png`：便宜细胞与贵细胞效率分布散点图，直观展现域偏移及 UniPE 的采样空间。
