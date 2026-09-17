# 第三方来源说明

Built with PriorLabs-TabPFN

本提交保留公开权重评测所需的源代码、模型文件和已有许可证。`sources.json`逐文件记录固定版本的SHA-256，运行前自动核验。目录不依赖原仓库的Git元数据。

| 名称 | 固定来源版本 | 许可记录 |
|---|---|---|
| DeepPrime | `99272383d1420576551d271d865b9972a63466c0`，https://github.com/hkimlab/DeepPrime | 该版本未附独立LICENSE文件；使用范围应以作者发布条款为准 |
| PRIDICT2 | `c133c35e205062e766bf515d1766169167e993b9`，https://github.com/uzh-dqbm-cmi/PRIDICT2 | MIT，见`PRIDICT2/LICENSE` |
| OPED | `511b5c6dd2a18928c72ea7d938f5271676edbfb7`，https://github.com/wenjiegroup/OPED | GPL-3.0，见`OPED/LICENSE` |
| TabPFN | Python包8.2.0，v3默认回归权重，https://github.com/PriorLabs/TabPFN | 已附Python发行版中的Prior Labs License 1.2（带附加署名要求），见`TabPFN/LICENSE`；具体权重适用条款以发布者版本说明为准。权重文件SHA-256位于`models/source_version.json` |

公开权重的历史评测日期为2026-08-12，第三方调用在本地完成。输入为相应论文定义的序列与特征，批量和其他调用参数位于`configs/official_weights.yaml`。OPED的旧版完整对象权重通过兼容层加载，模型结构和全部参数严格匹配；PRIDICT2通过作者预测接口加载。DeepPrime评测使用与公开权重一致的24特征模型及归一化参数。

本项目自行训练的DeepPrime-F1、PRIDICT2-74bp-F1及OPED适配版的结构修改见模型说明。第三方模型结构及数据用于所声明的实验比较，相关成果的作者归属保留。
