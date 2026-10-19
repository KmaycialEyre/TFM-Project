# 第三方来源说明

本提交保留公开模型的源代码、保存评测结果和已有许可证。`sources.json`记录历史实验所用上游资源的版本与SHA-256，模型权重由使用者另行准备。目录不依赖原仓库的Git元数据。

| 名称 | 固定来源版本 | 许可记录 |
|---|---|---|
| DeepPrime | `99272383d1420576551d271d865b9972a63466c0`，https://github.com/hkimlab/DeepPrime | 该版本未附独立LICENSE文件；使用范围应以作者发布条款为准 |
| PRIDICT2 | `c133c35e205062e766bf515d1766169167e993b9`，https://github.com/uzh-dqbm-cmi/PRIDICT2 | MIT，见`PRIDICT2/LICENSE` |
| OPED | `511b5c6dd2a18928c72ea7d938f5271676edbfb7`，https://github.com/wenjiegroup/OPED | GPL-3.0，见`OPED/LICENSE` |
| TabPFN | Python包8.2.0，v3默认回归权重，[官方代码](https://github.com/PriorLabs/TabPFN) | Python发行版的 Prior Labs License 1.2 见 [TabPFN/LICENSE](TabPFN/LICENSE)；v3 权重的 TABPFN-3 License v1.0 见 [TabPFN/WEIGHTS_LICENSE](TabPFN/WEIGHTS_LICENSE)。权重 SHA-256 位于 [TabPFNv3模型卡](../docs/model_cards/TabPFNv3.md) |

TabPFNv3 权重许可于2026-09-19从 [官方固定版本](https://huggingface.co/Prior-Labs/tabpfn_3/blob/e923ba9be85784206c9e2f43b0035c84d5fd5747/LICENSE) 保存；该版本公开的权重 SHA-256 与历史实验记录一致。模型使用权按所附许可由 Prior Labs 直接授予接收者。权重所要求的署名如下：

> The TABPFN-3 Model is licensed by Prior Labs GmbH under the TABPFN-3 Non-Commercial License.
> Copyright © Prior Labs GmbH 2026.
> THE SERVICES ARE PROVIDED FREE OF CHARGE: COMPANY SHALL NOT BE LIABLE FOR DAMAGES RESULTING FROM SLIGHT NEGLIGENCE. LIABILITY FOR GROSS NEGLIGENCE AND INTENTIONAL MISCONDUCT REMAINS UNAFFECTED.

TabFM 与 LimiX-2 400M 的来源和许可记录在 [模型卡目录](../docs/model_cards/README.md)。当前提交包提供这两个模型的说明及接入资料，其源码与权重需按模型卡指引准备。

公开权重的历史评测日期为2026-08-12，第三方调用在本地完成。输入为相应论文定义的序列与特征，批量和其他调用参数位于`configs/official_weights.yaml`。OPED的旧版完整对象权重通过兼容层加载，模型结构和全部参数严格匹配；PRIDICT2通过作者预测接口加载。DeepPrime评测使用与公开权重一致的24特征模型及归一化参数。

本项目自行训练的DeepPrime-F1、PRIDICT2-74bp-F1及OPED适配版的结构修改见模型说明。第三方模型结构及数据用于所声明的实验比较，相关成果的作者归属保留。


## OptiPrime

来源：https://github.com/alvin-hsu/optiprime-src ，固定代码版本475db8a43d2fb69b030a8a781e2d365306119cc5。随包提供反应模型源码、反应图和保存结果；历史实验使用5组公开发布权重，用于官方效率对照及模型响应分析。源码快照未发现单独LICENSE文件，保留上游说明与来源记录，未为上游材料新增授权条款。模型输入由原始序列和相应编辑条件构建，比较协议见扩展实验索引。
