# 统一跨文献与多梯度上下文标定实验（Unified Cross-Literature Calibration）

本实验包专门用于验证 **UniPE 的核心杀手锏——基于 In-Context Learning 的 PolicyContext 作为“跨实验室/跨文献动态标定仪（Dynamic In-Context Calibration）”的能力**。

---

## 1. 实验背景与动机

不同先导编辑论文（如 DeepPrime, PRIDICT2）所测得的编辑效率存在显著的系统性批次偏差（转染条件、细胞修复状态、测序口径差异）。

本项目通过在冻结的表格基础模型（TabPFN3）中注入 **$k \in [0, 32]$ 个目标文献探针**：
1. 验证 $k=0$（零样本无标定）下的跨文献截距与斜率漂移；
2. 验证仅需 $k=4 \sim 8$ 个目标探针，In-Context 机制便能自发完成贝叶斯尺度对齐（回归斜率收敛向 1.0，Spearman 达到饱和平台）；
3. 对比传统参数微调（Fine-Tuning），证明在极少样本下 In-Context 标定具有更强的抗过拟合与方差稳健性。

---

## 2. 目录结构

```text
cross_literature_calibration/
├── README.md                      # 本说明文档
├── launch.sh                      # 服务器一键启动脚本
├── configs/
│   └── default.json               # 实验参数 (Shot梯度, 种子, GPU设置)
├── data.py                        # 数据适配与探针无泄漏采样器
├── context_builder.py             # 三元配额上下文构建算法
├── models.py                      # 模型工厂 (TabPFN3, Ridge适配器, MLP微调)
├── run_calibration.py             # 主评测流水线
├── visualize.py                   # 自动渲染高清散点图与饱和曲线
├── summarize.py                   # 汇总指标并生成 Markdown 报告
├── tests/
│   └── test_calibration_pipeline.py # 单元与集成冒烟测试
├── results/                       # 存放输出指标 CSV 与预测 Parquet (自动生成)
├── reports/                       # 存放最终报告与图表 (自动生成)
└── logs/                          # 运行日志 (自动生成)
```

---

## 3. 服务器运行指南（徐东冉执行）

### 3.1 环境要求
- 激活当前项目的虚拟环境（已安装 `numpy`, `pandas`, `scipy`, `scikit-learn`, `matplotlib`, `pyarrow`）。
- 位于 GPU 计算服务器（支持 CUDA）。

### 3.2 一键执行
在项目根目录直接运行：

```bash
bash workspace/xudongran/experiments/cross_literature_calibration/launch.sh cuda:0
```
*(可指定任意空闲 GPU，如 `cuda:1`、`cuda:2` 等)*

脚本将全自动依次完成：
1. 运行本地单元测试，确认算法组件完备；
2. 运行主评测流水线，扫描 $k \in [0, 2, 4, 8, 16, 32]$ 与 5 个随机种子；
3. 自动生成两张出版级对比图表（`Fig_scatter_calibration_comparison.png` 与 `Fig_shot_saturation_curve.png`）；
4. 汇总生成格式化报告 `reports/CALIBRATION_REPORT.md` 与 `reports/summary.json`。

---

## 4. 本地冒烟测试（Dry-Run）

若需在没有 GPU 的机器上快速验证代码逻辑：

```bash
python workspace/xudongran/experiments/cross_literature_calibration/run_calibration.py --dry-run
python workspace/xudongran/experiments/cross_literature_calibration/visualize.py
python workspace/xudongran/experiments/cross_literature_calibration/summarize.py
```

---

## 5. 核心产出物解读

1. **`reports/figures/Fig_scatter_calibration_comparison.png`**：
   - 包含三幅横向并列散点图：
     - (a) $k=0$（零样本未标定）：展示跨文献漂移；
     - (b) $k=8$（传统微调）：展示极少样本微调的过拟合与离群散落；
     - (c) $k=8$（UniPE 上下文标定）：展示散点严密贴合对角线 $y=x$。
2. **`reports/figures/Fig_shot_saturation_curve.png`**：
   - 展示 Spearman 随 $k$ 从 0 陡增并在 $k \le 8$ 快速达到饱和的效率前沿曲线。
3. **`reports/CALIBRATION_REPORT.md`**：
   - 格式化 Markdown 汇总表，可直接复制进答辩 PPT 或论文正文。
