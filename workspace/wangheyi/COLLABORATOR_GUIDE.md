# 新合作者入门与研究路线

本文档面向第一次接触本项目的合作者。它说明项目在做什么、如何在新机器上复现环境、哪些数据和模型权重是必需的、哪些资源不能直接放进 GitHub，以及接下来值得推进的研究方向。

如果你只想尽快开始，请依次完成“快速开始”“获取数据与权重”“加入项目前必须理解的实验边界”三节。2026-08-12 的目标细胞轮换是项目设计声明；训练配置尚未迁移。实际运行必须服从当前机器配置，不能用本文中尚未实施的设计中途改变既有实验。

## 1. 项目概览

本项目研究 **prime editing（先导编辑）中 pegRNA 的编辑效率预测**。候选序列生成可沿用成熟工具；本项目的重点是：

- 将来自不同细胞、实验和公开研究的数据统一为可审计的格式；
- 建立对小样本和跨域任务更友好的表格基础模型；
- 在严格防止数据泄漏的前提下，比较传统基线、TabICL、TabPFN 和领域模型；
- 从模型中提取稳定、可验证的生物学解释；
- 最终扩展到跨细胞、跨物种和跨反应条件的少样本迁移。

新项目设计采用 HEK293T 锚定的目标细胞轮换（待配置迁移）：

| 阶段 | 数据 | 用途 |
| --- | --- | --- |
| 源训练/参考 | HEK293T | 拟合预处理和基础模型；所有目标折从同一 checkpoint 开始 |
| 目标细胞轮换 | v1.1 中其余 10 个细胞，包括 DLD1 | 每次评估一个目标细胞，逐细胞和宏平均报告 |
| 少样本适配 | 当前目标细胞的配置指定 context | 与 query 按 `target_locus_id` 互斥，不跨细胞传递状态 |
| 前瞻湿实验 | 新 HeLa、新 HepG2、小鼠原代肝细胞 ex vivo | 只验证冻结路线，不参与调参或路线选择 |

新设计的完整文档见 [`SPLIT_PROTOCOL_V1_1.md`](SPLIT_PROTOCOL_V1_1.md)。当前可执行切分仍见 [`configs/splits.yaml`](configs/splits.yaml)，其中保留旧规则；这项差异是明确的实施待办，不代表训练配置已经更新。特征和模型配置分别见 [`configs/features.yaml`](configs/features.yaml) 与 [`configs/models.yaml`](configs/models.yaml)。

## 2. 当前进展与证据边界

截至 2026-08-12，v1.1 数据和现有 HEK293T 跨细胞少样本流水线已经就绪，但新的 10 细胞轮换尚未迁移到训练配置。此前的严格四细胞切分、分组交叉验证和 smoke test 是可复现的历史基线；其准备报告见 [`reports/preparation_report.md`](reports/preparation_report.md)，但不再代表项目拟采用的切分方向。

DeepPrime Supplementary Table S2 中严格 `PE2max` 路线的当前规模为：

| 分区 | 行数 | 靶点数 |
| --- | ---: | ---: |
| HEK293T + A549 训练集 | 8,023 | 3,553 |
| HeLa 验证集 | 4,050 | 3,503 |
| DLD1 密封测试集 | 4,085 | 3,533 |

已有数值只用于验证流程可运行。当前一次分组交叉验证中，TabICL 的 Spearman 约为 0.433；现有 HeLa 数值也只是 smoke test。它们尚未经过完整重复实验、置信区间、消融和路线冻结，不能写成最终模型结论。

特别注意：DLD1 在新设计声明中将成为普通目标轮换折，但当前 `configs/splits.yaml` 和 `models/metadata/route_status.yaml` 尚未迁移。实施完成前，现有实验仍按旧规则运行；不得把文档声明误当成开放 DLD1 的代码授权。

## 3. 仓库里有什么、没有什么

