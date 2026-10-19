# UniPE：异质知识统一、域冲突与成本不对称实验——执行任务书

日期：2026-09-12。执行者：本机 Cursor，用户指定 Grok 4.6。
项目根目录：`/Users/sunxiran/meeeee/research/tfmgeneedit`。

## 0. 这是执行任务，不是只写建议

请独立检查项目，在本机完成可执行的研究基础设施、证据审计、测试和资源允许的真实小规模实验。不要只复述本任务书，不要以一份路线图作为完成。分阶段推进，每阶段写入状态文件；需要外部资源时交付已经验证的实现及具体阻塞，不得把未运行实验写成完成。

用户的核心意图：UniPE 是 unify 的工作。我们希望尽量吸收不同研究、实验室、技术时代、细胞及实验条件的数据，使分散观测成为共同知识。细胞迁移是 motivation 之一，实验室和时代自然产生的域偏移同样重要。便宜细胞到贵细胞是高价值应用，不是整个方法的定义。需要 corner case 的挖掘、数学抽象、机制探究和问题解决，而不是只提高平均分或包装 BO。

中心研究问题：哪些规律能共享，哪些差异必须保留？冲突时应借用、校准、降权还是不用？证据不足时，哪些新实验最有价值？

## 1. 权限与边界

- 先读适用的 AGENTS.md、项目 README、现有实验协议，记录 git 状态与 commit；保留全部既有修改。不 reset、不切换已有工作分支、不删除历史实验、不覆盖原始数据/报告。不自动 commit、push、发 PR。
- 本次允许在本项目新增任务专用代码、配置、测试、报告并运行本机资源可承受的诊断和 pilot。优先独立目录，通过 adapter 复用旧代码，避免改动成熟主流水线。
- 不擅自启动远程/GPU 大作业、租用算力、购买服务、安装大模型或改动全局依赖。需要时先检查已有环境，给出资源估算和待批准命令。无 GPU 不是停止本机审计、实现和测试的理由。
- 不访问凭据，不上传数据到额外外部服务，不读取或解封 DLD1 标签/结果。统一宽表可能含 DLD1，必须在分析前排除；不得用封存域选方法。
- 不以 mock、ExtraTrees 或其他后端冒充 TabPFN3；缺少正式后端时明确标注。模型的不确定性不可用固定常数冒充。
- 所有训练、来源选择、校准和 acquisition 不得看测试标签。已有公开结果只用于问题发现；新方法的确认性结果必须另行冻结设计，不能将反复使用的测试集称为 untouched test。
- 不强行制造正结果，不事后挑选胜出的困难任务，不承诺任意域偏移下无负迁移。

## 2. 首先阅读的仓库资产

下面为导航，不是已核实的结论；请从代码、配置和机器可读结果自行核验：

- `projects/prime-editing-tfm/PROJECT_CONTEXT.md`
- `projects/prime-editing-tfm/reports/PE_LANDSCAPE_REVIEW_AND_PROJECT_MOTIVATION.md`
- `workspace/wangheyi/研究讨论与决策记录.md`
- `workspace/wangheyi/项目终点与执行路线.md`
- `workspace/xudongran/reports/STORYLINE.md`
- `workspace/sunxiran/reports/THESIS_PIVOT.md`
- `workspace/xudongran/pipelines/unified_data/`，尤其 data contract、feature registry、views
- `workspace/xudongran/experiments/hek293t_cross_cell_adaptation/`，尤其 PolicyContext、split 与 formal_v1
- `workspace/xudongran/modules/context_retrieval/`、`modules/transfer_learning/`
- `workspace/xudongran/experiments/cross_cell_context/` 与 `reports/cross_cell_context/`
- `workspace/xudongran/experiments/cross_literature_calibration/`
- `workspace/xudongran/pipelines/generator_ranker/`、`tfm_interfaces/`
- `workspace/xudongran/experiments/cheap_to_expensive_optimization/`
- `workspace/xudongran/experiments/cheap_to_expensive_replay/`
- `workspace/xudongran/experiments/sousa_cftr_replay/`

重点核查线索：跨文献最新 64-shot 中 target-only 约 rho=0.7407，混合源数据约 0.6785；旧跨细胞结果却有迁移收益。它们协议不同，不允许直接归因比较。OptiPrime 完整 179 候选组中 cheap Top-K 强于当前 BO，但候选组未必是同 intended edit；A549 每编辑仅 4 候选且存在全零任务；真实 Sousa 与早期合成 CFTR 必须分开。旧报告中的固定正面措辞不能作为证据。

