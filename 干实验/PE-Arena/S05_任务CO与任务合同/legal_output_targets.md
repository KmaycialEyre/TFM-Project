# 合法输出目标草表（S05 正式交付）

- 日期：2026-09-23。Agent C 整合。合法输出头、纯度代理禁止、分母错配、运行六状态 **听 B**。
- 草稿：`_drafts/B/legal_output_targets.md`。
- decision：**提案 / 未验证**。头 → 可服务的科学任务。挂 `S01.ST.*`／`S05.TS.*` 仅为提案，不是 S06 资格，不是原生已复现。
- 不得用纯度头冒充精确编辑选择，除非预登记代理并单独验收。输出归一化不能解决分母错配。接口匹配 ≠ 科学兼容。
- MinsePIE 头永久不挂 B2。Diverse 保守窗 B1 头无定义域。TFM／DP6／DP7 不预接入 B2／B6。

**不得用纯度头冒充精确编辑选择，除非预登记代理并单独验收。** 效率头不得自动补造纯度／脱靶／方案。两条 guide 分数相乘 ≠ 联合效率。

后处理顺序不得颠倒后冒充原生：`native_forward` → `ensemble_mean` → `native_inverse_transform` → 可选作者百分位查找 → 可选作者池内名次 → `display_only_derived`。

接口匹配 ≠ 科学兼容。输出归一化不能解决分母错配。选错列也可能保持高相关。

---

## 1. 头类型 → 合法科学任务（提案）

| 头类型 | 变体 | 原生量（S04 合同） | 提案可挂 | 明确不可挂 |
|---|---|---|---|---|
| 单头连续效率（exp−1 等） | `DeepPrime.GuideRNA_existing`；`DeepPrime.base_and_FT_family` | `PE2max_score` 类；训练线索 `EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0` | B1 排序；B2（仅当终点合同匹配）；B3 沿用底层；R0 | B6 纯度；用 Test 列当独立科学测试；与 D16 `corr_perc` 共同 MAE |
| 细胞特异相对效率 | `PRIDICT2.deeppridict_existing_candidate` | HEK／K562 相对分数；`EC.PRIDICT2.DIVERSE.library_precise_edit.v0`；`W_mu` 三维身份未冻 | B1（**保守全窗无定义**）；B2 单候选（若终点识别）；B3；B5 分层；R0 | 把三维写成 v1 三类；ClinVar 共同未见；按 Name top-k |
| 三类产物概率 | `PRIDICT.v1_intended_unintended_unedited` | 提案 `p_intended/p_unintended/p_no_edit`；窗口 `required_missing` | B6 纯度（**仅当**互斥且同分母，`E/(E+I)` 预登记；分母 0 abstain）；B1／B2 用 intended 分量须单独验收 | 形状相同合并 PRIDICT2；无条件当绝对百分比 |
| 三类结局 | `PrimeNet.with_epigenetics` | valid／unedited／erroneous | 同上 B6 条件；B1／B2／B5／R0 提案 | 沿用其他模型数组下标；权重损坏仍宣称可评 |
| 无表观头 | `PrimeNet.no_epigenetics` | 是否与三类相同 = unknown | 仅 R0／B1／B2 待核验后 | 借用含表观权重 |
| 指定位点脱靶 | `DeepPrime.Off_specified_site` | 指定位点风险分数 | `S01.ST.B6.offtarget_risk`；R0 | 全基因组发现；在靶效率头补造；未测当真阴性；PE-tag 未核当前等同 |
| 相对插入 z／percIns | `MinsePIE.relative_insertion` | `percIns_z_pred`；`EC.MINSEPIE.*.percIns.v0` | `S01.ST.INS.relative_insertion_abundance`；可选 B7；R0 | **B2**（硬限制）；与绝对率共同 MAE |
| 染色质可编辑性 | `ePRIDICT.light` / `ePRIDICT.full` | `epridict_score`／genome_percentile | B5 位置／染色质轴；R0 | pegRNA 效率 MAE；与 PRIDICT2 分数相乘称原生模型；light 冒充 full |
| ODE 百分比 | `OptiPrime.PREDICT_PE` | `100*c6(t)` | B1／B2／B3／R0（权重缺则未接通） | 与 `percIns`／`corr_perc` 混单位；任意 PBS 优化（PBS=13） |
| 排序分 | `OPED.predict_core` | `oped_editing_score` | B1／R0 | 继承 PRIDICT 三类；无真值设计库当评测 N |
| 预测 PE2 效率 | `EasyPrime.PE2_score` | predicted PE2 efficiency | B1／B2／R0（rawX blocked） | PE3 组合；四组件行当四候选 |
| 预测 PE3 组合 | `EasyPrime.PE3_combo_and_generate` | predicted PE3 efficiency | B1（组合整体）；B7 | PE2 分数冒充；单 guide 分数相乘 |
| DeepPE 三头 | `DeepPE.DeepPE_score` / `PE_type` / `PE_position` | 三套独立分数；窗口 unknown | 各头单独：主模型可提案 B1／B2／R0；另两头偏 B1／R0 | 三子模型拼同一 output_contract；借用 74／99 nt；`deeppe.pth` 冒充 |
| 定量脚本 | `DeepPE.quantification_scripts` | 测量不是预测 | 仅 R0 工程 | 当作 DeepPE_score |
| 方案／设计表 | `DeepPrime.DeepPrime_generate`；`PRIDICT2.pegRNA_design_generate`；`OptiPrime.DESIGN_PE`；`OPED.design_or_web`；`PrimeDesign.rule_generate` | `design_proposals` + 可选分数 | B7；R0 | **B1 原请求成功**；未测当 y |
| 解析期望／次序／几何分 | SimpleFixed 三条 | 非 PE 预测 | B1 对照（有多候选组时）；随机还可叠 B3／B4／B5 | Diverse 保守窗公式无定义；N<k 改 min(k,N)；故意错方向对照 |
| unknown | `TFM.unpublished_ordinary_baseline`；`DeepPrime6.candidate`；`DeepPrime7.candidate` | U01–U12／全部接口 unknown | 不预接入 B2／B6；TFM 挂 B1／B2／R0 无材料不可评 | 填 74 nt 或三类头 |

