# PrimeTab

PrimeTab 是面向跨数据集与跨细胞适配的 pegRNA 自动设计系统。PRISM：PegRNA Retrieval-Informed Sample Modeling（后文简称 prism）是系统中的参考样本检索方法。prism 为待预测候选选择历史记录，并结合少量目标细胞实测数据，由表格基础模型计算编辑效率。

本包收录自训练基线、官方公开权重及OptiPrime对照，以及跨文献迁移、少样本适配、特征扰动、跨模型响应分析、自动设计和HeLa实验候选材料。[实验与评审材料索引](docs/EVIDENCE_INDEX.md)说明每项结果的实验范围和对应文件。[设计入口](docs/DESIGN.md)接收新的编辑任务，输出候选和评分排名。

[模型卡目录](docs/model_cards/README.md)记录TabPFNv3、TabFM及LimiX-2 400M的版本、接口和验证状态。正式实验使用TabPFNv3，模型替换资料与适配器按各自验证状态提供。

## 获取完整文件

模型和较大的数据文件通过Git LFS保存。请安装Git LFS后获取分支：

```bash
git lfs install
git clone --branch upload <代码仓库地址>
cd TFM-Project
git lfs pull --include="upload/**"
cd upload
```

若已克隆仓库，切换到upload分支后执行`git lfs pull --include="upload/**"`。下载的提交包中如有以`version https://git-lfs.github.com/spec/v1`开头的小型指针文件，需要完成上述LFS下载。`main.py verify`会检查实际文件大小与内容指纹。

## 环境安装

