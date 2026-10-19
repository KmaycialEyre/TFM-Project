# S07 协调规则、特征合同与桥接设计（正式交付）

**步骤：** S07｜确定任务特异协调、特征与桥接路径（第一层 M04 协调规则）  
**状态：** 提案／未验证。本步定稿**带适用范围的兼容关系、公共／原生特征合同、桥接方案与 E2 条件、校准边界**。不拟合桥接或校准参数，不跑 ComBat，不用全局 z-score 证明尺度一致。不冻结划分／暴露／预算／k／δ／面板（S08／S10）。不物化七表（S09）。不跑模型。不升格 S06「可直接纳入」为已验收基准。普查计数不是已验收 N。指南／审计里 56／56／54 对只作风险索引。**需要桥接 ≠ 已经桥接成功。**  
**整合：** Agent C 收束 `_drafts/A/`（兼容图与公共特征）与 `_drafts/B/`（原生特征与校准边界）。

- **兼容关系、混杂、桥接方案、公共 F0–F4、缺失机制听 A。**  
- **原生特征合同、资产白名单、校准 vs 桥接、公共特征进入 `P_m` 的四态听 B。**  
- 关系词只有：**可确定对应／需要桥接／分别评价。** 禁止 `batch_corrected=true`。可直接纳入 ≠ 已验收。  

C1／C2 decision 只能是 **提案** 或 **未验证**。`fit_executed` 必须保持 false。

`scientific_task_id` 继续用 `S01.ST.*`。`compatibility_view_id` 一律 `unassigned_until_S08`。`benchmark_id` 仍占位 `BM.S05.draft`，`panel_id=unassigned`。

本目录只含**新建**正式文件。`_drafts/` 一字不改。未读 v1.0。未 git commit。

## 1. 本步目的

对应总体／第一层／第二层／第三层执行指南的 S07 并集：写出测量合同×背景的兼容关系、四类协调政策、公共与原生特征合同、桥接设计与 E2 条件，以及同终点校准不得替代桥接的边界。本步写方案，不执行拟合，不宣称任务合格或模型可比较。

- **总体：** 兼容关系图、协调规则与原生参照、特征合同、桥接设计、E2 条件。  
- **第一层：** 兼容图、混杂报告、配对／采集计划、公共及原生特征合同、缺失与信息使用账本。  
- **第二层：** feature_spec、原生资产白名单、参数来源与拟合范围、桥接及输出校准边界。  
- **第三层：** 兼容／分层规则、桥接证据要求、原生合法参照、独立材料采集计划。

## 2. 只读输入（本步不改写）

S07 只读取、不修改下列已存在材料：

- 总体技术路线的 S07；第一层指南 S07／S07.1–S07.6；第二层指南 S07；第三层指南 S07；  
- `S01_科学问题贡献与任务草案/`、`S02_数据来源与模型注册/`、`S03_原始证据与版本冻结/`、`S04_科学对象与测量含义/`、`S05_任务CO与任务合同/`、`S06_来源任务资格与基准成立审计/`（只读承接，不改 S01–S06 文件）；  
- 可行性审计缓存与结果数字：只作**风险约束与哈希对照**，**不是**已验收基准；56／56／54 不是已验收配对数；  
- `_drafts/A/`、`_drafts/B/` 及其 `snapshots/`（正式文件用路径引用，不整目录复制）；  
- 个人克隆：模型侧只读引用，**不是** PE Arena 冻结仓。

未打开、未引用 `v1.0（旧版存档，不需参考）`。未 git commit。未复制 Feat8、FASTQ、`.pt`／`.pkl`／`.sav` 进本目录。未对全库跑特征计算。未拟合桥接或 `b`。未跑 ComBat。

## 3. 交付清单（四份指南 S07 验收并集）

| 类 | 覆盖的指南验收 | 正式文件 |
|---|---|---|
| 1. 兼容关系图 | 总体兼容图；第一层兼容图；第三层兼容／分层规则 | `compatibility_graph.yaml`、`.md` |
| 2. 协调政策 | 总体协调规则；第一层字段同义／重建／桥接／不可联合 | `harmonization_policies.yaml` |
| 3. 混杂可识别性 | 第一层混杂报告 | `confounding_identifiability.md` |
| 4. 桥接设计与 E2 | 总体桥接设计／E2；第一层配对计划；第三层证据要求 | `bridge_design.md`、`e2_conditions.yaml` |
| 5. 公共特征合同 | 总体／第一层公共 F0–F4 | `public_feature_contracts.yaml`、`.md` |
| 6. 原生特征合同 | 总体原生参照；第二层 feature_spec；第三层合法参照 | `native_feature_specs.yaml`、`原生特征合同.md` |
| 7. 原生资产白名单 | 第二层资产与参数来源 | `native_asset_whitelist.md` |
| 8. 校准 vs 桥接 | 第二层输出校准边界；第三层不得互相替代 | `calibration_vs_bridge.md` |
| 9. 公共特征投影 | 第二层公共特征进入 `P_m` 四态；绑定 A 的 `feature_id` | `public_feature_projection.md` |
| 10. 缺失账本 | 第一层缺失与信息使用 | `missingness_ledger.md` |
| 11. TFM 普通模型登记 | 承接 S06；本步无新内部材料 | `TFM普通模型登记.md`、`tfm_registry.yaml` |
| 12. 创新审计 | 各层 S07 C1／C2 | `创新审计_S07.md` |
| 13. 步审计 | 各层 S07 C1／C2 机读 | `audits/S07_step_audit.yaml` |

