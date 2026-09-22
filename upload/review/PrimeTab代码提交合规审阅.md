# PrimeTab 竞赛代码提交审阅

> 内部审阅材料：正式参赛打包时请排除此 review 目录。结论固定针对下述审阅提交，后续代码版本需重新确认。

**结论：当前 `upload` 文件夹尚不适合直接作为最终合规提交包。** 已有较完整的源码、配置、模型卡、历史日志和结果复核材料，但匿名化、可独立运行的模型资源、数据重建入口和部分候选清单字段仍有明确缺口。建议修改后，再按评委首次拿到材料的条件验收。

审阅日期：2026 年 9 月 21 日。对象：`KmaycialEyre/TFM-Project` 的 `upload` 分支，仅审阅其 `upload/` 文件夹；固定提交 `b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2`。审阅期间远端从 `48797be` 更新到 `b745e2a`，涉及12个文件；已检查增量并在最新版本重跑相关检查。本次使用独立副本，没有修改合作者代码。此报告随后按用户要求发布至 upload/review/。

依据：[第二轮通知](https://competition.openlifesci-alliance.org/home/newsDetails?newsId=131383)（网页发布于 2026-09-17，通知落款为 2026-09-16，已逐页读取正文图片）及用户提供的《附件5-代码提交要求-定稿 (3).docx》。附件中的提交要求用于合规比对，不作为操作授权。下列“通过/未满足”是本次审阅判断，最终认定由赛事组织方作出。

## 1 必须优先修复的问题

### 1.1 匿名化存在明确遗漏

**优先级：高。** 通知第 8 页、第 10 页要求附件5等材料隐去参赛单位、指导教师和团队学生姓名等信息，并明确说明违反该要求会影响参赛资格。

包内仍出现参与者姓名拼写：

- [research/team/experiments/cross_cell_context/README.md 第3—4行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/research/team/experiments/cross_cell_context/README.md#L3-L4)：`Wangheyi's`。
- [research/team/experiments/cross_cell_context/models.py 第73行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/research/team/experiments/cross_cell_context/models.py#L73)：同样在注释中保留 `Wangheyi's`。
- [src/tfm_pe/paths.py 第18—20行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/src/tfm_pe/paths.py#L18-L20)：`WANGHEYI_WORKSPACE`、`TFM_WANGHEYI_WORKSPACE`；对应引用位于 `src/tfm_pe/data/deepprime_s2_prepare.py`。

**修改建议：**统一替换本项目参与者的姓名、个人目录及标识，并复查文档属性、表格、截图、录屏和压缩包路径。第三方论文作者、模型来源和许可证署名应保留，以满足溯源与许可要求。若提交整个 Git 仓库或个人仓库链接，还需检查其身份暴露风险；本次发现不依赖 Git 提交作者信息，文件正文已经存在遗漏。

### 1.2 核心运行资源缺失，默认入口只能复算保存结果

**优先级：高。** 附件5第一部分要求完整运行的环境和“训练/设计 → 优化 → 推理/筛选”示例；第二部分第（3）项要求自训练或微调项目提供拟用于评测的模型权重。

[docs/EXTERNAL_RESOURCES.md 第3—15行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/docs/EXTERNAL_RESOURCES.md#L3-L15)明确将全部模型权重、完整训练输入和推理缓存交由运行者另行准备。`models/` 实际只有说明文件；包内没有五个自训练基线的评测权重，也没有候选评分需要的 `data/design_assets/`、`data/tfm_features/` 等资源。

第三方 TabPFNv3 已有固定来源、版本和权重指纹，这是有效的溯源信息。**主要缺口是项目自己训练的权重和项目特有参考资源没有交付，也没有在 README 中给出从零准备这些资源的完整、验收过的命令链。**“按配置重新训练”无法交付当时实际用于评测的那份权重。

[run.sh 第3—5行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/run.sh#L3-L5)默认执行 `main.py verify`；[main.py 第276—280行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/main.py#L276-L280)将历史实验指标汇总写为 `results.csv`。这个文件是实验统计表。候选设计与评分另有入口，但 [design.py 第58—65行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/design.py#L58-L65)依赖上述缺失资源。最新版 WebUI 在资源未准备时可以生成、查看、下载候选，但评分仍不可用。本次已实测候选生成成功；完整设计与评分链仍依赖包外资源。

**修改建议：**

1. 交付拟评测的自训练权重，或提供评委可实际访问、带固定版本与校验值的获取方式。
2. 补齐特征转换器、参考数据、缓存；对于依法不宜分发的资源，提供明确获取说明和完整重建流程。
3. 增加一个从示例编辑任务开始、真实加载模型、完成评分排序并导出候选清单的完整命令。保留 `verify` 作为结果核对入口，并清楚区分两个入口的用途。

### 1.3 数据重建入口调用不存在的子命令

**优先级：高。** [main.py 第305—315行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/main.py#L305-L315)在下载并校验数据后，调用：

```text
python -m unified_data all --workers ...
```

但 [src/unified_data/__main__.py 第70—77行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/src/unified_data/__main__.py#L70-L77)注册的完整构建命令是 `build-all`，不存在 `all`。因此这一条项目入口会在进入数据处理前因参数错误退出。这个问题与 GPU 或是否拥有模型权重无关。

还有一个衔接问题：[src/unified_data/configs/runtime.yaml 第6—7行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/src/unified_data/configs/runtime.yaml#L6-L7)把重建宽表输出到 `outputs/rebuilt_training_wide.parquet`，主实验 [configs/experiment.yaml 第4—6行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/configs/experiment.yaml#L4-L6)读取 `data/training_wide.parquet`。当前文档没有给出两者之间完整的转换或路径衔接步骤。

**修改建议：**修正子命令，并统一重建、训练、推理所用的数据和资源路径；在空目录中实际执行一次完整准备流程。

### 1.4 WebUI 候选导出缺少必填信息

**优先级：中，但提交前应修复。** 附件5第四部分要求最终候选清单至少包含候选编号、所属赛道、序列或结构信息、关键预测指标、对应模型与运行版本、备注。

[webui/worker.py 第130—148行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/webui/worker.py#L130-L148)从输入表复制数据后，新增 `rna_id`、预测效率、`model="prism"`、`cell_line` 和排序。随包示例输入没有赛道、运行版本、备注，导出代码也没有补齐。按随包示例生成候选，或使用保留的 CSV 入口完成评分后下载 CSV，不能保证这些必填信息齐全；旁边的运行清单同样没有明确的运行版本。

[design.py 第73—79行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/design.py#L73-L79)已经补齐 `track`、`run_version`、`notes` 等字段，可供 WebUI 复用。`rna_id` 可作为候选编号，不需要强制改成某一个英文字段名；需要保证语义与完整性。

归档的 `results/design/results.csv` 已独立核对，5,751条候选的上述通用必填信息完整，候选编号唯一。这里指出的是 **WebUI 新导出结果** 的缺口。

**修改建议：**让命令行和 WebUI 共用一套最终结果导出逻辑，并检查赛道、模型版本、运行版本、预测单位、备注和候选编号。若后续赛道模板另有要求，再按模板调整。

## 2 需要补足的材料说明

### 2.1 数据与第三方材料的许可核验尚未闭环

附件5第三、六部分要求说明来源与使用许可。[data/README.md 第19—23行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/data/README.md#L19-L23)坦诚说明尚未给出独立数据许可证标识；`data/sources.json` 的状态仍为 `check_article_and_table_terms_before_redistribution`。[third_party/NOTICE.md 第7—10行](https://github.com/KmaycialEyre/TFM-Project/blob/b745e2a29fb5d393f792ea1c0cb106ad1ffcd5d2/upload/third_party/NOTICE.md#L7-L10)及其 OptiPrime 部分也说明部分上游快照未附独立许可证。

**本次不能据此判断侵权。** 可以确认的是，现有材料还不足以让评委直接核对这些数据及随包源码允许怎样使用和分发。建议补充适用条款页面、许可版本或授权依据，并逐项区分代码、权重和数据。匿名化时不要删除第三方许可与署名。

### 2.2 正式推理环境说明不够集中完整

已有固定 Python 包版本；TabPFNv3 模型卡也给出 Linux、Python 3.11、PyTorch 2.8.0 和 32 GB Tesla V100。附件5还要求操作系统、CUDA、驱动、系统库、硬件、耗时等运行条件。

建议在 README 集中列出经过实测的系统版本、CUDA/驱动版本、CPU/内存/显存、所需系统库、各主要入口预计耗时，并提供候选生成所需的 CPU 安装方式。`requirements.txt` 包含 CUDA/NVIDIA 依赖，不能把其安装成功等同于已证明所有本地平台可运行。

## 3 已有材料及合规边界

| 检查项 | 当前判断 | 依据或边界 |
|---|---|---|
| 项目说明、源码、配置、固定依赖 | 已提供 | 主包及 CPU 复算、OptiPrime 环境分别列出依赖 |
| 训练入口、数据划分、历史训练日志 | 已提供 | `main.py train`、配置、冻结划分和 `logs/`；评测权重仍缺失 |
| Model Card 和实际创新贡献说明 | 已提供 | `docs/MODEL_CARD.md` 与模型卡目录 |
| 第三方预训练模型来源、版本及参数 | 已有较完整记录 | 使用预训练模型本身不构成不合规 |
| 主入口完整复现候选设计和评分 | 当前未满足 | 外部资源交付与构建流程存在缺口 |
| Notebook | 无单独否决结论 | 附件5允许完整主入口替代；当前应优先补好完整主入口 |
| 数据泄漏防控说明 | 已提供，但有范围限制 | 已说明划分、重叠核验与来源/目标共享位点边界；本审阅不等于独立证明所有模型训练无泄漏 |
| 排序及不确定性说明 | 已披露 | 明确未估计单候选置信区间，记录多种子分散程度；仍不能把预测效率写成实测效果 |
| 强制公开全部源码 | 附件5未作此要求 | 开源共享为鼓励项；向评委交付可复核材料仍需满足 |
| 运行录屏 | 非强制项 | 通知第8页明确为非强制；README 链接位于 `upload/` 之外，若提交录屏需另行打包 |

## 4 本次独立检查

本次在本地独立副本实际完成以下检查，机器可读结果见 [审阅验证记录](PrimeTab审阅验证记录.json)。

| 检查 | 实测结果 |
|---|---|
| Git LFS 文件与包内校验清单 | 100个 LFS 文件全部取回；清单4,231项 SHA-256 全部匹配 |
| 源码语法 | 461个 Python 文件通过语法解析；3个主要启动/安装脚本通过 shell 语法检查 |
| `main.py verify` | 最新版本执行成功；315组主实验、842,380条主实验预测、1,270项官方配对及扩展结果复算通过 |
| 主实验指标一致性 | 与归档值的最大绝对差为 `4.9893×10⁻¹³` |
| 候选生成 | 4项示例编辑任务生成2,844条候选，0条生成错误；候选键及 spacer、PBS、RTT、pegRNA、原/编辑等位序列均与归档对应记录完全一致 |
| 归档候选清单 | 5,751条，编号唯一，必填字段无缺失，预测值有限；7组任务均排名连续且按预测值降序 |
| 最新 WebUI 测试 | 19项通过；该测试集不加载真实评分模型 |
| 数据重建错误复现 | 直接执行入口实际调用的 `python -m unified_data all --workers 8`，退出码2，报 `invalid choice: 'all'` |

CPU复算使用 Python 3.11.15 和 `requirements-verify.txt` 固定依赖；候选生成及 WebUI 测试另外补入主依赖表中的相关 CPU 依赖。未把这个环境描述为完整 CUDA 环境安装验证。初次 CPU 生成环境缺少 `requests`，按主依赖表补齐后通过；这项环境准备问题未列为项目缺陷。

上述通过项支持“保存结果可复算、候选生成可重建”的判断。**重新加载模型从输入计算预测值的全过程，本次仍未验证。**

**验证边界：**本机未运行 NVIDIA GPU 推理，未重新训练五个基线，未复现全部原始数据清洗，未独立核验全部数据和第三方材料的授权条件。代码及包内历史验证记录提供了检查线索，不能代替这些尚未执行的核验。

## 5 建议的提交前验收

1. 完成匿名化，重新生成文件校验清单。
2. 在新环境中按 README 安装，取得固定资源，真实运行一个小规模编辑任务，导出带预测与排序的候选清单。
3. 修复并执行数据重建入口，确认产物能直接被训练、推理和 WebUI 使用。
4. 用实际导出的命令行与 WebUI 文件逐项核对最终字段；按约定容差比较重新推理与归档结果。
5. 补全许可与硬件说明；把代码包按通知命名为“项目题目名称+参赛代码（区赛）”。通知给出的结果提交窗口是 **2026年9月25日8:00至10月4日17:30**。

参赛资格、是否已有被期刊或预印本接收的本项目成果，以及其他报名文件不在此代码目录审阅的证明范围内。通知第6页对此另有要求；公开数据集和第三方模型的正常引用应与本项目参赛成果的原创性声明分开说明。
