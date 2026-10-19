# PRIDICT2 纯生成器实现与全面验收报告

更新日期：2026-08-12

## 最终结论

经上游差分、序列不变量、特征契约、批次容错、文件输出、依赖、打包和性能审计，
当前实现符合既定的“PRIDICT2 纯生成器 + 冻结73列特征 + TFM对接”边界。

生产路径不会加载 PRIDICT2、DeepCas9、Torch 或 TensorFlow，也不运行编辑效率模型；
候选表、nicking guide 表、primer 表和73列特征表均不含编辑效率 score、prediction、
rank 或 percentile。`workspace/wangheyi/external/PRIDICT2` 仅作为许可和回归参照，不是运行时依赖。

已实现：

- PE2-NGG pegRNA 候选；
- 无活性评分的 PE3/PE3b nicking guide；
- Primer3 NGS primer；
- 每个唯一 PE2 `design_id` 对应的冻结73列 `F1_sequence_v1` 特征；
- Python API、单条/批量 CLI、Parquet/CSV 分表、结构化错误和 manifest。

## 上游候选等价性

上游参照直接运行冻结快照中的 `pridict2_pegRNA_design.py`，仅以零值桩替换
PRIDICT2/DeepCas9 预测，使上游自身的枚举、PE3和Primer3路径继续执行。比较时排除
分数、排名、百分位和上游自带的Tm字段。

### README官方smoke样例

以
`target_strand + spacer_u6 + PBS + RTT + PBS长度 + RT overhang + RTT长度 + 编辑位置`
组成候选键：

| 检查项 | 结果 |
|---|---:|
| 上游候选 / 新生成器候选 | 765 / 765 |
| 正链 / 反链 | 459 / 306 |
| PBS范围 | 7–15 nt |
| RT overhang范围 | 3–19 nt |
| 候选键集合 | 完全一致 |
| 候选键SHA-256 | `4c38ec4f0e7f36a235b38f436790028b8dee4d360c17a1f7c925f0f65f2b1482` |
| PE3/PE3b guide | 41条，逐字段一致 |
| NGS primer | 序列、产物长度和penalty一致 |

PBS、RT overhang、RTT、scaffold、pegRNA、PCR Golden Gate寡核苷酸和Anza克隆
寡核苷酸也全部逐字段一致。

### 上游五个官方批量样例

| 样例 | 编辑类型 | PE2候选 | Fw/Rv | nicking guide | 对照结果 |
|---|---|---:|---:|---:|---|
| deletion1 | 10-bp删除 | 459 | 306/153 | 43 | 完全一致 |
| replacement1 | 1-bp替换 | 459 | 306/153 | 7 | 完全一致 |
| insertion1 | 3-bp插入 | 612 | 306/306 | 52 | 完全一致 |
| multireplacement1 | 连续多碱基替换 | 459 | 306/153 | 7 | 完全一致 |
| separatedreplacement1 | 分离多位点替换 | 153 | 0/153 | 7 | 完全一致 |

这些样例的候选集合、全部构建序列、PE3/PE3b分类、PAM disruption、nicking
寡核苷酸和NGS primer均与上游一致。Primer3 penalty的最大差异为浮点CSV序列化造成的
约 `5.6e-17`。

此外使用固定随机种子 `20260812` 审计了18个独立序列背景，覆盖1/2/5-bp替换、
1/3/8-bp插入和1/3/8-bp删除。共比较8,721条PE2候选和431条nicking guide，
逐字段差异为0。

## 序列规范与73列特征

- 上游把U6表达修饰 spacer 写成“G + 靶序列末端19 nt”；新实现将其保存为
  `spacer_u6`，并从靶序列单独恢复真正的20-nt `spacer`。
- PBS和RTT统一为pegRNA转录本5′→3′方向，且逐候选验证
  `extension == RTT + PBS`。
- 编辑位置采用“切口后第一位为1”，RTT原始/编辑序列可精确重演替换、插入或删除，
  RHA与配置的RT overhang一致。
- PAM、局部碱基、原始RTT和74-nt靶窗口均从原始/编辑后靶序列重建。
- `tfm_feature_frame()` 仅返回以 `design_id` 为索引、严格按注册表排序的73列；
  不填补、不编码、不缩放，也不加入PE3、primer或环境上下文。
