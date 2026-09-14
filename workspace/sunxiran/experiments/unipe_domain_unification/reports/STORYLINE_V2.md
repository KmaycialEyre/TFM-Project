# UniPE 叙事 v2

统一不是无条件混合，也不是遇挫就回退 target-only。目标是：历史证据变多时，保留正迁移、限制负迁移，并标出必须新增目标观测的情形。

工程上把分散表格接进同一 runner，不等于已经证明跨来源 scaling。当前合格来源很少，不能代表所有实验室或技术时代。便宜→贵是应用，不是方法定义。OptiPrime 179 组混合了设计类别且特征碰撞，不能当成同 intended edit 的优化证据。

claim 状态：`established` = 本仓库可复核的数字，且协议边界清楚；`exploratory` = 本轮新做、样本或后端有限；`hypothesis` = 有机制理由但未在真实 TFM 上证实；`missing` = 缺数据或缺运行。

## 1. 现实问题：分散且条件不一致的数据

PE/pegRNA 观测来自不同研究、细胞、递送、编辑器和测量尺度。同一 `x` 上的 `E[y|x]` 可以不同，而正式模型特征不得包含 `source_study`。实验室/年代没有真实字段，不能从研究名猜。

| claim | 状态 | 证据 |
|---|---|---|
| 统一包把多来源收成同一合同，但本机宽表未物化 | established | `EVIDENCE_AUDIT.md`；`wide_table_locally_present=false` |
| DLD1 出现在审计计数中，本实验 fail-closed，不读其效率 | established | `unipe/dld1.py` 与测试 |
| 来源太少，做不了 leave-one-source-out 的实验室因果 | missing | 第一轮域清单 |
| 细胞与递送经常一起变，不能拆成单因素实验室效应 | established | 真实 Sousa：HEK 质粒 → 16HBE 电转 |

## 2. 统一表达的基础

先有注册特征、标签单位和分组键，才能谈共享规律。Q_rank 按 `target_locus_id` 分组并排除源–目标共享位点。Q_accel 是同一 intended edit，便宜细胞行应保留。两问不能混用同一排除规则。

| claim | 状态 | 证据 |
|---|---|---|
| 跨文献 64-shot 协议排除共享位点为 0，校准/测试位点不重叠 | established | 分析 parquet 与 `validation.json` |
| 标签单位必须显式；0–1 与 0–100 会改变 v1 可靠度 | established | R0 反例测试；`reliability_from_shots` vs `_v2` |
| ExtraTrees 试点可以检查泄漏和 runner，不能改写成 TabPFN3 | established | 所有 v2 方法的 `backend_class` |
| 已注册 F1 足以统一所有来源 | hypothesis / 倾向假 | 数学命题 2：缺域指示时不可辨识 |

## 3. 信息量与冲突并存

源域可以提供排序信息，也可以在另一区域损坏排序或尺度。第一轮跨文献汇总已经是负迁移。第二轮逐行再分析说明：这不是“源一律有害”，也不是“少数位点噪声”。

| claim | 状态 | 证据 |
|---|---|---|
| DeepPrime HEK PE2 → PRIDICT2 HEK PE2、B=1000、k=64：加入该源提高风险 | established | 五种子均值 ρ 0.7407 vs 0.6785；位点 bootstrap 区间不跨 0 |
| 该结论是发现集再分析，不是新确认 | established | 同一 split 已被开发使用；见 `conflict_diagnosis_64shot/summary.json` |
| 没有本文件的逐行 source-only，不能把汇总“仅源域”当 k=0 预测 | established | inventory：`missing_row_level_source_only=true` |
| 负迁移主要由位点内排序反转造成 | 不成立于本数据 | 12829/15416 位点单行；2449 个可排序位点里 mixed 更差只占 13–18% |
| 低 y 有正迁移，高 y 有负迁移（低估） | exploratory | y 分箱： [0,0.20) ΔMAE<0；[0.50,1] ΔMAE≈+0.22 |
| 一次全局仿射就能修好 mixed | 不成立于本数据 | 位点 2 折仿射后 Spearman 不变、MAE 不降 |
| 负迁移由 1% 位点决定 | 不成立于本数据 | 最差 1% 只贡献约 8–10% 超额 MAE；最差 10% 约一半 |
| formal_v1 Policy−random ≈0.11 与跨文献负迁移可归因比较 | 不成立 | 不同协议、B 不匹配、无逐行 formal 预测 |
| HeLa 统一池 / Policy 适应是另一套 Q_rank 开发结果 | established | 第一轮 `EVIDENCE_AUDIT.md` |

## 4. 任务条件化的证据使用

