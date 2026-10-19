# Original User Request

## 2026-09-13T15:52:50Z

基于真实代码、脚本与实验产物（忽略过时的 markdown 文档），全面梳理 tfm-prime-editing 项目已完成的各项实验，归纳实证结果，清理无意义与过时的 markdown 文件及仓库冗余，组织沉淀有效实验产物，并制定清晰的项目模块化拆分方案，为后续独立课题研究建立干净、可复现的基础。

Working directory: /Users/sunxiran/meeeee/research/tfmgeneedit
Integrity mode: development

## Requirements

### R1. 全面代码与实验溯源梳理（脱离过时文档）
深入排查 `src/tfm_pe`、`workspace/sunxiran`、`workspace/xudongran`、`workspace/wangheyi` 下所有 Python 脚本、配置文件（YAML/JSON）以及实际生成的产物（Parquet、CSV、checkpoint、运行日志等）。构建一份权威、客观的实验与资产台账，明确每个实验流的：
- 核心研究科学问题（如 Q_accel 跨细胞主动优化、UniPE 跨域表征、因果特征干预、基准对比等）；
- 使用的数据源、位点规模与特征集；
- 调用的模型与算法（如 TabPFN3、TabICL、ExtraTrees、启发式先验等）；
- 实际已产出的数据结果与关键实证结论（量化指标、复现状态、遗留问题）。

### R2. 仓库清理、过时 Markdown 剔除与实验结果索引
在绝对不删除原始数据（`data/`）和有效实验跑数结果的前提下：
1. 深入排查并删除各工作区中内容脱节、自相矛盾、无意义或已过时的 markdown 文件，避免对后续开发与研究造成误导；
2. 清理仓库中的无用临时文件、调试缓存与垃圾残片；
3. 按实验流和子模块建立标准化的实验结果索引清单（包含各实验入口、数据输入、结果输出路径与依赖关系），确保核心实验入口路径清晰、依赖明确。

### R3. 项目模块化拆分方案与后续研究路线图
根据梳理出的实验体系与逻辑边界，设计可落地的项目解耦与拆分方案（例如将庞大的单体仓库拆分为：1. 核心通用库与数据契约 `tfm-pe-core`；2. 跨细胞/跨体系主动学习与贝叶斯优化 `tfm-pe-active-bo`；3. UniPE 表征与因果机制研究 `tfm-pe-unipe`；4. 基准与评测套件 `tfm-pe-benchmarks` 等）。明确各模块的依赖方向、迁移边界、接口协议以及后续可继续深入探索的前沿实验路线。

### R4. 运行环境与基准验证
使用本地环境 `/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python` 对核心模块与代表性实验入口执行健全性检查（smoke test / dry run），确保清理与整理后的代码无缺失依赖、无断链导入，核心逻辑具备可验证性。

## Acceptance Criteria

### 实验梳理与台账交付
- [ ] 产出完整的结构化实验梳理报告，覆盖 sunxiran、xudongran、wangheyi 及 tfm_pe 中所有已有实验管线，全部基于代码与真实产物提炼，无基于过时 markdown 的臆测。
- [ ] 报告中包含每个实验流的量化指标汇总、数据来源、所用模型、当前完成度与确凿结论。

### 仓库清理与文档剔除
- [ ] 严格排查全仓库各工作区的 markdown 文件，彻底删除无意义、过时或误导性的 markdown 文档，并记录已删除文件的清理审计日志。
- [ ] 临时缓存（如 `__pycache__`、中间未跟踪临时残片等）得到安全清理，无破坏核心代码与原始实验产物。
- [ ] 建立清晰的实验结果索引文件（例如 `EXPERIMENT_CATALOG.json` 或结构化索引），详细记录每个实验的运行命令、依赖项与输出产物位置。

### 拆分方案与后续研究蓝图
- [ ] 产出可执行的项目拆分规划，定义清晰的子项目边界、目录结构、依赖关系与迁移步骤。
- [ ] 提供基于当前实验进展的后续深度研究建议（如针对先验陷阱、多位点优化扩展、因果扰动链的下一步实验设计）。

