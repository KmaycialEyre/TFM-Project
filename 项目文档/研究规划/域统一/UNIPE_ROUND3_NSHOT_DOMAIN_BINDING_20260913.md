# UniPE 第三轮：n-shot 是目标域校准证据，还是普通训练行？

日期：2026-09-13。执行者：本机 Cursor，保持用户指定 Grok 4.6。
项目根目录：`/Users/sunxiran/meeeee/research/tfmgeneedit`。
本任务接续前两轮，但研究优先级转到 n-shot 的作用机制；暂停继续堆叠可靠度选择器。

## 0. 用户提出的核心问题与完成目标

用户怀疑：模型没有被告知这 n-shot 是给下面的目标查询定标的。那么 n-shot 究竟怎样改变预测，模型是否利用了域偏移信息？

不要把怀疑当成结论。区分三层：

1. 预测是否对 shot 标签敏感；
2. 模型是否利用 shot 与查询的同域关系；
3. 是否把这种关系转成未见候选上的正确校准或条件依赖适配。

需要代码审计、受控干预、逐查询响应与误差评估，不是再画一条混有检索变化的 k-shot 性能曲线。新增可执行 runner、测试、真实运行记录和报告。不能只写建议，也不能用 ExtraTrees 的行为替代 TabPFN3 的行为。

## 1. 边界与执行方式

- 先读取项目约束、第一轮任务书、第二轮结果和当前 git 状态；保留用户与前两轮全部修改。不自动 commit/push、切分支或覆盖旧结果。
- 允许本机新增代码、配置、测试和小规模实验；正式 TFM 机制研究不需要先有 PE 宽表，可先用已知关系的合成输入测试真正的 TabPFN 后端。
- 优先检查已安装 TabPFN 版本、现有权重、CPU/MPS 支持与现有封装。按本机 local-machine-workbench 指引检查环境；不自动安装/升级依赖、下载大模型、租 GPU、启动远程作业或修改设备安全设置。不能因旧封装硬编码 CUDA 就直接断言所有本机 TFM 路径不可能；可检查官方/已有接口的本机能力，但不能绕过权限。
- 真后端小批 smoke 前估计内存/时间；先单 worker、少量上下文与查询。若首轮耗时/资源不合理，停止扩张并记录。未知长时间训练、GPU大作业需要另行申请；本机可完成的实现/解析/测试继续。
- 后端不可用时明确报告「TFM 机制实验未运行」，交付已测试 adapter 与准确待运行命令。合成 ExtraTrees/Ridge 只能验证实验装置或作对照，不可以此回答 TabPFN 是否理解域偏移。
- 不读取/解封 DLD1 标签或结果，不上传数据到其他服务，不读取凭据。校准、检索、预处理、超参选择都不能使用最终评估标签。
- 新结果全写入唯一新目录；版本指纹涵盖 adapter、配置、权重身份、种子和输入。禁止用未跑/失败/替代后端结果补齐正式表格。

## 2. P0：复核真实作用路径

阅读与引用：

- `workspace/xudongran/experiments/cross_literature_calibration/context_builder.py`
- 同目录 `data.py`、`run_calibration.py`、`models.py`、`numeric_clean.py`
- `workspace/xudongran/pipelines/generator_ranker/feature_encoding.py`
- `workspace/xudongran/experiments/hek293t_cross_cell_adaptation/retrieval/policy_context.py`
- 同目录 `policy_context_per_query.py`，以及 `tfm/tabpfn3_batch.py`
- `workspace/xudongran/experiments/cheap_to_expensive_optimization/strategies.py` 与真实后端
- 第二轮 `reports/ROUND2_RESULTS.md`、`reports/STORYLINE_V2.md`、新增 v2 方法

建立一张严格的输入—路径表：