可靠度应回答：当前任务要不要用源、用多少、还是只用目标 shots。v1 用原始 MAE 和过低阈值，在无偏移对照上也退回 target-only，不能把退回本身叫做成功的冲突识别。

| claim | 状态 | 证据 |
|---|---|---|
| v1 在对照和多数机制上复制 target-only | established | 第一轮 `mechanism_stress_v2`；本轮 reliability_v1 评估集仍全 `target_only` |
| v2 消除标签量纲和整块复制特征的伪变化 | established | R0 测试 |
| v2 因此就能保留有用源 | 不成立于本轮阈值 | 评估集 k=4/16：保留率 0.50，与 always_target 相同量级 |
| 均值来自 A、方差来自 mixed 树，不能当配套后验 | established | v2 标 `uncertainty_status=unavailable` |
| shot-CV 比较 source / 仿射 source / target / 固定混合，可以在半合成上同时保留与限制 | exploratory | 评估集 k=4/16：risk_compare 有用源保留率 1.00，冲突抑制率 0.67 |
| 该选择器能识别局部反转 | 不成立于本构造 | k=4/16 的 6 个 local_reversal job 里 3 个仍选 source |
| 覆盖缺口越大越应拒源 | exploratory | support_gap strength 2.0 时更多选 target；0.5 时仍常留源 |
| k=B 时“不用源”是冲突识别成功 | 不成立 | 协议强制 shots 占满 B，源槽为空，是预算不可行 |

## 5. 少量目标实验校准

k=0 没有 target-only。少量 shots 可以估计仿射，也可以做分组 CV，但不能稳定辨识局部冲突。shots 没落到反转区时，选择器会把有害源当成有用源。

| claim | 状态 | 证据 |
|---|---|---|
| k<2 时 target-only 为 N/A，不能辨识排序冲突 | established | 协议；v2 `always_target` 测试 |
| k=0 Spearman 不变 = 已校准 | 已更正为假 | `MATHEMATICAL_FRAMEWORK.md` 更正；命题 1 只谈排序 |
| 尺度偏移可用仿射恢复排序，并改善 MAE | exploratory | 半合成 scale_shift 上 risk_compare 多选 `affine_source` |
| 真实跨文献 mixed 的高 y 低估可用同一仿射修好 | 不成立于发现集 | 交叉拟合仿射不降 MAE |
| 超参数必须离开评估种子 | established | min_gap 只在种子 0,1,2 上按预写规则选择，评估种子 3,4,5 |
| 少样本 CV 应报 uncertain，不伪称安全 | established | k=1 或折数不足 → `uncertain`；k=64=B 上 12/12 uncertain |

## 6. 成本不对称应用

同一 intended edit、贵细胞标签贵，便宜细胞可以当源先验。OptiPrime 组不是同编辑。A549 缺模型特征且有全零组。Sousa 16 条件是目前唯一合格的真值小任务，但是细胞+递送联合迁移，且 cheap 多数不是精确同条件配对。

| claim | 状态 | 证据 |
|---|---|---|
| OptiPrime 179 不是同 intended edit 优化 | established | 179/179 多设计类别；179/179 特征碰撞 |
| A549 发布表缺模型特征，4/12 编辑全零 | established | 第一轮 A549 审计 |
| Sousa v1 漏 PE6c，8/16 碰撞，target-only 首轮偷用 cheap | established | 第一轮 `application_pilot` vs 测试 |
| Sousa v2 去碰撞并记录配对距离后，target-only 不再抄 cheap | established | `application_pilot_r2`：target-only 首中 1.4，cheap 仍 1.0 |
| 精确同条件 cheap 配对 | 多数 missing | 16 里只有 4 条 exact pair-key |
| 冲突感知策略赢过 cheap Top-K | 不成立 | 两轮都是打平；不改阈值、不外推 |
| 合成 CFTR / 公式贵标签可以代替 Sousa | 不成立 | `load_sousa_cftr_paired` 含 `cheap_efficiency_prior` |
| 大候选、同编辑、便宜/贵配对面板 | missing | 仍缺 |

## 叙事收束

分散数据先要能被合法地放在同一特征与标签合同里，然后才能问哪些规律可共享。已有真实预测表明：同一跨文献协议里，源上下文既在低效率区帮忙，也在高效率区伤害，而且伤害不能用一次仿射打发。因此方法必须条件化地用证据——保留正迁移、限制负迁移——而不是混合一切或退回一切。本轮在半合成上证明“永远 target-only”不是唯一选择，也证明局部反转仍会漏网。要把这句话写成生物学或 TFM 结论，还缺冻结的新 split、逐行 source-only、以及真正的 TabPFN3 运行。
