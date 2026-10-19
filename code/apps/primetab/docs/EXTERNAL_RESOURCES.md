# 重新运行所需的外部资源

以下命令均在恢复后的代码根目录执行。使用 Python 3.11 和 `requirements.txt` 中的完整依赖。CPU 可生成候选、处理数据和复算保存结果；重新评分及邻居缓存构建需要 NVIDIA CUDA 显卡。历史评分环境为 Linux、PyTorch 2.8.0、32 GB Tesla V100。

## 1. 重建完整输入

```bash
python -m pip install -r requirements.txt
python main.py rebuild-data --workers 8
```

程序从 `data/sources.json` 下载两份固定工作簿并核对 SHA-256，再调用 `unified_data build-all` 清洗、计算特征及核验。输出为 `outputs/rebuilt_data/` 与 `data/training_wide.parquet`；后者与冻结实验配置一致。特征计算可能耗时较长。已有工作簿可直接使用：

```bash
python main.py rebuild-data --workers 8 \
  --deepprime /path/to/1-s2.0-S0092867423003318-mmc2.xlsx \
  --pridict2 /path/to/41587_2024_2268_MOESM3_ESM.xlsx
```

`/path/to/` 需替换为本机位置。出版平台可能要求手动下载，文件须通过同样的校验。输出位置可用 `--output` 和 `--wide-table` 调整，后续准备须使用对应宽表。许可记录见 [DATA_LICENSES.md](DATA_LICENSES.md)。

## 2. 准备模型和参考资源

固定模型：[Prior-Labs/tabpfn_3](https://huggingface.co/Prior-Labs/tabpfn_3)，版本 `e923ba9be85784206c9e2f43b0035c84d5fd5747`，文件 `tabpfn-v3-regressor-v3_default.ckpt`。

运行者先阅读 [权重许可](../third_party/TabPFN/WEIGHTS_LICENSE) 和官方页面，并取得所需访问权限。以下命令下载固定版本、核对权重指纹，再构建完整 WebUI 资源：

```bash
python prepare_resources.py --resources external_resources \
  --download-weight --device cuda:0
```

如需身份验证，先取得模型访问权限，并在本机设置 `HF_TOKEN` 环境变量。脚本不会代为接受许可。也可使用已有权重：

```bash
python prepare_resources.py --resources external_resources \
  --weight-file /path/to/tabpfn-v3-regressor-v3_default.ckpt --device cuda:0
```

权重为 233,289,807 字节，SHA-256 为 `311ce18d97e9533d8585eaadafe040fbdd8070533209ed8696641dadc97a7301`。脚本按冻结来源清单的文件顺序拟合特征转换器，核对记录与靶位点，再调用原实验的参考样本和邻居缓存实现。保留原策略、随机种子 42、16 条 HeLa 样本和总计 1,000 条上下文。

完整资源目录包含：

```text
external_resources/models/tabpfn-v3-regressor-v3_default.ckpt
external_resources/data/tfm_features/transformer.npz
external_resources/data/tfm_features/source_scaled.npy
external_resources/data/design_assets/source_labels.npy
external_resources/data/design_assets/source_meta.parquet
external_resources/data/design_assets/floor_order.npy
external_resources/data/design_assets/hela_scaled.npy
external_resources/data/design_assets/hela_meta.parquet
external_resources/data/design_assets/hela_source_neighbors.npz
external_resources/resource_manifest.json
```

准备记录包含输入指纹、样本数量、顺序校验值、策略和输出指纹。使用 `--features-only` 可在 CPU 上只生成特征及参考样本；记录会标明 `ready_for_scoring=false`，此时仍缺模型或 CUDA 邻居缓存。显存不足可降低 `--query-batch-size`，默认 64。设备支持 `cuda:0` 至 `cuda:3`。

## 3. 生成、评分和筛选

```bash
python main.py design --input webui/examples/edit-task-example.csv \
  --resources external_resources --device cuda:0 --pair-batch-size 4 \
  --output outputs/design_scored
```

使用新的空输出目录。`outputs/design_scored/results.csv` 保存候选、预测效率及任务内排名。按 `source_task_row` 分组，优先查看 `rank=1` 的候选。分数用于候选排序，实际编辑效率需要细胞实验测量。

WebUI 使用同一资源目录：

```bash
python webui/server.py --resources external_resources --device cuda:0
```

打开 <http://127.0.0.1:8765>，点击“使用示例”即可生成、评分和导出。导出表包含 `candidate_id`、`track`、`model`、`run_version`、`notes`、序列、预测和排名。

主实验 PRISM 的小规模新推理可运行：

```bash
python main.py predict --models prism --cells A549 --seeds 42 --limit 16 \
  --resources external_resources --device cuda:0 --pair-batch-size 4 \
  --output outputs/prism_example
```

## 其他实验资源与本次检查范围

| 计算任务 | 额外资源与入口 |
|---|---|
| 五个自训练基线 | `python main.py train`；依赖重建宽表，权重输出遵循 `configs/` 与 `src/models/`。新基线推理须把训练输出按冻结配置布置到 `models/baselines/`。 |
| 官方模型 | `third_party/sources.json`、`configs/official_weights.yaml` 记录固定 DeepPrime、PRIDICT2、OPED 文件及指纹；入口 `python main.py official`。 |
| OptiPrime | `requirements-optiprime.txt` 与 [第三方来源](../third_party/NOTICE.md)；[扩展实验复现](RESEARCH_REPRODUCTION.md) 列出入口。 |

2026-10-02 修正的入口经过命令检查、小规模 CPU 资源构建和候选生成检查。完整宽表重建、权重下载与 CUDA 新评分未在此次 macOS 检查中执行。保存结果复算的检查记录见 [修正验证记录](validation/submission_repairs_20261002.json)。正式 ZIP 不包含外部运行资源，运行者按上述步骤准备。
