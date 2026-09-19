# PrimeTab WebUI

上传 CSV，使用 prism 为 HeLa 场景下的 pegRNA 候选预测编辑效率。页面展示真实运行阶段、逐批完成的条目、排序和评分分布，支持停止与结果下载。

## 启动

在本机安装 Python 3.11 和主包 `requirements.txt` 中的依赖。实际评分需要本机 NVIDIA CUDA 显卡，以及本机保存的模型与参考数据。将这些资源放在 `upload/external_resources/`，或通过 `--resources` 指定其他本机目录。

在 `upload/` 目录运行：

```bash
python webui/server.py --resources ./external_resources --device cuda:0
```

也可使用 `bash webui/start.sh`；该脚本默认使用 `python3`，可通过 `PRIMETAB_PYTHON` 指定自己的 Python 解释器。浏览器打开 <http://127.0.0.1:8765>。

页面和评分进程均在本机运行，只读取本机资源目录。服务默认将任务保存在 `upload/outputs/webui/`。未准备评分资源时，可启动页面并查看 CSV；评分按钮会保持禁用。再次启动服务可查看已完成的任务，中断的任务需重新上传。

外部资源目录需要：

```text
models/tabpfn-v3-regressor-v3_default.ckpt
data/tfm_features/transformer.npz
data/tfm_features/source_scaled.npy
data/design_assets/source_labels.npy
data/design_assets/source_meta.parquet
data/design_assets/floor_order.npy
data/design_assets/hela_scaled.npy
data/design_assets/hela_meta.parquet
data/design_assets/hela_source_neighbors.npz
```

参考数据须与冻结的特征转换器、邻居缓存和策略版本一致。当前使用验证集选定的 16 条 HeLa 样本、总计 1,000 条上下文，排除上传任务中的相同靶位点，模型种子为 42。任务目录记录输入、结果、上下文选择摘要与运行日志。

## CSV

- [候选示例](examples/primetab-example.csv)：24 条候选，包含序列、靶序列和 73 个冻结特征。可从页面直接下载。可选 `rna_id` 须唯一；完整列名以示例为准。
- [编辑任务示例](examples/edit-task-example.csv)：一项编辑，先生成 4 条候选，再评分。使用已有生成器的 `editseq`、PBS 长度、RTT 同源臂长度等参数格式。

CSV 使用 UTF-8，最大 10 MB；一次最多 5,000 条候选或 20 项编辑任务，生成后的候选也受 5,000 条限制。空白数值特征沿用冻结转换器的缺失值处理；非数值和无限值会报错。

结果保留原始预测值，页面以百分比显示，下载中同时提供小数和百分比。预测值未截断；排序用于候选比较，真实实验效果待验证。结果不包含置信度估计。

## 演示与录屏

[评分操作录屏](../../demo/primetab-webui.mp4)保存在仓库根目录的 `demo/`，与提交代码包并列。


1. 打开页面，先下载“示例 CSV”。若已显示结果，点“新任务”。
2. 将浏览器窗口放大；Mac 按 `Shift + Command + 5`，选“录制所选部分”，框住网页区域。
3. 开始录制，点“选择文件”，选择示例，再点“开始评分”。
4. 等待进度和 RNA 条目更新。24 条示例在验证机器上约需 24 秒，实际耗时随环境变化。
5. 完成后页面自动回到顶部，数字与柱状图依次展开。停留约 3 秒，点“下载 CSV”，结束录制。

顶部结果区使用先快后慢的缓动、轻微上移和错开出现的柱形。开启系统“减少动态效果”时直接显示最终结果。

## 检查

```bash
python -m pytest -q webui/test_webui.py
```

[设计说明](DESIGN.md) · [验证记录](validation.json)