### 环境与代码可用性
- [ ] 核心模块与重要实验入口在 `ai_env_1` 环境下执行基本导入与 smoke test 验证通过，无 syntax/import 报错。

## 2026-09-14T14:49:46Z

针对当前 Unify 方法在真实生信数据（OptiPrime LibMMR）上不如直接盲拼接（Naive Concatenation）的核心痛点，在多源、多类型分布偏移权威数据集（TableShift / PRIDICT2 / OptiPrime）上开展系统性机理归因，深入探究、研发并验证新一代表格基础模型（TFM）Unify 整合机制（最优传输对齐、连续软域嵌入、注意力门控加权等），形成兼具理论深度与实证优势的通用迁移自适应套件。

Working directory: /Users/sunxiran/meeeee/research/tfmgeneedit
Integrity mode: development

## Requirements

### R1. 多数据集分布偏移基准接入与实证归因
- 接入涵盖通用表格与生物物理特异性的多源数据集：
  - **TableShift 通用权威基准**：至少覆盖 `ACSIncome`（地理协变量偏移）与 `HELOC`（信用风险高维特征）；
  - **生物先导编辑多表**：覆盖 `OptiPrime LibMMR`（HEK293T -> HeLa）与 `PRIDICT2`（多细胞跨位点）；
  - **受控偏移动态仿真**：纯协变量偏移（Covariate-only）与严重概念偏移（Concept-only）。
- 全面诊断当前方案的失效机理：从注意力权重分布、特征尺度压缩和先验收缩方差三个角度，严格归因为什么在弱概念偏移下直接拼接表现出极强稳健性，而显式离散域标记或刚性 BFQC 检索会引入偏差。

### R2. 新一代 Unify 机制研发与算法工程落地
在 `projects/unify_tfm` 模块下设计并实现至少 2 种超越简单直接拼接的新一代 Unify 机制：
1. **最优传输（Optimal Transport, OT）上下文流形对齐**：使用 Wasserstein 距离或 Sinkhorn 算法，计算源域与目标域特征空间的最小代价传输图，自适应重赋权并筛选高质量参考样本，避免传统分位数检索的硬性截断；
2. **可学习/连续软域嵌入（Soft Domain Prompting & Scaling）**：将刚性的离散域标记（d=0, 1）扩展为基于流形距离梯度的连续软嵌入向量，并引入自适应缩放因子，让注意力机制平滑感知域差异严重程度；
3. **动态注意力门控/残差混合（Attention Gating & Residual Blend）**：根据预测置信度与样本级转移价值，实现从“直接利用源域”到“纯目标域自适应”的平滑门控过渡。

### R3. 本地快速健全性验证与服务器 GPU 全量运行套件
- 保持 `projects/unify_tfm` 架构纯粹、无断链依赖，所有新机制均接入通用 Runner 入口 `run_benchmark.py`；
- 提供一键式本地轻量级验证套件，可在 `ai_env_1` 环境下瞬间完成冒烟检查；
- 产出面向服务器多卡 GPU（CUDA）的全量评测启动脚本与结果自动归集脚本。

## Acceptance Criteria

### 机理归因报告
- [ ] 产出深度的实证归因报告，量化解释“直接拼接在什么条件下占优，新 Unify 在什么条件下必胜”，给出清晰的分布偏移分界线理论图景。

### 算法与工程实现
- [ ] 在 `projects/unify_tfm` 中完成至少 2 种新一代 Unify 算法的工程化实现，接口与现有基准无缝对接。
- [ ] 所有核心模块新增对应的单元测试，在 `/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python` 下通过 `python -m unittest discover -s tests` 验证，测试通过率 100%。

### 实验评测与结果交付
- [ ] 在包含显著分布偏移的多数据集对比实验中，新一代 Unify 算法相较于原生盲拼接（`tabpfn_naive`）展现出统计学优势（在概念偏移区间 MAE 下降 >= 5% 或 Spearman 相关系数提升 >= 0.03）。
- [ ] 实验产物（CSV/Parquet/Pivot 表格及元数据）规范输出至指定目录，且配套开箱即用的服务器 GPU 全量启动脚本。