- 哪些实现给 source/shot/query 域标记，哪些只拼接；区分「有标签上下文 vs 无标签查询」与「源域 vs 目标域」。
- shot_X 与 shot_y 各自是否影响检索、配额、预处理和预测器。
- **跨文献当前检索为 feature-only anchors**；旧跨细胞 PolicyContext 有 X+y joint anchors，不能混为同一算法。对前者纯 shot_y 干预理论上不应改检索 ID。
- 核查作用于全 context 的标签归一化/变换、ensemble、缓存、顺序与角色标记是否真实进入模型而非被丢弃。
- source_study 属原契约禁止预测特征；本轮 query-relative domain marker 应定义为单独实验契约，不偷偷改旧 F1 或依赖特定实验室名称。

给出每个 k 的源行数、shot行数、总预算；避免再出现 k=B 无源却解释为冲突识别。对同 k 的干预固定完全相同的源 ID、shot X、query X、上下文行数、行顺序及随机状态。

## 3. P1：固定上下文的 shot 标签干预

冻结一套源上下文、shot_X 和未见查询。比较：

1. 正确目标 shot_y；
2. 在 shots 内固定置乱 shot_y，保留标签边际；
3. 用 source-only 模型对 shot_X 的预测替代 shot_y（不是拿查询真值）；
4. shot_y 的正/负小平移，以及可选一个 shot 的正负微扰；
5. source-only、target-only 作为参考基线（说明上下文规模不同，不将其视为唯一因素的严格干预）。

所有同 k 的主对照保持预算相同。先做 k=4、16 和少量查询，测算后再决定是否加 k=64。定义两种 k 曲线：固定源行数、总预算随 k 增；固定总预算、源行数相应减。分开报告，不能把混杂平均掉。

记录逐查询 Delta(x)=pred(intervention)-pred(original)，MAE/ranking、变化方向、幅度、与 shot 的特征距离关系。对 known shift 计算正确修正与过度/不足修正；真实数据的标签改写只属于反事实机制检查，不当新生物真值。

可用有限差分 J[j,i]=(pred_j(y_i+eps)-pred_j(y_i-eps))/(2eps) 衡量 shot 影响；eps 使用预先固定的标签尺度。不要把一个非零 Jacobian 或 attention 权重当作理解证明。

区分全流水线响应与模型核心响应。若预处理随 y 改变，将其列为一条真实作用路径；若提供固定预处理诊断，需验证接口和缓存正确，禁止为了实验私改模型内部归一化后不说明。

检索拆解：仅改变送入预测器的 shot 标签 vs 仅改变检索依据 vs 两者改变。对 feature-only 检索，shot_y-only 的检索路径应是零效应检查；对 X+y 检索才做标签通路的 2×2 干预，分别传入 y_retrieval 与 y_prediction，记录检索集合 Jaccard。不要把两套检索方法的差别直接解释为校准效应。

## 4. P2：shot 与 query 的域关系绑定（最重要）

构造 p_A(x)=p_B(x)，但 y_A=f(x)、y_B=a*f(x)+b 的任务。源/校准/查询 X 的具体取值可独立、分组隔离；评估时对同一 query_X 同时有已知 A/B 函数真值（仅评估器持有）。不要让特征分布本身泄漏域身份。

在完全相同数值样本、真实后端、预算、随机状态下比较：

- blind_concat：原始特征直接拼接。
- correct_binding：source marker=0，shots=1，query_B=1。
- query_swap：相同 context，query marker 改为0；同时评价是否更接近 y_A，而不仅报告相对 y_B 变差。
- random_marker：与真实域无关的随机标记，明确随机规则及总体比例，作为添加一列的对照。
- consistent_recode：source=1、shots/query_B=0（全局一致重编码），检查是否依赖「1」的特殊含义，而非关系。
- explicit_calibration：同一源模型 + 只在这些 shots 上拟合的仿射/残差校准；target-only 单列。校准超参仅开发任务决定。

标记必须在 transform 后实际保留。二元标记是类别关系，不承诺数值编码一定被模型正确利用；如使用 category indices 或编码变体，记录为独立对照。不要仅给 shots=1、所有 queries=0 后仍称正确关系。

在 context 内多个域同时存在的合成 episode 中，提供相同 query_X、不同 query-domain marker；检查输出是否能切换到对应函数。主实验可先用一个源域+一个目标域，有资源再加第二目标域作为关系选择的更强控制。

