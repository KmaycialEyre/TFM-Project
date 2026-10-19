# 公共特征进入 `P_m` 的四态（S07 正式）

日期：2026-09-26。Agent C 整合。**decision：提案 / 未验证。**  
**四态听 B。公共合同／`feature_id` 听 A。**  
草稿：`_drafts/B/public_feature_projection.md`、`_drafts/A/public_feature_contracts.yaml`（路径引用，未改写）。  
快照索引（不复制）：`_drafts/B/snapshots/public_f0f4_four_state_2026-09-26.tsv`。

B 起草时写「A 的 `public_feature_contracts` 本绑定时刻尚未落盘；B 不发明公共 Tm 参数」。该句**保留为起草时点**。正式把 A 的 `feature_id` **绑定进本投影说明**，不改 B 草稿，也不用公共「更统一」Tm 替换 DeepPrime 原生 Tm。

四态词表与 S05 一致：`encoded`／`routing_only`／`ignored_by_model`／`required_missing`。  
**忽略 ≠ 平台删除科学事实。** 缺必需不填默认值。编码等价不是新知识。未知是否读取（TFM）**不得**写成 `ignored_by_model`。  
`E.SEP.P2.DIV.PHYS_TRAIN`：一次请求只 encoded 声明窗。`E.SEP.P2.DIV.HEK_K562`：细胞轴 `routing_only`，**不是**把差异校正掉；也**不是**禁止 HEK 与 K562 出现在同一带背景表（不同 `observation_id`）。

来源 ID、实验后计数、标签标准化、文件名路由：**不进默认输入**。未知表观不填 0。计算失败不填零能量。

## 绑定：A 的 `feature_id` × B 的模块四态

| 模块 | A `feature_id`（公共合同，未全库计算） | 已训练原生主轨默认四态（听 B） | 不得替换的原生 `feature_id`（听 B） |
|---|---|---|---|
| F0 序列与设计 | `PF.F0.SPACER`、`PF.F0.PBS`、`PF.F0.RTT`、`PF.F0.EDIT_OPS`、`PF.F0.LEN_GC`、`PF.F0.CONSTRUCT_WINDOW`、`PF.F0.INSERTION`、`PF.F0.NGRNA`、`PF.F0.BARCODE_BIOLOGICAL` | 多数评分入口 **encoded** 其入口合同内序列；TP53 74 nt = `required_missing`；60 nt sensor = `ignored_by_model` | 不得把启发式 74 nt 写成 `NF.DP.select_cols.24` 的 WT74 |
| F1 理化与结构 | `PF.F1.TM_PUBLIC`（SantaLucia 1998，Na 50 mM，引物 250 nM，℃）、`PF.F1.MFE_PUBLIC`（ViennaRNA 37 °C，须声明折叠对象） | **ignored_by_model** | `NF.DP.Tm1_PBS`…`deltaTm`、`NF.DP.MFE_*`、`NF.P2.Tm_bundle`、`NF.P2.MFE_bundle`、`NF.P2.max_scale.fixed`、`NF.MP.VF_RTT_z`、`NF.MP.loop1_intact`、`NF.MP.Tm_insert` |
| F2 实验前背景 | `PF.F2.CELL`、`PF.F2.EDITOR`、`PF.F2.MMR_DELIVERY_TIME` | 常 **routing_only**；MinsePIE `mmr` 明确则 encoded，未知 `required_missing` 不得填 0 | 不得用来源名替代细胞／编辑器 |
| F3 染色质与位置 | `PF.F3.CHROMATIN_CLOSED`（**不开放**；TRIP LUT 未认证） | 效率头 **ignored**；PrimeNet／ePRIDICT 缺 LUT = **required_missing** | 源基因组坐标 ≠ 整合位置 |
| F4 上游分数 | `PF.F4.UPSTREAM_SCORE`（**不是**平台新特征） | 平台额外：**ignored**；原生固有 DeepSpCas9／DeepCas9_Final 属完整方法 | `NF.DP.DeepSpCas9_score` ≠ `NF.P2.DeepCas9_Final` 直至哈希证明相同 |

