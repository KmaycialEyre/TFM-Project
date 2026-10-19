# PrimeTab WebUI

在居中的输入框填写目标编辑序列，点击圆形发送按钮，系统自动生成 pegRNA 候选并使用 PRISM 预测 HeLa 场景下的编辑效率。生成和评分在同一个蓝色面板中连续呈现，完成后直接展示结果。

## 启动

首次准备请按 [外部资源步骤](../docs/EXTERNAL_RESOURCES.md) 执行 `main.py rebuild-data` 与 `prepare_resources.py`。后者从完整输入构建下面列出的特征和缓存，并验证固定权重。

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

1. 在中央输入框粘贴 DNA 序列，用一组圆括号标出编辑：替换 `(A/G)`、插入 `(+AT)`、删除 `(-AT)`。两侧各需至少 99 个碱基；输入框中的信息按钮可查看格式。
2. 按需展开下方“设计参数”，设置 PBS（引物结合区）长度和 RTT（逆转录模板）在编辑位置后的延伸长度。默认值为 `7-15` 和 `3-19`，也支持单值或逗号分隔的列表。
3. 点击圆形发送按钮，或使用 `⌘ Enter` / `Ctrl Enter`。按钮展开为蓝色面板，实际生成的候选序列在面板中滚动，评分自动开始。
4. 完成后最优序列停驻并转入结果卡片，下方按预测效率排列候选。点击“导出”下载评分结果；结果卡片下方可查看排名与分布图表。

“使用示例”会填入 HEK4 位点的 401 个碱基序列：编辑位置两侧各 200 个碱基，中心为 `(G/T)` 单碱基替换。PBS 长度为 `7-15`，RTT 编辑后延伸为 `3-19`，共 153 种长度组合，实际生成 1,377 条候选，包含 9 条不同的靶向序列。2026-09-28 全量预测的最高效率为 40.46%，中位数为 5.39%；[完整结果](../results/demo_hek4_20260928/README.md)保留原始预测与运行设置。“修改输入”保留本次输入，“重新设计”回到空白输入框。返回时蓝色面板收回发送按钮。停止操作会取消正在运行的任务。

一次设计支持一处编辑，序列最长 10,000 个字符；长度参数在 1～100 之间，PBS 与 RTT 的长度组合最多 256 种，生成后的候选最多 5,000 条。“设计参数”中可设置最大编辑距离与最大编辑长度。生成和评分阶段都可以停止。

任务接口为 `POST /api/designs`，接收 `editseq`、可选的 `name` 及上述长度参数。网页同时传入 `auto_score: true`，由服务端在生成成功且评分资源可用时自动衔接评分；省略该参数保留仅生成行为。`POST /api/jobs/{id}/start` 启动评分，`GET /api/jobs/{id}/candidates` 下载生成候选。后台使用现有生成器的数据格式保存输入。历史 CSV 接口与[候选示例](examples/primetab-example.csv)保留用于脚本和回归验证。

结果保留原始预测值，页面以百分比显示，下载中同时提供小数和百分比。预测值未截断；排序用于候选比较，真实实验效果待验证。结果不包含置信度估计。

## 演示与录屏

[此前版本的评分操作录屏](../../demo/primetab-webui.mp4)保存在仓库根目录的 `demo/`。该录屏展示 CSV 入口；当前版本从中央序列输入框开始，自动连续生成和评分。


1. 打开页面，点击“使用示例”。若已显示结果，点“新任务”。
2. 将浏览器窗口放大；Mac 按 `Shift + Command + 5`，选“录制所选部分”，框住网页区域。
3. 开始录制，点击圆形发送按钮，系统自动完成候选生成与评分。
4. 等待进度和 RNA 条目更新，实际耗时随候选数量与环境变化。
5. 完成后最优序列停驻，蓝色面板转为结果卡片。停留约 3 秒，点击“导出”，结束录制。

发送、计算和结果共享同一个圆角面板。动效连接按钮扩展、真实序列滚动、最优序列停驻与结果展开。开启系统“减少动态效果”时直接显示各阶段状态。

## 检查

```bash
python -m pytest -q webui/test_webui.py
```

[设计说明](DESIGN.md) · [验证记录](validation.json)