- 官方smoke样例765个设计的73列特征均为 `complete`，没有非预期缺失。
- `design_id` 与请求名称无关；相同设计跨请求得到相同ID，特征表按ID去重。

为避免未来环境改变Tm数值，特征依赖已冻结为 Biopython 1.88 和 ViennaRNA 2.7.2；
Primer3固定为 primer3-py 2.3.0。版本同时写入输出manifest。

## 全面软件审计中发现并修复的问题

1. **请求提交非原子**：特征计算中途失败时，旧路径可能保留该请求的候选并追加重复
   request行。现改为请求级事务提交；失败请求不产生半成品，其他请求继续运行。
2. **意外异常未结构化**：第三方特征库的非预期异常可能终止整个批次。现统一记录为
   `internal / unexpected_generation_error`，同时不拦截进程级 `BaseException`。
3. **配置验证过晚**：空PBS/RT范围、非正编辑距离和非正最大编辑长度此前可能在空批次
   中漏过。现由 `GenerationConfig` 创建时立即拒绝，并规范化重复长度。
4. **空批次和CSV空值**：现明确拒绝空请求列表、空CSV以及 `sequence_name`/`editseq`
   空值；重复名称仍在运行前拒绝。
5. **输出可能半写入**：现先写同一父目录下的临时目录，全部表和manifest成功后再原子
   替换；失败会清理临时结果。非空目录或同名普通文件均拒绝覆盖。
6. **Primer3异常边界**：补充捕获Primer3运行时异常并转换成primer阶段结构化错误。
7. **Biopython版本漂移**：依照冻结特征注册表，将宽松版本范围改为精确的1.88。
8. **性能脚本RSS累计**：1/10/100规模现各自在全新子进程中测量，避免前一次运行的
   `ru_maxrss` 和缓存污染下一规模。

## API、CLI、打包与防泄漏验收

- 全仓库44项测试通过，Ruff全量检查通过，`uv lock --check`通过。
- API混合批次可同时返回成功、已知输入错误、无候选、primer失败和内部异常；单条失败
  不终止同批其他请求。
- Parquet空表使用显式Arrow类型；CSV和Parquet产生相同候选集合。
- 重复运行得到相同ID、排序、manifest和候选集合；非空输出拒绝覆盖。
- 新wheel已在仓库外的全新Python 3.11.15环境安装并运行：765条候选、765行特征、
  41条nicking guide、1对primer、0错误。
- wheel包含PRIDICT2 MIT `NOTICE`；导入生成器后未加载Torch、TensorFlow或PRIDICT
  模块。
- 上游来源文件SHA-256为
  `b9e13ec84b20a41c3f8ca36c605dd5706582437ac24db179fcef0848d20142ea`。

## 性能

同一台Apple Silicon Mac上使用同一官方输入，通过 `/usr/bin/time -l` 单次测量：

| 流程 | Python | 时间 | 最大常驻内存 |
|---|---:|---:|---:|
| 新生成器：候选 + 73列特征 + Parquet | 3.11.15 | 0.95 s | 143,310,848 B |
| 原版：候选 + PRIDICT2双模型推理 | 3.10.20 | 7.80 s | 845,332,480 B |

本次输入上，新流程墙钟时间减少约87.8%，最大常驻内存减少约83.1%。这只说明移除
模型推理后的软件成本下降，不代表新的生物学排序性能更好。

1、10、100请求的详细结果位于
[`reports/pridict2_generator_benchmark.json`](reports/pridict2_generator_benchmark.json)。
三个规模均在独立子进程中运行；重复相同编辑时，候选表保留每个请求的行，而特征表按
来源无关的 `design_id` 去重。

## 固定边界

- 当前只支持PE2-NGG候选空间。
- 16–40 bp编辑允许生成但明确标记为超出PRIDICT2论文验证范围；超过40 bp拒绝。
- 为保持官方golden兼容，99-bp侧翼可以运行但记录低于文档100-bp的警告；少于99 bp
  拒绝。
- PE3/PE3b只生成和分类，不计算DeepCas9或其他活性分数。
- NGS primer为请求级结果，不进入73列TFM矩阵。
- 本模块止于73列序列特征，不执行TFM训练、预测、填补、缩放或排名。
- 未修改DeepPrime/PRIDICT2冻结数据集、现有模型实验或DLD1密封测试。