同一设计可同时拥有公共／原生／来源原值三视图。替换效果另登 E3／E4 或重训变体；原生主轨保持可复现。

## 0. 四态

| 态 | 含义 | 常见误写 |
|---|---|---|
| `encoded` | 进入序列、数值或**该变体原生**特征 | 把公共统一 Tm 塞进 DeepPrime 24 维 |
| `routing_only` | 按预测前元数据选资产／头／检查点；不冒充新特征 | 按测试表现挑 HEK／K562 头 |
| `ignored_by_model` | 模型不读取；科学身份仍保留 | 写成「数据缺失」或「已删除」 |
| `required_missing` | 此入口必需的事实缺失；返回缺输入 | 用 0、hg38、短窗、light 冒充 full 填上 |

平台额外公共特征或额外上游分数：第一层合同 + B-feature 诊断或独立增强变体。**不得硬塞进冻结权重。** 原生方法固有的 DeepSpCas9／DeepCas9_Final 记为完整方法，不算「平台额外 F4」。

---

## 1. 模块定义（指南 S07.6；公共合同参数听 A，未全库计算）

| 模块 | 公共内容（平台） | 相对原生的默认关系 |
|---|---|---|
| **F0** 序列与设计 | `PF.F0.*`：靶标、spacer／PBS／RTT／scaffold、编辑操作、长度、公共 GC | 多数评分入口 `encoded` 其**入口合同内**的序列；生成器另论 |
| **F1** 理化与结构 | `PF.F1.TM_PUBLIC`／`PF.F1.MFE_PUBLIC`（**B 起草时点：** A 未冻参数。**正式：** 听 A 的 SantaLucia／37 °C 合同；仍不得替换原生列） | 已训练模型：**忽略公共 F1**，改走原生 Tm／MFE |
| **F2** 实验前背景 | `PF.F2.CELL`／`EDITOR`／`MMR_DELIVERY_TIME` | 常 `routing_only`；未知不用来源名或 mmr=0 填 |
| **F3** 染色质与位置 | `PF.F3.CHROMATIN_CLOSED`（不开放） | 效率头多忽略；位置模型缺 LUT → `required_missing` |
| **F4** 平台额外上游 | `PF.F4.UPSTREAM_SCORE`（不是平台新特征） | 冻结主轨 `ignored_by_model`；另立增强变体 |

SimpleFixed 几何使用由已恢复序列**确定性派生**的长度／同聚物，属公共 F0 派生，不是作者 Tm。

---

## 2. 变体 × 模块（主态）

来源覆盖写在「覆盖／例外」。TP53 74 nt、Diverse B1、ClinVar×PRIDICT2 等硬限制不变。