复算已保存结果使用 CPU。训练与重新推理使用 NVIDIA GPU。依赖的全部版本固定在 `requirements.txt`，包括 Python 包及 CUDA 运行库。

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
```

也可使用 `bash install.sh` 完成以上安装。离线环境应提前按 `requirements.txt` 下载对应 Linux x86_64、Python 3.11 的安装包。

复核环境为 Ubuntu 22.04.5、Python 3.11.15；模型运行记录使用 PyTorch 2.8.0、CUDA运行库12.8和32 GB Tesla V100。打包时服务器驱动为580.178.04。GPU运行建议至少32 GB显存、32 GB系统内存；CPU复算建议16 GB内存。包体约4.4 GiB，环境和完整重训练另外预留至少20 GB磁盘空间。GPU编号为当前进程可见编号，默认`cuda:0`；可通过`CUDA_VISIBLE_DEVICES`选择物理显卡。

## 一键复算提交结果

```bash
bash run.sh
```

等价命令：

```bash
.venv/bin/python main.py verify --output outputs/verification
```

该入口读取已保存的逐条预测、真实测量值和冻结的数据划分，计算原两组模型比较及扩展实验的指标，并生成 `outputs/verification/results.csv`、逐细胞汇总、主榜和 `verification.json`。执行过程不加载模型权重。通常耗时数十秒至数分钟，取决于磁盘和CPU。

## 重新运行模型

以下入口提供真实模型计算。小规模示例选取A549、种子42的16条测试设计，运行全部七条主实验路线，并按预测分数排序：

```bash
.venv/bin/python main.py demo --device cuda:0 --output outputs/demo
```

输出为 `results.csv`、`results.parquet`、`metrics.csv` 和 `historical_comparison.csv`。结果包含样本编号、目标序列、PBS、RTT、模型、细胞、种子、预测效率、实测效率和排序。模型输入不含测试测量值，预测完成后才连接标签计算指标。预测效率为0–1比例尺度；模型数值可能超出此区间，流程保留原始输出。

重新运行第一组的全部315个条件：

```bash
.venv/bin/python main.py predict --device cuda:0 --output outputs/main_replay
```

使用 `--models prism` 可单独运行主方法。可通过 `--models xgboost mlp`、`--cells HeLa K562`、`--seeds 42 43` 缩小范围。`--limit 0`表示使用全部冻结测试行；正整数表示每个条件取前N条。单GPU完整逐查询TabPFN运行预计需要数小时，候选批量由`--pair-batch-size`控制，默认56。显存较小时可设为8或16。五个自训练基线支持`--device cpu`。

重新运行第二组的公开权重及测试子集评测：

```bash
.venv/bin/python main.py official --device cuda:0 --output outputs/official_replay
```

程序先验证随包提供的第三方源代码和权重，再计算OPED预测、DeepPrime各个权重与PRIDICT2各折各输出头，应用数据重叠检查，输出 `results.csv`、符合条件的 `predictions.parquet` 和 `contamination_audit/`。已有 prism 预测用于同样本配对。预计耗时为数分钟至数十分钟，具体时间取决于设备。

## 从头训练基线

```bash
.venv/bin/python main.py train --models all --device cuda:0 --output outputs/training
```

依次运行XGBoost、MLP、OPED适配版、DeepPrime-F1、PRIDICT2-74bp-F1的参数搜索、来源训练、目标适配和测试预测。训练参数位于`configs/models.yaml`和`configs/search_spaces.yaml`，数据划分固定在`data/splits/`。运行可恢复，训练记录和模型输出位于指定目录。完整训练预计需要数十GPU小时，源码保留逐轮早停及中断恢复机制。

小规模训练、保存、恢复、适配和推理示例：

```bash
.venv/bin/python main.py train --smoke --device cuda:0
```

该命令使用小规模真实数据验证训练流程，输出到`outputs/training_smoke/`。

## 数据重建

包内已包含实验使用的宽表、原始表的结构化镜像、冻结拆分和特征处理参数，可直接执行上述命令。完整的清洗、特征计算与宽表构建代码位于`src/unified_data/`。

```bash
.venv/bin/python main.py rebuild-data --workers 8
```

此命令下载两份公开论文补充工作簿、核对文件指纹并重建特征表，输出到`outputs/rebuilt_data/`及`outputs/rebuilt_training_wide.parquet`。若下载端不可访问，可按`data/sources.json`中的地址手动下载到`data/raw/`，再执行同一命令。数据条款见`data/README.md`。

## 目录

```text
main.py                  预测、训练、设计和结果复核入口
design.py                新编辑任务的候选生成与HeLa评分
verify_extended.py       扩展实验的CPU复算
research_run.py          扩展实验运行入口
research/                扩展实验代码、数据和结果
projects/unify_tfm/       少样本适配实现
reports/                 OptiPrime配对数据实验
requirements-optiprime.txt OptiPrime独立环境版本
run.sh                   一键复算已有预测结果
install.sh               安装固定版本的依赖
requirements.txt         完整依赖版本
src/                     训练、检索、预测、清洗和评测源代码
configs/                 实验、模型、参数搜索和公开权重配置
data/                    数据、拆分、特征参数和来源信息
models/                  自训练最终权重及TabPFN权重
third_party/             第三方模型源码、公开权重与许可证
results/main/            第一组的315次预测及汇总
results/official/        第二组的逐权重子集结果及审计数据
logs/                    训练、适配和原运行记录
docs/                    实验方法、结果解读与模型说明
tests/                   计算逻辑及数据边界测试
SHA256SUMS.json           提交文件完整性校验值
```

实验结论见 [实验结果](docs/RESULTS.md)，系统模型及适用范围见 [系统模型说明](docs/MODEL_CARD.md)，可替换模型的详细资料见 [模型卡目录](docs/model_cards/README.md)，第三方来源见 [来源说明](third_party/NOTICE.md)。本包各项验证的实际执行范围记录在 [验证记录](docs/VALIDATION.md)。

评审对应关系见[材料索引](docs/EVIDENCE_INDEX.md)，扩展实验的运行方法见[复现说明](docs/RESEARCH_REPRODUCTION.md)，细胞实验材料见[进度记录](docs/WET_LAB_STATUS.md)。

[修订后的项目评审表](docs/review_form_revised.docx)与本包证据对应；[候选汇总清单](results/design/results.csv)包含两批共5751条设计。
