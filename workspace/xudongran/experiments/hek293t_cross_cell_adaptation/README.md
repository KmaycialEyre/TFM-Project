# HEK293T 跨细胞少样本适配实验

本目录是一个自包含实验：代码只读取统一大表、特征注册表和配置指定的 TabPFN v3 权重，不导入其他人的工作区代码。所有可变路径集中在 `configs/`，运行产物写入被 Git 忽略的 `runs/`。

## 固定协议

- HEK293T 的 360,809 行用于非 TFM 模型的训练/验证，也是两种 TFM 方法完全相同的候选池。需要反向传播的模型按 `target_locus_id` 划分训练集和验证集；特征处理只在训练集拟合。
- 每个目标细胞使用五个固定拆分。通常为 64-shot；HepG2 为 12-shot。
- 适配集与测试集按 `target_locus_id` 严格互斥。
- 测试集最多 3,000 行；HepG2 因数据量和位点互斥限制使用剩余全部合格样本。
- 随机上下文沿用总预算 8,023。PolicyContext 作为逐 query 检索的低上下文 baseline，总预算固定为 1,000；普通细胞由 64 个 shot 加 936 个 HEK293T 样本组成，HepG2 由 12 个 shot 加 988 个 HEK293T 样本组成。
- 每条测试 query 都独立检索一个 PolicyContext 并单独得到预测。测试查询仅含特征；shot 可以使用特征和标签。由于 Random 与这个 baseline 的上下文预算不同，汇总表明确记录预算，不把二者差值解释成纯检索策略收益。
- 1000-context baseline 不重新搜索 PolicyContext 参数；`floor_fraction=0.25`、`query_fraction=0.75`、`label_weight=0.5`、`query_representatives=192` 固定写在配置中，运行时不读取旧的搜索产物。
- 逐 query PolicyContext 可使用物理 GPU 4、5、6、7，按细胞和种子拆成四条任务线。每张卡内部把多个不同的 context-query 对合并进一次 TabPFN 前向，并在预测当前块时预取下一块。

DeepPrime-F1 与 PRIDICT2-74bp-F1 是统一输入适配版。F1 注册表含 73 个原始字段，其中 PAM 和相邻碱基等 6 个字段是 DNA 字符串；它们按固定位置与 A/C/G/T 编成 40 个二值通道，替换原来的 6 列后总输入为 107 个数值通道。该编码规则固定，缩放和缺失值参数只在 HEK293T 上拟合。前者保留卷积、双向 GRU 和序列/数值融合骨架；后者保留双序列编码、注意力和融合骨架，并输出单个效率值。OPED 保留公开的三阶序列编码结构。模型名和 checkpoint 元数据会明确记录这些改造。

## 官方权重参考组

`official_reference/` 独立运行 DeepPrime、PRIDICT2 和 OPED 的作者权重，不覆盖本实验自行训练、再用少量目标细胞样本适配的结果。所有仓库、权重、原始补充表和输出路径都由 `configs/official_weights.yaml` 指定；配置只允许物理 GPU 4、5。

- `deepprime_official_base` 使用作者的 HEK293T/PE2 基础模型；`deepprime_official_matched` 使用对应细胞与编辑器的模型。后者可能在训练时见过当前测试来源中的行，只作为同条件上限参考。
- PRIDICT2 分别报告 HEK 与 K562 两个输出头。带 `oof` 的结果在作者提供折号的行上只采用没有训练该行的那一折；没有折号的外部小表使用作者预计算的五折平均。带 `ensemble` 的结果始终使用五折平均，可能包含训练重合。
- `oped_official` 使用作者发布的旧版完整模型文件，通过兼容层严格载入全部参数。该 checkpoint 的全连接宽度为 `1024, 2048, 2048, 1024, 1024, 256`；这也暴露出当前自行训练 OPED 少构造最后一个 256 宽度层的问题，既有自训练结果暂不在参考运行中改写。

参考组按相同的正式测试拆分输出逐行预测与指标，但不会混入主榜排名。运行方式：

```bash
PYTHONPATH=workspace/xudongran/experiments/hek293t_cross_cell_adaptation \
  .venv/bin/python -m official_reference.run smoke

PYTHONPATH=workspace/xudongran/experiments/hek293t_cross_cell_adaptation \
  .venv/bin/python -m official_reference.run all
```

运行会先核验三个官方仓库提交、工作区洁净状态和 OPED 权重的 SHA-256。DeepPrime 按来源表、PRIDICT2 按作者折、OPED 按行块保存中间结果，意外中断后可继续。

## 运行

在仓库根目录执行：

```bash
PYTHONPATH=workspace/xudongran/experiments/hek293t_cross_cell_adaptation \
  .venv/bin/pytest -q workspace/xudongran/experiments/hek293t_cross_cell_adaptation/tests

PYTHONPATH=workspace/xudongran/experiments/hek293t_cross_cell_adaptation \
  .venv/bin/python workspace/xudongran/experiments/hek293t_cross_cell_adaptation/run.py smoke

PYTHONPATH=workspace/xudongran/experiments/hek293t_cross_cell_adaptation \
  .venv/bin/python workspace/xudongran/experiments/hek293t_cross_cell_adaptation/run.py full
```

