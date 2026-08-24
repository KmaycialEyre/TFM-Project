# DeepPrime + PRIDICT2 统一数据流水线

本目录是 `src/tfm_pe/data/unified/` 在提交 `c83e1af` 的工作区内副本。它保留原始
v1.1 数据合同、工作簿解析、特征计算和完整校验逻辑，同时做了三项局部调整：

- 输入、输出路径由 `configs/runtime.yaml` 管理，默认读取项目共享的两份原始工作簿；
- 所有生成文件只写入 `workspace/xudongran/data/`，不修改根目录数据和其他工作区；
- 额外生成一张宽表，把干净标签、规范序列、74 nt 靶序列和 F1 特征按稳定标识符连接。
- 工作表解析和序列特征计算默认使用 32 个进程；可在运行配置中调整，也可传入 `--workers`。

宽表的标签列是 `editing_efficiency_fraction`，单位为 0 到 1 的比例。它是完整来源的
“干净合并表”，还没有应用某个实验的数据划分，其中包含密封测试细胞 DLD1。开始训练前
必须先按实验配置过滤细胞，并按 `target_locus_id` 分组；不能把标识符、来源列、上游分割
或上游模型预测当作特征。

从仓库根目录运行：

```bash
# 只核验原始工作簿
.venv/bin/python workspace/xudongran/scripts/build_unified_data.py audit

# 一次完成正式包、宽表和两轮校验
.venv/bin/python workspace/xudongran/scripts/build_unified_data.py build-all

# 以后复核已有产物
.venv/bin/python workspace/xudongran/scripts/build_unified_data.py verify
.venv/bin/python workspace/xudongran/scripts/build_unified_data.py materialize
```

默认产物：

- `data/prime_editing_unified/v1.1/`：来源保真的版本化数据包；
- `data/prime_editing_training_wide_v1.1.parquet`：模型训练宽表；
- `data/prime_editing_training_wide_v1.1.audit.json`：宽表行数、来源、细胞系和空值审计。

这里的 `data/` 指 `workspace/xudongran/data/`。整个目录由本工作区的 `.gitignore`
排除，只提交代码、配置和测试。