| 变体 | F0 公共序列／设计 | F1 公共 Tm／MFE | F2 背景 | F3 位置／染色质 | F4 平台额外上游 |
|---|---|---|---|---|---|
| `DeepPrime.GuideRNA_existing` | **encoded**（74 nt + PBS／RTT／edit）；**TP53 74 nt = required_missing**；60 nt sensor = **ignored** | **ignored**（走原生 24 维） | **routing_only** 选 base／FT | **ignored** | **ignored**（原生 DeepSpCas9 ≠ 平台额外） |
| `DeepPrime.DeepPrime_generate` | 生成器 **encoded** 标记序列；原请求已测 PBS／RTT 对 B1 成功 = **ignored** | **ignored** | **routing_only** | **ignored** | **ignored** |
| `DeepPrime.base_and_FT_family` | 同 GuideRNA | **ignored** | **routing_only** 独立检查点 | **ignored** | **ignored** |
| `DeepPrime.Off_specified_site` | 在靶 + 指定 off 74 nt **encoded**／缺序列 **required_missing** | **ignored** | **routing_only** | **ignored**（指定位点不是全基因组发现） | **ignored** |
| `PRIDICT.v1_*` | 序列对拟 encoded；窗口 unknown → 当前 **required_missing** | **required_missing**（禁借 PRIDICT2／DeepPrime 生成器） | **ignored**／unknown | **ignored** | **ignored** |
| `PRIDICT2.deeppridict_existing_candidate` | **encoded** 声明的那一扇 99 nt 窗 + spacer／PBS／RTT；另一扇本请求 **ignored** | **ignored**（走原生 max-scale Tm／MFE） | **routing_only** HEK／K562 | **ignored**（位置走 ePRIDICT） | **ignored**（禁把 ePRIDICT 乘进本变体称原生） |
| `PRIDICT2.pegRNA_design_generate` | `editseq` **encoded**；B1 关闭改产物选项 | **ignored** | **routing_only** | **ignored** | **ignored** |
| `DeepPE.DeepPE_score` | 专用窗 **required_missing**；74／99 = **ignored** | **required_missing** | unknown→不填默认 | **ignored** | **ignored** |
| `DeepPE.PE_type`／`PE_position` | 同上 | **required_missing** | unknown | **ignored** | **ignored** |
| `DeepPE.quantification_scripts` | **ignored**（不是预测器） | **ignored** | **ignored** | **ignored** | **ignored** |
| `OptiPrime.PREDICT_PE` | 序列＋机制描述符拟 **encoded** | **ignored**（不替换 ODE 内部量） | **routing_only**；文件名 **forbidden** | **ignored** | **ignored** |
| `OptiPrime.DESIGN_PE` | 上游 4 bp 起 **encoded** | **ignored** | **routing_only** | **ignored** | **ignored** |
| `MinsePIE.relative_insertion` | 插入＋spacer／PBS／HA **encoded** | **ignored**（走原生 VF／cofold；公共 Tm 不替换） | `mmr` 明确则 **encoded**，未知 **required_missing** 不得填 0 | **ignored**（四命名靶点不是全基因组） | **ignored** |
| `OPED.predict_core` | BED 靶＋PBS／RTT；StartLocation **ignored** | **required_missing**（字典缺） | **ignored** | **ignored** | **ignored** |
| `OPED.design_or_web` | 网页坐标 **required_missing** 直至等同核验 | **ignored** | **ignored** | **ignored** | **ignored** |
| `EasyPrime.PE2_score` | 四组件 rawX **required_missing**（blocked）；ngRNA PE2 = **ignored**（不得填距离 0） | 原生 23 维缺则 **required_missing**；公共 F1 **ignored** | **ignored**／unknown | **ignored** | 原生 DeepSpCas9 缺 **required_missing**；平台另加 Cas9 **ignored** |
| `EasyPrime.PE3_combo_and_generate` | ngRNA **required_missing** 若缺角色 | **ignored** | **ignored** | **ignored** | PE2 分数 **ignored**（不得相乘） |
| `PrimeNet.with_epigenetics` | 序列窗 **encoded**；DeepPrime 74 nt **ignored** | **ignored** | **routing_only** 细胞／装配匹配 | 真整合表观 **encoded**／缺 **required_missing**（禁填 0）；源基因组坐标 **ignored** | **ignored** |
| `PrimeNet.no_epigenetics` | 序列 **encoded** | **ignored** | **routing_only** | 表观通道 **ignored** | **ignored** |
| `ePRIDICT.light` | spacer／PBS／RTT／74／99 **ignored** | **ignored** | 训练于 K562 是模型身份，不是序列特征 | 实际 hg38 位置 **encoded**／LUT 缺 **required_missing** | 本变体**就是**染色质打分器；把分数再塞进 PRIDICT2 = 他变体 F4，本行不 encoded |
| `ePRIDICT.full` | 同 light | **ignored** | 同 light | 更大轨道；缺 **required_missing**；禁 light 冒充 | 同 light |
| `PrimeDesign.rule_generate` | 标记编辑串 **encoded** | **ignored** | **ignored** | **ignored** | CFD **ignored**（非 PE 效率） |
| `SimpleFixed.R_random_*` | 序列 **ignored**；N、k **encoded**（决策组，非 F0 序列） | **ignored** | **ignored** | **ignored** | **ignored** |
| `SimpleFixed.R_public_hash_order` | 序列 **ignored**；ID **encoded** | **ignored** | **ignored** | **ignored** | **ignored** |
| `SimpleFixed.R_geometry_heuristic_v0` | 几何／同聚物 **encoded**（公共 F0 派生） | **ignored**（不用 Tm／MFE） | **ignored** | **ignored** | 作者分数／百分位 **ignored** |
| `TFM.unpublished_ordinary_baseline` | 全部 **required_missing**／unknown | 同左 | 同左 | 同左 | 同左；**不得写 ignored** |
| `DeepPrime6.candidate`／`DeepPrime7.candidate` | 全部 **required_missing**；禁填 74 nt | 同左 | 同左 | 同左 | 同左 |

