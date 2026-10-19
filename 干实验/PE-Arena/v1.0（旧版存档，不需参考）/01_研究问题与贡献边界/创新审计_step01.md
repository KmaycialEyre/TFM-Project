# 创新审计（步骤 01）

**状态：** 草案。本表记录第 01 步对 11 条 `claim_id` 的前置可行性审计，**不是**创新已验证。  
**访问日期：** 2026-09-13。  
**字段与 CSV：** 与 `创新审计_step01.csv` **逐字一致**（11 行数据 + 表头）。

---

## 审计表

| step_id | claim_id | evidence_level | artifacts | denominator | reference | result | limitations | decision | next_action |
|---|---|---|---|---|---|---|---|---|---|
| 01 | C1-CO-RECOVERY | 前置可行性 | 贡献证据表.md §C1-CO-RECOVERY；对象边界与禁止混淆登记.md OB-01/OB-02/OB-05；可行性审计/结果/representation_recovery.csv（TP53 RTT_PBS_direction 28,219/28,219；target74 28,219/28,219） | 按来源与检查项分别计数的恢复分母（见 representation_recovery.csv） | 原文序列与产物；不以平台解析器自生成答案为参照 | 已建立可失败假设与对象登记；表示语义恢复有分母账目；E1 独立参考集与双人裁决未做 | 无 E1 留出准确率；不能写「CO 已统一」；PRIDICT2 Diverse 窗口对唯一性限制 B1 池 | 部分支持 | 步骤 02—04 完善 CO 与 E1 参考集；步骤 07 冻结错误率上限 |
| 01 | C1-MEASURE-COMPAT | 前置可行性 | 贡献证据表.md §C1-MEASURE-COMPAT；对象边界与禁止混淆登记.md OB-06—OB-12；可行性审计/结果/paired_evidence.csv（Table7 56/56/54 对；MinsePIE Set1→Set2 107/104/136/142） | 按终点合同与配对子集分别计数（不得跨终点合并） | 各来源原生测量合同；桥接仅在有配对证据时候选 | 五类终点已分别命名禁止默认合并；配对证据已盘点；E2 桥接验证未做 | 跨实验室桥接边为 0；Table7 不能写成跨实验室去偏已完成；MinsePIE 相对终点不得冒充 B2 绝对效率 | 部分支持 | 步骤 07 冻结终点合同；E2 在步骤 11 执行桥接验证 |
| 01 | C1-INFO-INCREMENT | 前置可行性 | 贡献证据表.md §C1-INFO-INCREMENT；可行性审计/结果/exposure_audit.csv；exact_guide_overlap.csv；source_model_task_matrix.csv（ClinVar all_ClinVar_used_in_P2_pretraining） | 逐模型经 P_m(CO) 后的新增设计/位点/条件/独立重复（非平台累计行数） | 各模型已知训练与选择历史；加新数据前合法原生范围 | 暴露三档框架与部分 DeepPrime 成员账已登记；ClinVar 288,793 行对 PRIDICT2.0 非严格未见；strictly_unseen_all_stages 为空 | 不能写「增加行数=新增认知」；未知历史不得写成未见；多数模型 exposure_status=unknown | 部分支持 | 步骤 06—07 填 strictly_unseen 与近缘规则；E3-A 前置审计在 02.5 完成后执行 |
| 01 | C1-LEARNING-GAIN | 前置可行性 | 贡献证据表.md §C1-LEARNING-GAIN；参考/sources_B.json SB-1/SB-2/SB-4/SB-5（匹配训练对照句式） | 独立查询上的配对收益（H_m vs H_m+N_m；算力匹配） | 加新数据前的合法训练条件 H_m；发布权重不是因果对照 | 可失败假设与匹配训练对照结构已写入；禁止训练/运行模型；无 data_increment_report | 无 E3-A 实验；ClinVar/Diverse 已见设计限制「新信息→学习收益」可检验范围 | 未验证 | 步骤 11 E3-A；步骤 12—13 在暴露合格查询上执行 |
| 01 | C1-NO-REGRESSION | 前置可行性 | 贡献证据表.md §C1-NO-REGRESSION；参考/sources_B.json SB-2/SB-3 | 预冻结旧域保持面板上的退化（按来源/终点/背景分报） | 加新数据前旧域查询表现（H_m 或同 checkpoint 旧数据续训） | negative flips 句式与旧域面板要求已登记；无续训或更新实验 | 无 E3-A 旧域保持结果；不能写负迁移已消除 | 未验证 | 步骤 11 E3-A 旧域保持面板；与 C1-LEARNING-GAIN 同批报告 |
| 01 | C1-FEATURE-TRANSFER | 前置可行性 | 贡献证据表.md §C1-FEATURE-TRANSFER；对象边界与禁止混淆登记.md OB-03 | 来源内新位点及独立来源/条件留出的配对增益 | 相同样本与训练量上的 F0 或去模块诊断学习器 | 模块对照与嵌套要求已写；E3-B 未执行 | 无 feature_transfer_report；公共特征无法输入的冻结模型不得参与 | 未验证 | 步骤 11 E3-B；步骤 07 冻结特征模块清单 |
| 01 | C1-RULE-SENSITIVITY | 前置可行性 | 贡献证据表.md §C1-RULE-SENSITIVITY；任务卡草案.md §B1 数据资格（深度≥100 等敏感性规则）；对象边界与禁止混淆登记.md OB-13 | 固定对象上主评价或资格集合（一次只改一项规则） | 步骤 07 冻结前预登记默认规则与作者合法原生流程 | data_rule_sensitivity_report 需求已定义；E4 未做；深度/窗口规则在草案中标注为待 07 冻结 | 不能写「规则已使结论更可信」；不得用故意弱对手 | 部分支持 | 步骤 11 E4；步骤 07 冻结默认规则后再跑敏感性面板 |
| 01 | C2-IN-SCOPE-COVERAGE | 前置可行性 | 贡献证据表.md §C2-IN-SCOPE-COVERAGE；任务卡草案.md；任务登记表.csv（39 行）；source_model_task_matrix.csv | U_m 能力内实例；C_end=|S_m|/|U_m|（步骤 07 预冻结） | 作者原生入口在相同任务合同下的可完成范围；07 登记模型族母集 | B1—B7+R0 任务卡与资格草案齐全；大量 n_strictly_unseen_rows 为空；Diverse B1 n_groups_ge2=0 | 不能写「大多数模型可参加大多数任务」；封装失败不得删分母 | 部分支持 | 步骤 07 冻结 U_m/R_m/S_m；步骤 12 task_access_report |
| 01 | C2-READY-COMPLETION | 前置可行性 | 贡献证据表.md §C2-READY-COMPLETION；任务登记表.csv；source_model_task_matrix.csv（asset_state=weight_and_native_inference_pending） | R_m 中数据与独立性已就绪实例；C_task=|S_m|/|R_m| | 作者原生入口可完成范围；CO 恢复潜在范围与平台完成范围分列 | 静态恢复与资格盘点存在（如 TP53 12,445/1,858；Diverse–HEK DP 交集 10,715）；权重与原生推理未验收 | 输入恢复数量≠已完成合格评价；不能写任务已充分开放 | 部分支持 | 步骤 09—10 原生/平台对照验收；步骤 07 冻结 R_m 与弃权政策 |
| 01 | C2-DECISION-ADVICE | 前置可行性 | 贡献证据表.md §C2-DECISION-ADVICE；主要决策提案.md §1—§4；任务卡草案.md B1「主要评价」；对象边界与禁止混淆登记.md | 决策组内已测候选池上的 top-k 收益（主指标提案 gain_over_random_at_k3；k=3 待批准） | 同一决策组内随机选择、领域启发式、不加模型排序的实验预算基线 | B1 主对象/主指标/预算/MID 四项提案已齐（均待批准）；TP53 1,858 组仅为单基因盘点；无步骤 12—14 分数 | N_g≥3/≥5 组数未算；SD_gain,rep 与 TP53 重复 Spearman 待补；strictly_unseen 未认证；不得写平台已减少湿实验 | 部分支持 | 步骤 07 冻结 k 与 gain_over_random_at_k3；步骤 12—14 独立查询与外部验证 |
| 01 | C2-EXPOSURE-SEPARATION | 前置可行性 | 贡献证据表.md §C2-EXPOSURE-SEPARATION；预测前信息边界.md；任务卡草案.md R0 与 B1—B7 分轨；可行性审计/结果/exposure_audit.csv | 已见/可核实未见/未知三档；R0 与 B1—B7 不得合并计总分 | 模型全历史训练成员与公开评价轨迹；TDC 式再切分≠榜单冻结 test | R0 单独成卡且不并入泛化总分；Test 列保留给 R0；ClinVar/Small Test 精确键过滤账目已有 | strictly_unseen_all_stages 三行皆空；暴露认证未完成；本步只完成分轨制度设计而非执行认证；不能把作者 Test 自动当 verified_unseen | 部分支持 | 步骤 06—07 认证 strictly_unseen 与权重哈希；步骤 14 在暴露合格查询执行 |