正式后台启动时，先在环境变量中设置 `BARK_URL`，再用 `pipeline.retry` 包住 `run.py full`。地址不会写入代码、日志或 Git。重跑同一命令会依据状态文件、输入签名和产物校验值跳过已完成工作。

也可以单独执行 `prepare`、`audit`、`smoke`、`profile`、`search_policy`、`contexts`、`tfm`、`tfm_per_query`、`tfm_shot_sweep` 和 `summarize`。每个传统模型还提供自己的 `profile/search/pretrain/targets/full` 入口。

`tfm_shot_sweep` 使用现有最大-shot拆分的嵌套前缀，并固定测试 query。普通细胞运行 4/8/16/32/64-shot，HepG2 运行 2/4/8/12-shot；已完成的 64/12-shot 结果直接复用。该阶段按 42–46 的顺序逐个种子运行，每完成一个种子就在 `runs/formal_v1/results/shot_sweep/through_seed_<seed>/` 写出可独立读取的汇总。

## 恢复与检查

- 神经网络每轮原子保存 `last.pt` 和 `best.pt`，其中 `last.pt` 包含优化器、当前轮数、随机数和数据加载顺序状态。
- MLP、OPED、DeepPrime-F1、PRIDICT2-74bp-F1 的正式 HEK293T 预训练逐轮计算验证集 Spearman 并早停。最大轮数统一为 100，连续无提升等待轮数分别为 10、12、12、12；清单同时记录实际训练轮数、最佳轮数和停止原因，完整逐轮曲线写入 `history.json`。最大轮数只是防止失控的安全上限，通常由早停提前结束。
- 64/12-shot 神经网络微调不再使用固定 8–20 轮。每个候选最多训练 200 轮，连续 25 轮验证 Spearman 不提升时停止；四折各自保存最佳轮次和完整曲线，最终用四折最佳轮次的中位数训练全部适配样本。HepG2 使用其他目标细胞确定的全局候选和轮次。
- 若代码或协议变化导致临时 checkpoint 元数据不兼容，旧文件会先移入 `incompatible_checkpoints/`，随后从头训练，不能静默混用。
- 参数候选或正式训练尚未完成时保留完整恢复 checkpoint；候选的留出预测发布后删除可重新生成的折内 checkpoint，正式模型完成后保留 `best` 并删除 `last`。这避免 OPED 的数百个交叉验证折占满磁盘，同时不损失未完成任务的恢复能力。
- 参数搜索逐候选保存状态、预测和 checkpoint；PolicyContext 分别缓存查询邻居、shot 的联合特征/标签邻居以及最终选择。
- TabPFN 逐查询块保存预测，每块带输入签名和行 ID；中断后只补缺失或失效的块。
- 每个状态文件记录代码提交、尝试次数、心跳、输出路径和 SHA-256 校验值。失效输入不会被当作完成结果复用。
- `smoke` 在真实数据和真实设备上逐个检查训练、保存、重载、从 `last` 恢复、shot 微调和无标签测试推理，并实际加载 TabPFN v3 权重。
- `profile` 分别测预训练、64-shot、12-shot 和推理批量。逐 query TabPFN 还验证批次顺序与相邻任务不会改变预测排序，只选择峰值显存低于显卡容量 88%、且吞吐量接近最佳值的配置。1000-context 的实测中，48 对一批达到约 2.18 query/s，峰值约 24.3 GB；96 对会内存溢出。
- 失败任务会 Bark 并自动重试两次；恢复成功、预训练完成、模型测试完成和最终排名也会 Bark。
- 正式启动要求至少保留 20 GiB 空间；按当前模型大小和清理策略，预计本实验运行产物约占 5–10 GiB。

主要输出位于 `runs/formal_v1/`：

- `splits/`：冻结的数据拆分和校验值；
- `profiles/`：批量、速度和峰值显存；
- `models/`：搜索结果、预训练 checkpoint 和各目标微调结果；
- `contexts/`、`retrieval_cache/`：上下文行 ID 和检索缓存；
- `predictions/`：逐行预测；
- `states/`、`logs/`：恢复状态、心跳和日志；
- `results/`：逐任务指标、每细胞五种子均值/区间、主要宏平均和最终排名。

适合协作和版本追踪的小型结果表发布在 [`reports/formal_v1/`](reports/formal_v1/README.md)。其中同时包含主实验的 315 个运行汇总、官方权重的 165 个运行汇总、逐权重污染审计以及来源校验信息。模型权重、逐行预测和缓存仍保存在被 Git 忽略的 `runs/` 中。

完整实验设计和验收条件见 [goal.md](goal.md)。
