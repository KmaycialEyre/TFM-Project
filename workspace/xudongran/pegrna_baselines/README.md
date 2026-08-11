# pegRNA 预测模型重训练框架

这个目录把相关工作接成统一的回归接口。评测只使用我们自己训练的权重；官方仓库用于核对网络结构、输入特征和许可证，不加载其中的模型参数。

## 能力边界

| 名称 | 当前实现 | 现有 DeepPrime 表能否训练 | 说明 |
|---|---|---:|---|
| `deepprime` | DeepPrime 的卷积、双向 GRU 和数值特征融合网络 | 是 | 从随机参数开始训练，标签在训练时做 `log(1+y)` 变换。 |
| `oped` | OPED 的 1/2/3-mer 编码和编码器—解码器 Transformer | 是 | PBS、RTT 可由表中的掩码序列无损恢复；47 bp 靶序列取 74 bp 布局的前 47 bp。网络从随机参数开始；长度不足 3 nt 的序列用末端碱基补到 3 nt，避免高阶编码为空。 |
| `pridict2_74bp` | 双序列编码、局部/全局注意力和数值特征融合 | 是 | 这是明确标记的 74 bp 适配版。原生 PRIDICT2 需要编辑两侧各至少 100 bp，不能与它混写为同一个结果。 |
| `easyprime` | 原论文的 21 个输入字段和 XGBoost 训练器 | 否 | 当前表缺 10 个 RNA 局部可及性特征和 `dPAM`；缺字段时会停止，不会填零。 |
| `xgboost_deepprime_features` | 使用相同 24 个数值字段的树模型控制组 | 是 | 便于区分“树模型”与“序列网络”的收益，不冒充 EasyPrime。 |
| `epridict_light/full` | 按官方字段定义重新训练 XGBoost | 否 | 需要 hg38 坐标和 ENCODE 染色质信号。轻量数据约 5.3 GB，完整数据约 624 GB；目前没有下载。 |
| `pridict2_native` | 原生能力检查 | 否 | 还缺长序列和候选级训练张量；已有 `pridict2_74bp` 作为单独适配实验。 |
| `optiprime` | 可用性检查 | 否 | 尚未发现公开训练代码或完整模型定义。 |

## 数据契约

DeepPrime 和 74 bp PRIDICT2 适配版需要两条对齐的 74 bp 序列、24 个数值特征和 `editing_efficiency`。OPED 需要：

- `target_sequence_47`
- `pbs_sequence`
- `rtt_sequence`
- `editing_efficiency`（训练时）

`prepare` 命令会从公开补充表中保留原始序列，并生成这些 OPED 字段。所有表和检查点都写到 Git 忽略的 `logs/`、`models/checkpoints/` 中。

## 固定数据划分

下面的命令生成与现有跨细胞实验一致的数据设置：HeLa 按靶位点分成 20% 有标签校准集和 80% 留出查询集；训练上下文固定为 8,023 行；候选源池最多 20,000 行。查询标签只用于最后计算指标。

```bash
cd /home/z/Projects/TFM-Project
.venv/bin/python workspace/xudongran/scripts/pegrna_baselines.py prepare \
  --workbook data/deepprime/raw/1-s2.0-S0092867423003318-mmc2.xlsx \
  --output-dir workspace/xudongran/logs/pegrna_baselines/tables
```

先查看每个模型缺什么输入：

```bash
.venv/bin/python workspace/xudongran/scripts/pegrna_baselines.py preflight \
  --input workspace/xudongran/logs/pegrna_baselines/tables/final_train.parquet \
  --model all --operation train
```

## 训练与评测

完整评测会先在 HeLa 校准集内部选择最佳轮数，再用完整的 8,023 行上下文从头训练，最后预测共同的 HeLa 查询集。选择指标是 Spearman 等级相关系数。

```bash
# DeepPrime 使用 GPU 4
.venv/bin/python workspace/xudongran/scripts/pegrna_baselines.py evaluate \
  --model deepprime --device cuda:4 \
  --tables-dir workspace/xudongran/logs/pegrna_baselines/tables \
  --checkpoint workspace/xudongran/models/checkpoints/deepprime_ours.pt \
  --predictions workspace/xudongran/logs/pegrna_baselines/deepprime_predictions.parquet \
  --report workspace/xudongran/logs/pegrna_baselines/deepprime_result.json

# OPED 或 74 bp PRIDICT2 适配版使用 GPU 5
.venv/bin/python workspace/xudongran/scripts/pegrna_baselines.py evaluate \
  --model oped --device cuda:5 \
  --tables-dir workspace/xudongran/logs/pegrna_baselines/tables \
  --checkpoint workspace/xudongran/models/checkpoints/oped_ours.pt \
  --predictions workspace/xudongran/logs/pegrna_baselines/oped_predictions.parquet \
  --report workspace/xudongran/logs/pegrna_baselines/oped_result.json
```

也可以分别调用 `train` 和 `predict`。命令行会拒绝 `cuda:0/1/2/3/6/7`。路径全部来自 `configs/pegrna_baselines.json`，可用环境变量 `PEGRNA_BASELINES_CONFIG` 切换配置，没有写死其他人的工作区。

## 外部源码

服务器私有资源位于被 Git 忽略的 `external/pegrna_baselines/`。固定版本记录在配置中。以后补依赖或数据时继续使用“关闭代理 + 镜像”的下载方式；ePRIDICT 的大体积染色质文件不会自动下载。
