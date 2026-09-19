# 扩展实验复现

从提交包根目录运行。保存结果复算使用`requirements-verify.txt`；重新执行模型实验需按[外部资源说明](EXTERNAL_RESOURCES.md)准备权重与输入，主环境见根目录`requirements.txt`。实验代码保留历史算法标识和冻结结果，通过相对路径访问包内资源。

```bash
# 自动设计
python main.py design --help
# 早期HeLa共享上下文实验
python research_run.py hela-context --help
# 跨文献目标数据适配
python research_run.py cross-literature --help
# 特征扰动
python research_run.py mechanism --help
# 官方OptiPrime评测
python research_run.py optiprime --help
# OptiPrime配对数据少样本适配
python research_run.py few-shot --help
```

各实验README和配置提供完整参数。`research_run.py`设置包根目录和必要的Python导入路径，所有参数直接传给原实验入口。历史配置中的GPU编号记录了原始运行分配；重新运行时根据本机可见设备调整配置或命令参数。运行输出应指向新目录，避免覆盖随包冻结结果。

OptiPrime公开模型采用JAX/Flax，其历史环境为Python 3.10.20，版本锁定文件为`requirements-optiprime.txt`。可使用以下独立环境，避免影响主实验依赖：

```bash
python3.10 -m venv .venv-optiprime
.venv-optiprime/bin/python -m pip install -r requirements-optiprime.txt
.venv-optiprime/bin/python -m pip check
python research_run.py optiprime --run-dir outputs/optiprime_replay --seeds 42 43 44 45 46
```

公开代码位于`third_party/OptiPrime/`，五组发布权重按固定上游版本获取。反应图、网络定义和输入映射随源码提供。OptiPrime扩展环境的干净安装与重新推理未在本次整理中重跑；保存结果的CPU复核已经通过。

少样本配对实验使用`projects/unify_tfm/run_real_benchmark.py`，原始工作簿位于`data/optiprime/`。完整结果保存在`reports/optiprime_nextgen_20260915/`，并包含原始划分、逐条预测与不使用模型的独立验证脚本。

本包内部符号链接复用同一份冻结划分与主实验预测。完整复制或解压时应保留目录结构及符号链接。资源完整性由根目录`SHA256SUMS.json`核对。
