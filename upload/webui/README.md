# PrimeTab WebUI

从目标编辑序列开始生成 pegRNA 候选，再使用 PRISM 预测 HeLa 场景下的编辑效率。页面展示候选生成、逐批评分进度、排名和评分分布，支持停止与结果下载。

## 启动

在本机安装 Python 3.11 和主包 `requirements.txt` 中的依赖。候选生成在 CPU 上运行；实际评分需要本机 NVIDIA CUDA 显卡，以及本机保存的模型与参考数据。将这些资源放在 `upload/external_resources/`，或通过 `--resources` 指定其他本机目录。

在 `upload/` 目录运行：

```bash
python webui/server.py --resources ./external_resources --device cuda:0
```

也可使用 `bash webui/start.sh`；该脚本默认使用 `python3`，可通过 `PRIMETAB_PYTHON` 指定自己的 Python 解释器。浏览器打开 <http://127.0.0.1:8765>。

页面、候选生成和评分进程均在本机运行，只读取本机资源目录。服务默认将任务保存在 `upload/outputs/webui/`。未准备评分资源时，仍可生成、查看和下载候选；评分按钮会保持禁用。页面刷新后恢复最近的设计任务。服务重启后，已生成的候选仍可评分；中断的任务可点击“修改设计”重新生成。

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

参考数据须与冻结的特征转换器、邻居缓存和策略版本一致。当前使用验证集选定的 16 条 HeLa 样本、总计 1,000 条上下文，排除当前设计中的相同靶位点，模型种子为 42。任务目录记录输入、结果、上下文选择摘要与运行日志。

## 从编辑序列生成候选

1. 粘贴目标 DNA 序列，用一组圆括号标出编辑：替换 `(A/G)`、插入 `(+AT)`、删除 `(-AT)`。编辑位置两侧各需至少 99 个碱基。
2. 设置 PBS（引物结合区）长度和 RTT（逆转录模板）在编辑位置后的延伸长度。支持单个长度 `13`、范围 `7-15` 或列表 `7;9;11`。默认值沿用生成器的 `7-15` 和 `3-19`。
3. 点击“生成候选”。完成后查看候选的 spacer、PBS 和 RTT 长度，并可下载候选 CSV。
4. 点击“开始评分”。评分直接使用本次已生成的候选；完成后页面自动回到顶部，展示统计与图表，并可下载带评分的完整结果。

“使用示例”会填入序列与设计参数，可生成 4 条候选。输入序列、任务名称与参数保存在任务目录；“修改设计”会带回这些输入，供再次生成。

一次设计支持一处编辑，序列最长 10,000 个字符；长度参数在 1～100 之间，PBS 与 RTT 的长度组合最多 256 种，生成后的候选最多 5,000 条。“更多选项”中可设置最大编辑距离与最大编辑长度。生成和评分阶段都可以停止。

任务接口为 `POST /api/designs`，接收 `editseq`、可选的 `name` 及上述长度参数。`POST /api/jobs/{id}/start` 启动评分，`GET /api/jobs/{id}/candidates` 下载生成候选。后台使用现有生成器的数据格式保存输入。历史 CSV 接口与[候选示例](examples/primetab-example.csv)保留用于脚本和回归验证。

结果保留原始预测值，页面以百分比显示，下载中同时提供小数和百分比。预测值未截断；排序用于候选比较，真实实验效果待验证。结果不包含置信度估计。

## 演示与录屏

[此前版本的评分操作录屏](../../demo/primetab-webui.mp4)保存在仓库根目录的 `demo/`。该录屏展示 CSV 入口；当前版本从生成器表单开始。


1. 打开页面，点击“使用示例”。若已显示结果，点“新任务”。
2. 将浏览器窗口放大；Mac 按 `Shift + Command + 5`，选“录制所选部分”，框住网页区域。
3. 开始录制，点击“生成候选”，待候选列表出现后点击“开始评分”。
4. 等待进度和 RNA 条目更新，实际耗时随候选数量与环境变化。
5. 完成后页面自动回到顶部，数字与柱状图依次展开。停留约 3 秒，点“导出结果”，结束录制。

顶部结果区使用先快后慢的缓动、轻微上移和错开出现的柱形。开启系统“减少动态效果”时直接显示最终结果。

## 检查

```bash
python -m pytest -q webui/test_webui.py
```

[设计说明](DESIGN.md) · [验证记录](validation.json)