---

## decision 分布

| decision | 条数 | claim_id |
|---|---:|---|
| 本步证据支持 | 0 | — |
| 部分支持 | 8 | C1-CO-RECOVERY；C1-MEASURE-COMPAT；C1-INFO-INCREMENT；C1-RULE-SENSITIVITY；C2-IN-SCOPE-COVERAGE；C2-READY-COMPLETION；C2-DECISION-ADVICE；C2-EXPOSURE-SEPARATION |
| 未验证 | 3 | C1-LEARNING-GAIN；C1-NO-REGRESSION；C1-FEATURE-TRANSFER |
| 不支持 | 0 | — |

---

## 本步未支持的主张：回到哪一步补什么

| claim_id | 本步缺口 | 回到哪一步补 |
|---|---|---|
| C1-CO-RECOVERY | 无 E1 独立参考集准确率 | 步骤 02—04 建 CO；步骤 11 **E1** |
| C1-MEASURE-COMPAT | 无桥接验证误差 | 步骤 07 冻结终点合同；步骤 11 **E2** |
| C1-INFO-INCREMENT | strictly_unseen 未认证 | 步骤 **06—07** 暴露账本；步骤 02.5 信息增量审计 |
| C1-LEARNING-GAIN | 无匹配训练对照实验 | 步骤 11 **E3-A**；步骤 12—13 查询 |
| C1-NO-REGRESSION | 无旧域退化面板 | 步骤 11 **E3-A** 旧域支路 |
| C1-FEATURE-TRANSFER | 无模块对照 | 步骤 11 **E3-B** |
| C1-RULE-SENSITIVITY | 无规则敏感性报告 | 步骤 07 冻结规则；步骤 11 **E4** |
| C2-IN-SCOPE-COVERAGE | U_m/S_m 未冻结 | 步骤 **07.8**；步骤 **12** |
| C2-READY-COMPLETION | 权重/推理未验收 | 步骤 **09—10** |
| C2-DECISION-ADVICE | 无 top-k 收益分数；k/MID/SD_gain,rep 待补 | 步骤 **07** 冻结 k 与 gain_over_random_at_k3；步骤 **13.3—13.4** 算 SD_gain,rep；步骤 **12—14** 评测 |
| C2-EXPOSURE-SEPARATION | strictly_unseen 字段为空 | 步骤 **06—07** 认证；步骤 **14** 在合格查询验证 |