GitHub 保存可复现源码、配置、资产清单、测试和文档。公开数据原件、第三方仓库快照、生成的中间表、模型权重和本地环境通常体积较大，或存在再分发许可边界，因此不随 Git 提交。

完整上传范围见 [`SYNC_SCOPE.md`](SYNC_SCOPE.md)，忽略规则见 [`.gitignore`](.gitignore)。不要因为某个目录刚克隆后为空，就误以为项目缺失；多数内容应由清单重新下载或重新生成。

重要目录：

- `../../data/`：按数据集组织的团队共享数据；
- `configs/`：切分、特征、模型和资产清单；
- `../../src/tfm_pe/`：团队共享 Python 模块；
- `scripts/`：本主流程的获取、审计、准备和最小运行入口；
- `external/`：第三方官方代码及其自带权重，只作为外部参考；
- `models/checkpoints/`：TabICL、TabPFN 等运行时权重；
- `reports/`：可复核的实验记录。

## 4. 快速开始

### 4.1 克隆并进入项目

本仓库目前是私有仓库。请先让仓库所有者把你的 GitHub 账号加入合作者，然后运行：

```bash
git clone https://github.com/KmaycialEyre/TFM-Project.git
cd TFM-Project
```

项目要求 Python `>=3.11,<3.13`，推荐 Python 3.11 和 [`uv`](https://docs.astral.sh/uv/getting-started/installation/)。
以下命令均从仓库根目录执行。服务器下载依赖时应清除代理变量，并使用
`pyproject.toml` 中配置的阿里云 Python 包镜像。

### 4.2 安装环境

只做数据、传统基线和测试：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv sync --extra dev
```

还要运行 TabICL 或 TabPFN：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv sync --extra dev --extra tfm
```

验证基础环境：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run pytest -q
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run ruff check .
```

## 5. 数据集：用途与获取方式

所有正式来源和本机校验值记录在 [`workspace/wangheyi/configs/assets.yaml`](configs/assets.yaml)。下载后应运行资产审计，不要只根据文件名判断数据是否正确。

### 5.1 主实验必需数据

| 资源 | 作用 | 获取方式 | 本地位置 |
| --- | --- | --- | --- |
| DeepPrime Supplementary Table S2 | 严格四细胞 `PE2max` 主实验，包含 HEK293T、A549、HeLa、DLD1 | [Cell 论文补充表直链](https://ars.els-cdn.com/content/image/1-s2.0-S0092867423003318-mmc2.xlsx)，建议用项目脚本下载 | `data/deepprime/raw/1-s2.0-S0092867423003318-mmc2.xlsx` |

下载、核验并生成严格切分：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/fetch_assets.py deepprime_supplementary_table_s2
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/audit_assets.py
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/prepare_deepprime_s2.py
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/make_group_folds.py
```

期望的 Table S2 文件：

- 大小：`84,548,442` bytes；
- SHA-256：`22d996020e5ddbb05da5eb1b6b2e26ab5bef7d70e4b61f32e736d8c44ed32673`。

准备脚本会在 `data/deepprime/processed/pe2max/` 生成本地文件。这些派生数据不会上传到 GitHub，可以随时从原始表格和配置重建。

### 5.2 推荐的扩展和外部验证数据

| 资源 | 建议用途 | 获取入口 | 注意事项 |
| --- | --- | --- | --- |
| PRIDICT2 Supplementary Tables | 扩充 HEK293T 数据；内源位点外部验证 | [论文页面](https://www.nature.com/articles/s41587-024-02268-2) / 清单直链 | Library Diverse 并非严格 `PE2max`，不要直接混入主路线 |
| PRIDICT2 `data_23k_v1.csv` | 复现 PRIDICT2 或方法比较 | 随 [PRIDICT2 官方仓库](https://github.com/uzh-dqbm-cmi/PRIDICT2) 获取 | 使用前核对编辑系统、标签和切分 |
| PRIDICT2 Diverse Ranking | 候选排序与外部比较 | 随 PRIDICT2 官方仓库获取 | 不能用验证/测试标签构造训练特征 |
| PrimeNet 合并数据 | 未来条件扩展和外部参考 | 随 [PrimeNet 官方仓库](https://github.com/bm2-lab/PrimeNet) 获取 | 细胞与实验条件来源需逐项审计；新实验必须服从当前 HEK293T 锚定轮换协议 |
| PRIDICT 数据与模型 | 历史方法比较 | [PRIDICT 官方仓库](https://github.com/uzh-dqbm-cmi/PRIDICT) | 作为冻结外部参考单独标记 |

获取当前清单中的扩展资源：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/fetch_assets.py \
  pridict2_repository \
  pridict2_supplementary_tables \
  deepprime_repository \
  pridict_repository
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/audit_assets.py
```

准备 PRIDICT2 Supplementary Table 2 的 HEK293T 数据：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/prepare_pridict2_hek293t.py \
  data/pridict2/raw/41587_2024_2268_MOESM3_ESM.xlsx \
  data/pridict2/processed
```

补充表来自论文出版方。即使公开可下载，也要先检查论文和补充材料的再分发条款；默认只提交来源、校验值和获取脚本，不把原始大文件重新上传到本仓库。

### 5.3 已验证的统一 v1.1 数据包

仓库分支包含 v1.1 的全部构建、工作簿解析、特征、CLI、内置 verifier、独立
审计和测试脚本。生成的数据文件不进入 Git 历史，而是作为私有 Release
`unified-data-v1.1` 的单个压缩附件供仓库合作者下载。

```bash
gh release download unified-data-v1.1 \
  --repo KmaycialEyre/TFM-Project \
  --pattern 'prime_editing_unified-v1.1.tar.gz' \
  --pattern 'SHA256SUMS.txt'
shasum -a 256 -c SHA256SUMS.txt
mkdir -p data
tar -xzf prime_editing_unified-v1.1.tar.gz -C data
python -m tfm_pe.data.unified verify \
  --package data/prime_editing_unified/v1.1
```

该 Release 只分发正式 v1.1，不包含两份原始 XLSX、其他 processed 数据、模型
权重、第三方仓库或 `v1.1-pre-repair-*` 回退副本。合作者也可以自行获取合同中
固定哈希的原始工作簿并运行相同脚本重建数据包。

## 6. 模型与权重：用途与获取方式

### 6.1 本项目主模型和基线

| 模型 | 项目角色 | 权重获取 | 当前状态 |
| --- | --- | --- | --- |
| TabICL 2.1.1 | 主 TFM 回归器 | 首次由官方 Hugging Face 仓库下载，固定保存到 `workspace/wangheyi/models/checkpoints/` | 已核验并通过 CPU smoke test |
| TabPFN 8.2.0 / TabPFN-3-reg | 备选 TFM 回归器 | 首次运行前接受 Prior Labs 模型条款，并用 `TABPFN_TOKEN` 下载 | 当前因许可接受和令牌未完成而阻塞 |
| ElasticNet、Random Forest、XGBoost、小型 MLP | 同切分重训基线 | 无外部权重 | 可运行 |

TabICL 官方实现见 [soda-inria/tabicl](https://github.com/soda-inria/tabicl)。推荐固定文件名下载：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python -c \
  'from huggingface_hub import hf_hub_download; hf_hub_download(repo_id="jingang/TabICL", filename="tabicl-regressor-v2-20260212.ckpt", local_dir="workspace/wangheyi/models/checkpoints")'
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/audit_assets.py
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/smoke_tabicl.py --device cpu --n-estimators 1
```

期望的 TabICL 权重：

- 文件：`workspace/wangheyi/models/checkpoints/tabicl-regressor-v2-20260212.ckpt`；
- 大小：`114,324,594` bytes；
- SHA-256：`0db9cb538f114e79026bf08f45f41ad8dd7ad2de2aaca9a5ca8cd3bd9748ae7a`。

TabPFN 的代码、模型访问说明和许可证入口见 [PriorLabs/TabPFN](https://github.com/PriorLabs/TabPFN) 与 [Prior Labs 模型文档](https://docs.priorlabs.ai/models)。在无图形界面的机器上，应先从官方页面接受许可并创建令牌，然后只在本地 shell 中设置：

```bash
export TABPFN_TOKEN="你的令牌"
```

不要把令牌写入源码、配置、notebook、终端截图或 Git 提交。首次成功获取权重后，应将真实文件名、版本、大小和 SHA-256 补充到资产清单。

验证传统基线和当前分组交叉验证入口：

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/smoke_baselines.py
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run python workspace/wangheyi/scripts/benchmark_group_cv.py
```

### 6.2 领域模型：冻结外部参考

| 模型 | 获取方式 | 本项目中的使用规则 |
| --- | --- | --- |
| PRIDICT2 | 下载官方仓库；权重位于其 `trained_models/` | 仅在输入和任务兼容时作为“冻结外部参考” |
| DeepPrime | 下载官方仓库；模型文件位于其模型目录 | 旧版运行环境和依赖与本项目主环境隔离；不为复现它而降级主环境 |
| PrimeNet no-epigenetics | 下载官方仓库中的 `PrimeNet_noEpigenetics.pth` | 当前已通过 state-dict 加载和合成前向测试 |
| PrimeNet full-epigenetics | 官方仓库中的 `PrimeNet.pth` | 当前上游文件只有 4 MiB 且加载失败，**不能当作可用权重** |
| PRIDICT | 下载官方仓库 | 历史冻结参考 |

PrimeNet 的精确状态和校验值见 [`workspace/wangheyi/configs/recent_models.yaml`](configs/recent_models.yaml)。外部模型的官方预训练结果不能与“只用 HEK293T+A549 重训”的模型放在同一证据类别中；报告时必须明确其训练数据可能见过哪些细胞和条件。

## 7. 加入项目前必须理解的实验边界

以下规则适用于脚本、notebook、临时分析和正式实验：

1. 所有源模型和学习型预处理只能在 HEK293T 上拟合；少样本适配只能读取当前目标折预先划定的 context。
2. 内部验证必须按 `target_locus_id` 分组。随机按行切分会让相同靶点泄漏到两侧，结果不可用。
3. A549、DLD1、HCT116、HeLa、HepG2、K562、K562-MLH1dn、MDA-MB-231、NIH3T3 和 `mouse_hepatocyte_in_vivo` 逐个作为目标折，不能静默省略失败细胞。
4. DLD1 与其他目标细胞使用相同的拆分、适配、评价和报告规则，不再拥有密封测试特权。
5. 零样本模型不能把字面细胞系名称作为特征，否则模型只会记忆域标签。
6. 不能把作者模型的预测值、全数据统计量、验证/测试标签衍生量或源文件行号当作训练特征。
7. 任何新数据都要记录来源 URL、访问日期、版本、许可证状态、字节数、SHA-256、字段映射和纳入/排除条件。
8. 不提交原始大数据、模型权重、访问令牌、个人路径和 `.env`。需要共享的资源应通过清单和获取脚本复现。

## 8. 建议的新合作者上手流程

### 第一天：建立完全可复现的本地副本

1. 克隆仓库并安装 `dev` 环境。
2. 运行测试和 Ruff。
3. 下载主数据，运行资产审计，确认大小和 SHA-256。
4. 生成 DeepPrime 严格切分和 GroupKFold 清单。
5. 同时阅读 `SPLIT_PROTOCOL_V1_1.md`、`configs/splits.yaml` 和本节的数据边界，明确区分新设计与尚未迁移的执行配置。

### 第二天：复现最小实验

1. 运行传统基线 smoke test。
2. 如任务需要，安装 `tfm` extra 并运行 TabICL CPU smoke test。
3. 比对生成的样本量、靶点数和 fold 审计报告。
4. 只复现旧 smoke test；在新轮换配置尚未单独实现和审核前，不运行 DLD1 评价。

### 提交改动前

```bash
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run pytest -q
UV_CACHE_DIR=.uv-cache ~/.local/bin/uv run ruff check .
git status --short
```

Pull Request 至少写清：研究问题、数据范围、目标细胞、是否使用目标 context/query 标签、特征变化、切分方法、重复次数、随机种子、主指标、运行环境和新资产来源。生成结果优先提交小型摘要、配置和审计报告，不提交可重建的大文件。

## 9. 后续研究方向

### 9.1 跨细胞、跨物种、跨反应条件的少样本迁移

目标是让模型面对新域时，只用少量有标签实验就达到可用精度，而不是每换一个细胞或条件就从头训练。

建议把“域”拆成可记录的轴：细胞/细胞状态、物种、编辑器版本、递送方式、培养与反应条件、测量时间点、实验批次和测序流程。当前主数据主要是人源细胞系，并不足以直接证明跨物种能力；跨物种研究必须先新增有明确同源关系、编辑条件和测量协议的数据。

实验设计建议：

- 先做 leave-one-cell/condition/species-out 的零样本基线；
- 再做按 `target_locus_id` 抽样的 16/32/64/128-shot 适配，至少重复 3 个随机种子；
- 保留完全不参与适配的目标域测试靶点，防止“少样本”变成同靶点记忆；
- 比较线性校准、参数高效微调、原型/度量学习、层级贝叶斯、元学习和基础表格模型；
- 将反应条件编码为有生物意义的数值或受控类别，并增加缺失掩码；
- 同时报 Spearman、MAE、top-k 富集、校准误差、置信区间和相对零样本提升；
- 分开回答“相同设计跨细胞”和“新靶点跨细胞”两个问题。

一个可执行的成功标准是：在未见靶点的目标域中，32 或 64 个标注样本能稳定超过零样本与“只在这几十个样本上从头训练”的基线，并在不同随机种子下保持提升。

### 9.2 通过模型扰动寻找关键特征并做生物学解释

目标不是只生成一张 feature importance 图，而是找到跨折、跨细胞和跨模型都稳定的特征，并将其转化为可实验验证的假设。

建议使用互相校验的解释方法：

- 分组置换重要性：按 GC、Tm、PBS、RTT、编辑类型、二级结构、位置碱基等生物学组整体扰动；
- 条件置换：在相关特征条件下置换，减少“多个代理特征争夺重要性”的误导；
- SHAP、ALE 或 PDP：查看非线性阈值和方向，但只在训练分布有覆盖的范围内解释；
- 约束感知的 in-silico mutagenesis：只生成仍满足 PAM、编辑窗口、PBS/RTT 合法性的反事实序列；
- 消融实验：删除一组特征后完整重训，报告重复分组 CV 的性能差和置信区间；
- 交互分析：重点检查 PBS×Tm、RTT×编辑位置、序列上下文×细胞条件等交互；
- 稳定性分析：统计特征在不同 fold、随机种子、细胞和模型中的排名一致性。

解释结果应落到可验证陈述，例如“在控制 RTT 长度后，某个位置的碱基变化是否仍与效率有关”。观察性模型解释不是因果证明；最终需要定向序列扰动或小规模湿实验验证。

### 9.3 用时序/序列模型提取顺序信息

这里的“时序模型”主要指把 DNA/RNA 当作有顺序的一维序列处理，而不是把不同实验样本误当成时间序列。如果未来收集多个测量时间点，再增加真正的动态模型。

可比较的编码器包括 1D CNN、BiLSTM/GRU、Transformer 和状态空间模型。输入可以对齐 target、edited target、spacer、PBS、RTT，并使用片段类型、位置、编辑位点、PAM 和 padding mask 多通道编码。

推荐路线：

1. 建立只用序列编码器的基线；
2. 将序列 embedding 与现有 F1 表格特征做 late fusion；
3. 比较从头训练、公开核酸语言模型冻结 embedding 和小参数微调；
4. 用 integrated gradients、attention rollout 和 in-silico mutagenesis 交叉解释；
5. 按靶点和近似序列聚类切分，审计反向互补、滑窗重叠和同源序列泄漏；
6. 如果有真实时间点，使用带时间间隔和条件输入的动态模型，并把同一实验轨迹保持在同一个 split 中。

在现有样本规模下，应先证明“序列模型相对 F1 手工特征产生了可重复的增益”，再扩大模型参数。否则更复杂的模型可能只是在记忆相似序列。

### 9.4 其他值得发展的方向

- **不确定性与校准**：用 ensemble、conformal prediction 或分位数回归识别模型不确定的候选，避免只给出单点分数。
- **主动学习**：结合预测效率、模型不确定性和序列多样性，选择下一批最有信息量的湿实验。
- **多目标排序**：联合考虑编辑效率、产物纯度、indel/off-target 风险、合成难度和实验成本，而不是只优化一个标签。
- **域外检测**：在物种、编辑器或序列远离训练分布时主动报警，并给出相似训练样本和适用范围。
- **批次与测量协议校正**：建立保留真实生物差异、但减少实验室/测序批次偏差的层级模型。
- **前瞻性验证**：在路线完全冻结后预注册候选与评价方案，再做盲法湿实验；这是判断真实泛化能力的最强证据。
- **可复现基准与工具化**：把数据适配器、泄漏审计、固定 split、模型卡和预测接口打包，使新模型可以在同一规则下比较。

## 10. 推荐路线图

| 阶段 | 主要交付物 | 进入下一阶段的条件 |
| --- | --- | --- |
| 0. 可复现性 | 资产清单、哈希、数据准备测试、固定切分 | 新机器能从零重建并通过审计 |
| 1. 主基准 | F1 特征、重复 GroupKFold、基线与 TFM、置信区间 | 模型选择依据稳定且没有泄漏 |
| 2. 可解释性 | 分组扰动、消融、稳定性和生物学假设 | 结论跨 seed/fold/细胞一致 |
| 3. 少样本迁移 | 0/16/32/64/128-shot 曲线和目标域校准 | 未见靶点上稳定超过零样本与从头训练 |
| 4. 序列融合 | 序列编码器、表格融合和序列泄漏审计 | 重复实验显示超越 F1 的真实增益 |
| 5. 冻结与最终验证 | 路线冻结记录、10 细胞轮换总表、三种前瞻湿实验验证 | 湿实验结果不回流到路线选择 |

“跨域迁移”“模型解释”和“序列模型”可以并行开发，但应共享同一数据清单、切分审计、指标定义和报告模板。任何一条路线都不能用更复杂的方法读取目标 query 标签或省略表现不佳的目标细胞。

## 11. 协作与联系约定

- 开始新实验前先开 Issue，写清假设、数据范围和成功标准；
- 一项 Pull Request 尽量只解决一个可审查的问题；
- 新增数据或权重时，先更新 manifest，再写下载/准备脚本和最小测试；
- 如果来源许可不明确，记录链接和状态，但不要把原文件提交到仓库；
- 如果结果不能复现，优先保留失败记录和环境信息，不要只保留最好的一次运行；
- 对切分边界、许可证、密钥或目标 query 标签是否可用有疑问时，先暂停实验并在 Issue 中确认。

欢迎从文档、数据审计、基线复现、特征工程、迁移学习、可解释性、序列模型或实验验证中的任一模块开始贡献。所有贡献的共同目标是：让每个性能结论都能追溯到明确的数据、切分、配置、代码和证据。