顺序控制：固定同步重排 context 的 X/y/marker，比较 shots 放末尾、打散等；不能只因最后几行是 shot 就宣称已明确表达域绑定。正确标记的效果需在不同源函数、不同偏移幅度/符号、未见查询及独立评估 episodes 上复现。

## 5. P3：从整体定标到条件依赖变化

预先冻结至少四种机制：无偏移、纯平移/正尺度、局部效应反转、覆盖缺失。优先前三者，覆盖缺失作为适用边界。

开发 episodes/种子与评估 episodes/种子独立；不要复用已在第二轮调整过的评估种子作全新确认。固定预算保证 B>k；开发选定后不再按评估结果调 marker/校准超参。

除了整体风险，评价：

- 源域结构是否被保留；
- 目标域修正方向、幅度、局部/全局范围；
- query归属改变能否引导相应预测；
- 无偏移时是否引入不必要损害；
- 改进是否能越过 shot 的邻近区域，推广到未见位点/episode；
- 不同 shots 抽样下的稳定性与失败率。

不要预设标签置乱一定完全无效：它可能仍携带整体尺度。区分「利用标签分布」与「利用 X-y 对应」，对纯平移及局部反转分别解释。已知正仿射下 Spearman 不变是数学性质，不证明模型从 shots 学会了校准。

## 6. 数学与真实 PE 连接

用 f(x | D_source,T_target,query-domain) 组织任务。给出一个简短、正确的不可辨识反例：如果只提供相同的无域表格与相同 query_X，两个查询域要求不同答案，则没有确定预测器能在两者都正确。说明这需要输入不可区分的条件；真实数据可能有间接域线索，不能据此证明当前模型完全不懂。

先运行真正 TFM 的小型合成机制实验，再谈其域绑定行为。真实跨文献验证如缺完整 X，检查既有 prepared.npz 或合法的本地数据工件，不读取封存域、不重新下载大数据。已有逐行预测不能回答新输入干预后的输出，需要明确新推理是必需的。

若只能做 post-hoc 显式校准，按位点区分校准/评估，使用允许的 calibration 样本预测；不能用 evaluation 真值拟合然后自评。重新分组交叉拟合的旧发现集仅是探索性分析，并且所用预测是否已经通过原 shot 标签也需要审核。

## 7. 交付、验收与状态

在 `workspace/sunxiran/experiments/unipe_domain_unification/` 新增独立 round3 模块/配置/runner，不覆盖 v1/v2。至少交付：

- `reports/ROUND3_NSHOT_PROTOCOL.md`：运行前冻结，假设、干预矩阵、预算、独立开发/评估、后端与决策标准。
- `reports/NSHOT_PATHWAY_AUDIT.md`：实际作用路径与精确代码引用。
- `reports/ROUND3_NSHOT_RESULTS.md`：实际结果与逐查询文件路径、运行失败、未运行项；区分 pipeline、TFM、合成装置、真实 PE。
- `reports/STORYLINE_V3_NSHOT.md`：将 UniPE 主线具体化为“少量目标观测如何改变统一历史知识的使用”，不能提前写域标记已经解决问题。
- `configs/round3_*.yaml`、运行入口与测试；唯一 `runs/round3_.../`，记录模型身份、版本、数据指纹、episode/seed、运行时间、配置、输入/输出和缓存审计。
- `STATUS.md`：立即增加本轮 in_progress，持续更新。必须明确「实验装置完成」与「TFM科学问题已回答」不是同一完成状态。

必需测试：隐藏查询标签不影响输入/动作；特征与marker对齐；X/y/marker同步重排；固定源ID和上下文预算；shot_y干预触发模型缓存正确失效；feature-only检索不因纯y干预改变；伪shot只来自源预测；k=0/1与常量标签明确处理；标记经过编码没有丢失；后端身份不自动降级。

若真实后端不可用，完成其他可独立工作后报告具体路径/版本/缺口及最小资源申请，禁止将代理模型报告包装为研究已回答。不自动重开无限矩阵。最终用中文回答：n-shot 是否影响、是否有目标归属特异性、是否正确适配、哪些证据还不足。
