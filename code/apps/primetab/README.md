# PrimeTab

PrimeTab 是面向跨数据集与跨细胞适配的 pegRNA 自动设计系统。PRISM：PegRNA Retrieval-Informed Sample Modeling（后文简称 prism）是系统中的参考样本检索方法。

正式 ZIP 包体小于500 MB；外部模型和运行资源按下文另行准备。

本提交包提供完整实验代码、配置、训练日志、逐条预测、统计结果和候选清单。结果复算使用随包保存的实测标签与冻结划分，在CPU上完成。模型权重由运行新训练或新推理的使用者另行准备。

## 本地 WebUI

在本机安装完整依赖并准备[外部运行资源](docs/EXTERNAL_RESOURCES.md)，即可启动：

```bash
python webui/server.py --resources ./external_resources --device cuda:0
```

浏览器打开 <http://127.0.0.1:8765>。在中央输入框填写目标编辑序列，点击发送即可自动生成候选并评分；同一个圆角面板连续展示真实序列、评分进度与最终结果，支持导出候选和评分结果。

[WebUI 使用说明](webui/README.md) · [历史示例结果](results/demo_hek4_20260928/README.md)。运行录屏作为官网单独附件提交。

## 实验内容

[实验与评审材料索引](docs/EVIDENCE_INDEX.md)连接各项结果、代码和证据，包括315次主实验、1270项官方权重配对，以及OptiPrime对照、跨文献迁移、少样本适配、特征扰动、跨模型响应和自动设计。

- [主实验结果](results/main/ranking.csv)
- [官方权重配对结果](results/official/group_summary.csv)
- [5751条自动设计候选](results/design/results.csv)
- [模型卡与接口说明](docs/model_cards/README.md)
- [细胞实验材料及进度](docs/WET_LAB_STATUS.md)

## 获取文件与复算

部分逐条预测和数据划分通过Git LFS保存。获取当前版本：

```bash
git lfs install
git clone --depth 1 --single-branch --branch upload https://github.com/KmaycialEyre/TFM-Project.git
cd TFM-Project
git lfs pull --include="upload/**"
cd upload
bash install.sh
bash run.sh
```

默认安装Python 3.11的CPU结果复算依赖，版本固定在`requirements-verify.txt`。也可在已有环境中执行：

```bash
python -m pip install -r requirements-verify.txt
python main.py verify --output outputs/verification
```

入口校验随包文件，连接保存预测、实测标签与冻结划分，重算全部主实验和扩展实验。结果输出到`outputs/verification/`。此流程无需模型权重、PyTorch或GPU。

## 代码与运行资源

新运行按 [逐步准备说明](docs/EXTERNAL_RESOURCES.md) 重建完整输入，再执行 `prepare_resources.py` 获取固定权重、构建特征和参考缓存。WebUI 与 `main.py design`、PRISM 小规模推理均可用 `--resources external_resources` 指定准备目录。

训练、推理和候选生成代码均已保留。完整运行环境位于`requirements.txt`，OptiPrime独立环境位于`requirements-optiprime.txt`。重新执行模型计算前，按[外部资源说明](docs/EXTERNAL_RESOURCES.md)准备模型权重、训练输入与特征处理资源。

[自动设计说明](docs/DESIGN.md)提供编辑任务输入格式及CPU候选生成方法；[扩展实验复现说明](docs/RESEARCH_REPRODUCTION.md)列出各实验入口。已有评分与排名可直接查阅候选结果表。

## 目录

```text
main.py / run.sh          保存结果复算入口
design.py                候选生成与评分代码
research_run.py          扩展实验入口
src/、research/、projects/ 实验、训练、推理与分析源码
configs/、logs/           冻结配置与历史运行日志
results/、reports/       逐条预测、统计结果、候选和研究报告
data/                    复算标签、冻结划分与来源记录
third_party/             第三方源代码、版本与许可记录
docs/                    评审表、模型卡、方法和验证说明
requirements-verify.txt  CPU结果复算依赖
SHA256SUMS.json           当前提交文件校验值
```

方法与结论范围见[实验结果](docs/RESULTS.md)，实际验证范围见[验证记录](docs/VALIDATION.md)。