## 3. 输出目录与持续记录

建议新增 `workspace/sunxiran/experiments/unipe_domain_unification/`，如仓库规范要求其他位置则说明。

至少包含：

- `README.md`：研究目标、运行入口、当前完成范围。
- `STATUS.md`：每阶段状态、完成证据、运行中任务、阻塞、下一条命令。
- `reports/EVIDENCE_AUDIT.md`：资产与 claim-to-evidence 对照，注明数据/后端/协议版本。
- `reports/RESEARCH_PROTOCOL.md`：在新结果产生前冻结的假设、切分、预算、指标、开发/评估边界。
- `reports/MATHEMATICAL_FRAMEWORK.md`：定义、假设、可辨识性限制与可证伪预测。
- `configs/`、可运行模块、`tests/`、运行 manifest 和分析产物。
- `reports/RESULTS.md`：只包含实际生成或明确标为既有重算的结果；含失败与限制。
- `reports/NEXT_COMPUTE_PLAN.md`：未跑矩阵、资源估计、启动/恢复命令，不把此文件当实际运行。

每个实际运行记录 commit、dirty 状态、配置、数据校验和或可靠版本标识、种子、后端和版本、样本/域/任务数量、运行时间、输出位置。

## 4. 阶段 A：证据与数据审计

1. 建立可用域清单：study、cell、editor、assay、delivery、MMR、测量单位、设计空间、样本数、缺失字段、来源 lineage。实验室/年代仅在有真实元数据时登记；不得从 study 名随意猜测。
2. 核查 F1 sequence/context 与各实验实际使用特征。区分模型特征、检索元数据、审计元数据；source_study 被主特征契约禁止时，不偷偷加入正式特征。新域条件化只能作为明确、可消融的新实验方案。
3. 查来源间重复设计和共享位点。识别 split 语义：query 排序泛化与同 intended edit 的成本回放不能套用同一排除规则。
4. 重算本地已有逐样本预测/轨迹的关键指标，并与报告核对；若仅有汇总则标记无法独立重算，不必重跑大模型以完成审计。
5. 对候选组检查 intended edit 一致性、特征碰撞、重复观测与全零任务。全零组单列；常量组 Spearman 为 undefined，不能默默置零。缺失 cheap 标签明确处理。

验收：可追溯 evidence table；已实现/已验证/假设/无证据四类明确分开；无封存标签泄漏。

## 5. 阶段 B：受控收益—失效地图

优先从 DeepPrime HEK293T PE2 → PRIDICT2 HEK293T PE2 开始，并选一个非封存跨细胞开发任务作对照。优先复用已有 split，明确这些数据是否已经用于开发。按位点/编辑任务分组，而不是只按行随机切分。

建立配置化实验 runner，独立控制：

- 可访问历史源池规模 N；
- 单次推理上下文总预算 B（明确是否包含 target shots）；
- 目标标注 k，候选值 0/4/16/32/64，使用可行的嵌套采样；
- 来源组成：单源、逐源加入、leave-one-source-out；真实可用来源不够时记录，不虚构多域；
- 选择方式：random/balanced、当前 PolicyContext、target-only。

先做小矩阵和 dry-run 资源估计，不直接笛卡尔积全跑。固定 N 改 B 与固定 B 改 N 必须分开。方法间尽量匹配上下文预算及目标标签；旧 1000 vs 8023 的比较不能解释为纯检索消融。

主要指标预先确定：ranking（Spearman 及任务内指标）、MAE/校准、成本。目标只有 k=0 时 target-only 不可用，标 N/A 或预先定义无标签基线。以生物任务/位点做配对不确定性估计，种子不是独立生物任务。少量 study 不支持总体跨实验室外推。

验收：统一结果 schema、至少一个真实本地可行 pilot 或已有输出重算，清楚区分；完整矩阵的可恢复命令。如果正式后端不可用，可跑明确标记的轻量工程检查，但不能给出 TFM 科学结论。

## 6. 阶段 C：冲突机制与压力测试

区分四个机制，不把它们统称为 domain shift：

1. 测量尺度/单调校准：排序大致保留而绝对效率变化。
2. 覆盖不足：目标特征落在源域支持不足的区域。
3. 条件依赖/局部排序反转：特征—结果关系随域变化。
4. 不可辨识/遗漏条件：相同当前特征对应不一致标签；注意区分生物噪声与系统条件缺失。