---

## 2. 纯度头冒充精确编辑选择：默认禁止

S01 任务卡：不得用纯度、脱靶或功能头冒充精确编辑选择分数，**除非该头被预登记为合法代理并单独验收**。

本步**没有**批准任何纯度头作为 B1 代理。

| 候选代理 | 本步 | 若将来预登记必须满足 |
|---|---|---|
| PRIDICT v1 `p_intended` | 未验收；窗口 `required_missing` | 与组内 y 同终点；方向冻结；不得用 `E/(E+I)` 代替 intended 量除非合同就是纯度任务 |
| PrimeNet valid 类 | 权重损坏；未验收 | 三类互斥同分母；不得改下标 |
| DeepPrime 单头 | **永久不适合**当纯度代理 | 单头不能造纯度 |
| ePRIDICT | **不适合** | 不是 PE 效率 |
| MinsePIE percIns | **不适合**当精确编辑选择 | 插入相对丰度；产物常变 |

确定性派生纯度仅当：同一读数分母下精准产物 E 与互斥副产物 I 均由该模型输出，且任务定义为 `E/(E+I)`。分母 0 → `abstain`，父输出仍保留。Feat8 无类别计数 → 不可派生。

---

## 3. 分母错配：即使都像百分比

不得进入同一 MAE／同一「精确编辑选择」面板：

- `F.TP53.corr_perc` = `100*correct/aligned`（`EC.TP53.D16.unfiltered_counts.v0`）
- `F.DP.Measured_PE_efficiency`（处理后，无类别计数）
- `F.MP.percIns`（相对丰度）
- `F.P2.HEKaverageedited`（文库处理后）
- sheet 7 内源 `edited_percentage`
- OptiPrime `100*c6(t)`
- `F.TP53.PEGG_score`／预测列／百分位

百分位、rank、z-score 是 `display_only_derived`，不能把上表变成同一评分单位。

---

## 4. 运行六状态（评分器）

`ok / unsupported_input / missing_input / runtime_error / timeout / abstain` 全部保留。主分析默认必需预测完整；不得用成功行重写候选池。运行失败不填成零效率。

`required_missing` 的科学事实 → `missing_input`。  
超范围编辑长度等 → `unsupported_input`。  
adapter 未实现而源事实充足 → **工程未接通**，记运行／接入状态，**不是** S06 数据不合格。

---

## 5. 本步未接通（工程，非正式资格）

官方函数可重复输出对所有学习器仍 blocked（S03／S04）。因此：不知 PRIDICT2 拟合哪一窗；不知 Genet exp−1 vs 论文 softplus 哪条是所用检查点原生；不知 decoder 三维名称。这些是入口合同未闭合，不是用相关更高的列去闭合。