---

## 3. 覆盖／例外（必须保留的生物差异）

1. **TP53 × DeepPrime：** 60 nt = `ignored_by_model`（不是缺数据）。74 nt = `required_missing`（不是可用 hg38 补成 encoded）。忽略不删除 Gould 方向已核回的设计事实。  
2. **Diverse 保守窗 B1：** 不是 F0 `required_missing`，是**指标无定义**。B2／B3 不依赖该组池。不得放宽侧翼凑组。  
3. **ClinVar × PRIDICT2：** 序列对 PRIDICT2 可以编码，但监督／共同未见 **当前不合格**（穿透复用）。编码 ≠ 新监督。  
4. **MinsePIE：** F0 插入序列 encoded 不使 percIns 变成 B2。公共 F1 更统一的 Tm 不得替换 `VF_RTT_z`／`loop1_intact`。  
5. **PRIDICT2 双窗：** 一次 `request_id` 只 encoded 声明列；另一列 ignored。缺一扇窗 ≠ 自动全来源不合格。不得按相关选列。  
6. **ePRIDICT 不读 PBS／RTT：** `ignored_by_model`。缺实际整合位置：`required_missing`。不得把忽略写成「这些 guide 没有设计」。  
7. **PrimeNet：** sensor 来源坐标 ignored，不得替代真整合。未知表观 `required_missing` 或改 no_epigenetics，禁止填 0。  
9. **A 混杂表：** 细胞／MMR／递送／sensor vs 内源优先保留为条件。B 的 `routing_only` 只选已有检查点／头，**不是**把不可识别的实验室净效应洗掉。

---

## 4. 平台额外特征的合法消费路径

| 新公共量 | 冻结原生主轨 | 合法另立 |
|---|---|---|
| 公共统一 Tm／MFE | DeepPrime／PRIDICT2／MinsePIE：**ignored** | E3／E4 或 B-feature 重训变体 |
| ePRIDICT 分数 × PRIDICT2 | PRIDICT2 主轨：**ignored** | 显式增强变体 + 暴露账 |
| 额外染色质进入 DeepPrime 24 维 | **禁止改维度沿用原权重** | S15 B-feature |
| 查询集百分位／全局 z | **forbidden** | 无 |
| 文件名／来源 ID | **forbidden** | 无 |

「模型结构需要改才能消费新增字段」不能冒充原生权重的无损接入。

---

## 5. 与 S05 白名单的衔接

`task_input_whitelist.md` 的 `pre_prediction` 字段仍须再过本表：白名单字段可以被某变体 `ignored_by_model`。S01 黑名单本步不放宽。评分器持有的效率／计数列保持 `scoring_only`，不因「公共 F0 已有序列」而进入张量。