本导航文件：`README.md`。

草稿 snapshots 路径引用（不复制）：`_drafts/A/snapshots/`、`_drafts/B/snapshots/`。

工程试跑名单（DeepPrime、PRIDICT2.0、简单固定参照）**不是**正式模型母集。

## 4. 草稿与正式文件关系

正式包选定一套文件名。`_drafts/` 仍保留为过程文件。正式包**不是**草稿 snapshots 的再打包。

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/compatibility_graph.yaml` + `.md` | 同名正式文件 | **兼容关系听 A**。C 只追加 HEK 两句并置、sheet7／backsub 限定与 integrator meta |
| `_drafts/A/harmonization_policies.yaml` | 同名正式文件 | 听 A；四类政策不改词 |
| `_drafts/A/confounding_identifiability.md` | 同名正式文件 | 听 A；B 的 `routing_only` 不是 ComBat |
| `_drafts/A/bridge_design.md` + `e2_conditions.yaml` | 同名正式文件 | 听 A；校准边界交叉引用 B，不替代桥接 |
| `_drafts/A/public_feature_contracts.yaml` + `.md` | 同名正式文件 | **公共合同听 A**。B 起草时「尚未落盘」保留为时点 |
| `_drafts/A/missingness_ledger.md` | 同名正式文件 | 听 A；TFM 未知不得写成 ignored |
| `_drafts/A/数据侧创新审计草案.md` | `创新审计_S07.md` C1 | 与 C2 合并 |
| `_drafts/B/native_feature_specs.yaml` + `原生特征合同.md` | 同名正式文件 | **原生听 B**。C 绑定 A 的 `PF.*`，不改 B 草稿 |
| `_drafts/B/native_asset_whitelist.md` | 同名正式文件 | 听 B |
| `_drafts/B/calibration_vs_bridge.md` | 同名正式文件 | **校准边界听 B**；边的关系听 A |
| `_drafts/B/public_feature_projection.md` | 同名正式文件 | **四态听 B**。C 把 A 的 `feature_id` 写入投影说明 |
| `_drafts/B/TFM登记_S07.md` | `TFM普通模型登记.md` + `tfm_registry.yaml` | 听 B；U01–U12 仍 unknown |
| `_drafts/B/模型侧创新审计草案.md` | `创新审计_S07.md` C2 | 与 C1 合并 |

根目录此前无提前落盘的同名正式件（仅 `_drafts/`）。本步不覆盖、不删除草稿。

## 5. 硬默认（S07 必须保持）

- **三词关系。** 只允许可确定对应／需要桥接／分别评价。禁止全局 `batch_corrected=true`。  
- **需要桥接 ≠ 已经桥接成功。** 可直接纳入 ≠ 已验收。普查计数与 56／56／54 不是已验收 N。  
- **C1／C2 decision** 只能是 **提案** 或 **未验证**。`fit_executed=false`。  
- **Diverse 保守完整窗口 B1 不得靠桥接凑组。** 该窗组=0，随机闭式同样无定义。B2／B3 不依赖该组池。  
- **MinsePIE ≠ B1／B2。** percIns 只挂 INS。仿射禁止。results 与 screendata 行数禁止相加。拟合成员未找回则不冻乘数。  
- **ClinVar ≠ PRIDICT2 新监督／共同未见。** 复用边，不是桥接边。  
- **两种「零」分列：** `AMB.DP.ZERO` ≠ `BLK.TP53.ZERO`。  
- **启发式 74 nt ≠ DeepPrime WT74。** 禁止 hg38 补侧翼。该入口 `required_missing`。**不是数据缺失。**  
- **PBS=13**；**Herger HAP1 ≠ 原代 T**。  
- **公共合同听 A；原生 Tm／MFE／缩放听 B。** 公共「更统一」Tm 不得替换 DeepPrime 原生 Tm。  
- **HEK↔K562：** 测量互换分别评价；允许带背景堆叠为不同 observation。不得校正掉细胞，也不得说成禁止出现在同一带背景表。  
- **sheet7：** 比值列可确定重建 ≠ reporter 与内源已等价。  
- **backsub：** 可确定对应是同一测量的标签版本，不是新实验，也不升格 B1。  
- **同终点输出校准 ≠ 测量桥接。** 校准修不了分母。本步不拟合 `b`。  
- **ComBat／全局 z-score 不作尺度证明。** 无交叉设计时保留联合分布差异。  
- **TFM：** ordinary unpublished；公开 unavailable；研究内 unknown；U01–U12 仍 unknown。未知是否读取不得写成 `ignored_by_model`。不因缺席退出分母。  
- **工程试跑 ≠ 正式母集。** 官方函数仍 blocked。不宣称原生已复现。  
- **k／δ／划分／面板未冻。** 不物化七表。不报告实际可评覆盖。

## 6. 未决项与 A／B 并置差异

兼容／混杂／桥接／公共合同／缺失听 A；原生合同／白名单／校准边界／四态听 B。下列差异**没有悄悄删除或升降级**。

1. **公共 Tm 参数。** B 起草时 A 的 `public_feature_contracts` 尚未落盘，B 声明不发明公共 Tm 参数。正式：公共合同听 A（`PF.F1.TM_PUBLIC`：SantaLucia 1998，Na 50 mM，引物 250 nM）；原生 Tm／MFE／缩放听 B。公共「更统一」Tm 不得替换 DeepPrime 原生 Tm。已把 A 的 `feature_id` 绑定进投影说明，**不改 B 草稿**。  
2. **HEK↔K562。** A 判测量互换为**分别评价**，同时允许带背景堆叠为不同 observation。正式两句都保留：不得校正掉细胞差异，也不得说成禁止出现在同一带背景表。B 的 `routing_only` 不是 ComBat。  
3. **sheet7。** 比值列可确定重建 ≠ reporter 与内源已等价。需要桥接的是测量对应，本步未拟合。56／56／54 是风险索引。  
4. **backsub。** 可确定对应是同一测量的标签版本，不是新实验，也不升格 B1。  
5. **TFM。** 听 B：ordinary unpublished；U01–U12 仍 unknown。未知是否读取不得写成 `ignored_by_model`。  
6. **B 起草时点。** 「第一层 A 起草之初不存在／公共合同尚未落盘」保留为历史时点；正式包现已绑定 A。不得把 B 的四态表冒充第一层兼容图。  
7. **无未消除的「对象互相否定」。** 上述是两层问句不同，或起草时点与正式绑定的差，不是互相取消。

## 7. 下一步 S08（本步不做）

S08｜才冻结划分、暴露、预算、指标和审计分母，并在合法范围内拟合。S07 不把「需要桥接」写成「已经桥接成功」。S09 才做独立 E2 与七表物化。S10 才冻结面板。本步不报告实际可评覆盖。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付是否齐（第 3 节 13 类／建议文件） | 是 |
| 是否改了 `_drafts/A/`、`_drafts/B/`、S01–S06、四份指南、可行性审计、baselines、v1.0 | **否** |
| 是否读取或引用 v1.0 目录 | 否 |
| 是否把草稿 snapshots 整目录复制成新大包 | 否（路径引用） |
| 是否把 Feat8 或 `.pt/.pkl/.sav`／FASTQ 复制进 S07 | 否 |
| 是否使用关系词以外的兼容标签或 `batch_corrected=true` | 否 |
| 是否把可直接纳入写成已验收基准／主分析已开放／`task_eligible=true` | 否 |
| 是否把普查组数或 56／56／54 写成已验收 N | 否 |
| 是否把「需要桥接」写成已经桥接成功 | 否 |
| 是否拟合桥接／校准 `b` 或跑 ComBat | 否 |
| 是否把 Diverse 0 组靠桥接凑成 B1 | 否 |
| 是否把 MinsePIE 改名为 B1／B2 或仿射进绝对率 | 否 |
| 是否把 ClinVar 写成 PRIDICT2 新监督 | 否 |
| 是否把启发式 74 nt 写成 DeepPrime WT74 或用 hg38 补侧翼 | 否 |
| 是否把两种「零」混成一种 | 否 |
| 是否用公共 Tm 替换 DeepPrime 原生 Tm | 否 |
| 是否只保留 HEK 两句中的一句 | 否（两句都保留） |
| 是否把 sheet7 比值写成 reporter≡内源 | 否 |
| 是否把 backsub 写成新实验或升格 B1 | 否 |
| 是否把 TFM 未知读取写成 ignored_by_model | 否 |
| 是否宣称原生已复现／任务合格／模型可比较 | 否 |
| 是否冻结划分／面板或物化七表 | 否 |
| S07 `decision` 是否均未写成支持 | 是（仅「提案」或「未验证」） |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（写后复验） |
| `fit_executed` 是否全部 false | 是 |
| TFM U01–U12 是否升格 | 否（仍 unknown） |
| 是否 git commit | 否 |
| `scientific_task_id` 是否仍为 `S01.ST.*` | 是 |
| `compatibility_view_id` | `unassigned_until_S08` |

### 边的三类计数（提案，非正式验收）

| 关系类型 | 边数 | 权威 |
|---|---:|---|
| 可确定对应 | **5** | A |
| 需要桥接 | **5** | A（全部 `fit_executed=false`） |
| 分别评价 | **28** | A |
| **合计** | **38** | 节点 **35**；不是已验收 N |

政策 22 条（字段同义 2／确定性重建 3／经验桥接 3／语义不可联合 14）。E2 条件 13 条（均未执行）。公共特征 16 个（F3 不开放）。原生特征记录 21 条；29 变体完整方法一行总结。四态表 29 变体 × F0–F4。

更完整的逐条审计见 `audits/S07_step_audit.yaml`。