真实诊断：配对设计、重叠区域、开发集交叉拟合残差、源与目标排序一致性、特征碰撞。机制归因需要控制，不把相关关系写成因果。

另建可复现的半合成测试生成器，分别注入已知尺度偏移、支持缺失、局部反转和噪声；设置无偏移 control，固定种子和强度配置，避免将构造答案泄漏给方法。它用于单元验证和机制压力测试，不能作为真实生物效果证据。

## 7. 阶段 D：数学抽象与最小方法实现

定义 D=union_s D_s，目标域 t 有 k 个标注 T_t，查询 x；上下文 C=R(D,T_t,x;B)，预测 f(x|C)。区分 p_s(x) 的覆盖变化与 p_s(y|x) 的关系变化，允许观测尺度/噪声也随来源变化。

定义离线评价量 V_{s→t}(k)=Risk_t(target-only,k)-Risk_t(with-source-s,k)。来源边际价值还依赖已有来源集合，不假设可加。V 不是部署时可直接观测的 oracle；学习其 proxy 只能用开发域和目标校准标签。

提出并实现一个最小可检验的新方法，而非堆复杂模型：在当前 context selection 外加入目标条件化来源可靠性/校准与 target-only 退路。候选证据包括覆盖、交叉拟合校准残差和样本量不确定性。k 很小时给出收缩或保守退路，避免用同一标签拟合并自评；域名仅用于分组/路由时清楚记录。

必须包含：相似度-only、仅改变源样本数量、尺度校准、冲突信息、完整方法等必要消融（先实现最小子集，依据机制结果决定扩展）。所有阈值在开发数据选定，不用最终评估标签调参。

数学文档至少给出一个有限假设下的可证伪结论或分析：例如纯尺度偏移时的可恢复条件、支持不重叠或缺失域信息时的不可辨识反例。不要伪造定理、证明或引用；暂不能证明的明确写作 conjecture。

## 8. 阶段 E：应用接口与最小验证

只在任务单位审计通过后接入便宜→贵。保持同一 intended edit、明确候选设计空间和目标效果定义；细胞和递送共同变化时标为联合条件迁移。

比较 cheap Top-K、random、target-only/无 cheap、one-shot、当前 BO、新方法。检查 cheap 信息是否通过特征暗中残留在无 cheap 消融中。正式概率预测不可退化成常数 uncertainty 后仍称可信 BO。

核心指标：首次达到预设阈值的实验数（未达标是截尾，不丢弃）、固定预算 regret/最终最好效率、相对于 cheap Top-K 的收益与额外开销。分别报告可靠先验与冲突先验；困难分层规则必须在开发阶段确定，测试标签只可用于事后解释，不能参与在线决策。

不要为了新方法必须获胜而改变成功阈值。Sousa 单任务、A549 小候选池、OptiPrime 分组定义均限制外推。若没有合格的大候选同编辑面板，完成接口与合格小任务验证，报告应用数据缺口，不把人工聚类叫独立编辑任务。

## 9. 必需测试

- 测试标签置乱/隐藏不改变选择前的上下文或首轮动作；后续轮次只受已揭示标签影响。
- calibration/test group 不重叠，源排除规则符合具体任务；DLD1 防护 fail closed。
- 固定 B、目标 shots 强制纳入、行 ID 唯一、可重复运行。
- k=0/1、常量标签、缺失元数据、单一来源、无合适源邻居、无可靠概率输出等边界可解释地处理。
- 新方法无法判断来源可靠性时的退路经过测试。
- 结果汇总从实际文件计算；NaN、失败运行、截尾命中均显式保留。

## 10. 完成标准与停止条件

优先完成 A→B 的本地最小闭环，然后推进 C→D 的可运行实现及机制测试，再接 E；不是必须等全矩阵跑完才交付。任务只有在已完成部分可复现、测试通过、未完成部分诚实列明时才能交接。

最终中文汇报：新增哪些文件、实际运行哪些命令、真实结果是什么、哪些机制获得/未获得支持、哪些只是半合成/工程验证、尚缺什么数据或计算。提供下一阶段最小高信息量实验，而非无限大路线图。

持续更新 STATUS.md。遇到需要权限/数据/GPU 的阻塞，继续不依赖该阻塞的本机工作；需要扩大权限时停止相关操作并请求用户。不要启动无限循环或无人监管的高成本搜索。
