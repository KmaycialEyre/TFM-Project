# S07 Agent B 草稿（模型侧原生特征、资产白名单、校准边界与公共投影）

日期：2026-09-26  
角色：PE Arena S07 模型侧特征代理（Agent B）  
**decision：提案 / 未验证。**

本目录只含**新建**文件。未改写任何已存在源文件。未读 v1.0。未实现 adapter。未跑官方函数当科学测试。未宣称原生已复现。未冻结划分／母集／面板（S08／S10）。未拟合新参数（含校准偏置 `b`）。未 git commit。未复制权重、Feat8 全表、FASTQ。

**第一层 `_drafts/A/`：** 起草之初不存在；落盘后只读 `compatibility_graph.md`／`.yaml`、`harmonization_policies.yaml`、`confounding_identifiability.md`、`snapshots/README.md`。未改写 A。A 的 README 还列出 `public_feature_contracts.*`、`bridge_design.md`、`e2_conditions.yaml` 等，**本绑定时刻那些文件尚未出现**；公共 F0–F4 冻结参数仍听 A，B 不发明。本草稿按 **S06／S05／S04／S03** 与已读 A 图写成第二层原生视图。**不替代第一层兼容图。** A 的 `compatibility_view_id = unassigned_until_S08`。关系词听 A：可确定对应／需要桥接／分别评价。A 混杂表：细胞／MMR／递送差异不得当实验室测量偏差洗掉；B 的 `routing_only` 不是 ComBat。

工程试跑 ≠ 正式母集。keys-only ≠ 复现。个人克隆 ≠ 冻结仓。ViennaRNA 未装 ≠ 已验收数值。同名 MFE 不保证算法、盐参数或折叠对象相同。公共 Tm「更统一」不得替换 DeepPrime 等已训练模型的原生 Tm。同终点输出校准 ≠ 数据科学桥接，也不能修分母错配。

## 责任分开（本步强制）

| 操作 | 层 | 本目录是否裁定 |
|---|---|---|
| 测量桥接、来源分层、配对 E2 | 第一层 | **否。** A 未落盘；不发明兼容边 |
| 作者原生序列／Tm／结构／标准化 | 第二层完整方法 | 是（合同与白名单；不重算、不验收数值） |
| 平台额外公共特征 | 第一层 F0–F4；B-feature 另立 | 不得硬塞进冻结权重 |
| 同终点低自由度输出校准 | 第二层支持预算；第三层评价 | 只写边界；**本步不拟合 `b`** |

## 硬限制（本步不放开）

- Diverse 保守完整窗口 B1 无定义。
- MinsePIE 不得仿射进 B2。
- ClinVar 不得当 PRIDICT2 新监督。
- TP53 74 nt 对 DeepPrime = `required_missing`，禁止 hg38 补侧翼。
- 单头效率不得造 B6 纯度。
- PRIDICT2 三维不继承 v1 头名。
- 来源 ID、实验后计数、标签标准化、文件名路由不进默认输入。
- 未知表观不填 0。计算失败不填零能量。
- TFM：ordinary unpublished；公开 unavailable；研究内 unknown；U01–U12 仍 unknown。无专属通道。图勾选不导入。

## 29 变体（与 S05／S06 对齐）

`DeepPrime.GuideRNA_existing`／`DeepPrime_generate`／`base_and_FT_family`／`Off_specified_site`；`PRIDICT.v1_intended_unintended_unedited`；`PRIDICT2.deeppridict_existing_candidate`／`pegRNA_design_generate`；`DeepPE.DeepPE_score`／`PE_type`／`PE_position`／`quantification_scripts`；`OptiPrime.PREDICT_PE`／`DESIGN_PE`；`MinsePIE.relative_insertion`；`OPED.predict_core`／`design_or_web`；`EasyPrime.PE2_score`／`PE3_combo_and_generate`；`PrimeNet.with_epigenetics`／`no_epigenetics`；`ePRIDICT.light`／`full`；`PrimeDesign.rule_generate`；`SimpleFixed.R_random_equal_prob_without_replacement`／`R_public_hash_order`／`R_geometry_heuristic_v0`；`TFM.unpublished_ordinary_baseline`；`DeepPrime6.candidate`／`DeepPrime7.candidate`。

缺件保留 `required_missing`。不要把每个变体的每一列都展开成全表；完整方法缺件用一行总结。

## 交付

| 文件 | 内容 |
|---|---|
| `native_feature_specs.yaml` | 机读原生特征合同 |
| `原生特征合同.md` | 人读：对象／片段／单位／软件／拟合范围／是否用标签／与公共合同差异 |
| `native_asset_whitelist.md` | 可原样使用／个人克隆探查／missing |
| `calibration_vs_bridge.md` | 同终点校准 vs 测量桥接；本步不拟合 `b` |
| `public_feature_projection.md` | 公共 F0–F4 → 各变体四态 |
| `TFM登记_S07.md` | 无新内部材料；U01–U12 仍 unknown |
| `模型侧创新审计草案.md` | 合法消费路径 vs 误删生物差异；C1／C2 仅提案／未验证 |
| `snapshots/` | 本步新建小索引；不复制源数据 |

S03 装载上限仍有效：`mean.csv` 列名 ≠ `mean_231124.csv`；GenET `exp(mean)-1` ≠ 论文 softplus；keys-only ≠ 复现。
