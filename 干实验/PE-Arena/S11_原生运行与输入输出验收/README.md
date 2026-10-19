# S11 原生运行与输入输出验收（正式交付）

**步骤：** S11｜实现并验收模型专属输入、原生运行和输出合同  
**状态：** 提案／未验证。本步是**输入输出验收合同**（参考案例、字段账、预测合同、运行状态机、薄验收器、族尝试行），**不是**原生已复现，**不是**主分析已开放，**不是**模型可比较，**不是**基准已验收，**不是** S12 任务感知评分闭环，**不是** S13 封存，**不是** S14 原生赛道正式结果。全部 `task_eligible=false`。`accepted_benchmark=false`。`fit_executed=false`。`batch_corrected=false`。`in_S=false`。共同面板仍空。`C_task`／`C_end`：**未核定**。本步拒绝结果不能当成模型表现。  
**整合：** Agent C 收束 `_drafts/A/` 与 `_drafts/B/`。不改写草稿，不改科学裁定。

- **参考案例、信息消费、请求身份听 A**（`_drafts/A/`）。peg_2：aligned=1431，correct=23，corr_perc≈1.607。DeepPrime 预期 `missing_input` + `required_missing_wt74`，score 空。真值不进输入。禁止 hg38 补侧翼。  
- **预测合同、运行状态、验收脚本、族尝试行、校准未拟合、TFM 听 B**（`_drafts/B/`）。  
- A 与 B 若用词并置，两句都保留（第 6 节），不要升级或删除。

`scientific_task_id` 仍为 `S01.ST.*`。`S05.TS.*` 只是 `task_spec_id`。T01–T15 不是 `task_id`。PE Arena 内没有冻结权重。`attempted_runs` 里没有真实模型的 `status=ok` 且 score 非空。合成 ok 只属于 `SYNTH.engineering_only`。

本目录只含**新建**正式文件与从草稿 `cp` 的副本。`_drafts/` 一字不改。未读旧版存档。未 git commit。未复制 Feat8、xlsx 源表、`.pt`／`.pkl`／`.sav`／`.pth`、FASTQ、S09 全库 parquet。未下载权重或 SRA。未数值拟合。未编造模型分数。未宣称原生已复现。

## 1. 本步目的

对应总体／第一层／第二层／第三层执行指南的 S11 并集：把真实来源记录收成合法原生输入的参考案例，写下被读取／忽略／缺失的字段账，固定预测长表合同、六类运行状态和薄验收器，对已登记族各记一行本步尝试。书面合同优于架构图勾选。源码观察 ≠ 已经跑通。键名对上 ≠ 原生复现。S12 才做任务感知评分闭环。S13 才封存。S14 才跑原生赛道的正式结果。

- **总体：** 原生参考、专属输入、输出合同与失败状态。  
- **第一层：** 来源记录 → CO → 合法投影；乱序／分批不改 `request_id`；真值隔离。  
- **第二层：** M08 预测合同、六类状态、族尝试行、校准只登记不拟合。  
- **第三层：** 最小键、失败空分、left join 保留预期键。

本步不宣称基准已验收、主分析已开放、模型可比较、原生已复现、学习已获益。工程试跑 ≠ 正式母集。接口匹配 ≠ 科学兼容。个人克隆不是冻结仓。1 bp 或少数 indel 行不能给全部编辑类型盖章。

## 2. 只读输入（本步不改写）

S11 只读取、不修改下列已存在材料：

- 总体技术路线的 S11；S12／S13／S14 只读边界，本步不执行；  
- 第一层指南 S11；第二层指南 S11.1–S11.8；第三层指南 S11；  
- `S01_科学问题贡献与任务草案/`、`S02_数据来源与模型注册/`、`S03_原始证据与版本冻结/`、`S04_科学对象与测量含义/`、`S05_任务CO与任务合同/`、`S06_来源任务资格与基准成立审计/`、`S07_协调规则特征与桥接设计/`、`S08_冻结划分暴露预算指标与审计分母/`、`S09_基准包构建与数据侧验收/`、`S10_模型能力匹配与共同面板/`（只读承接，**不改** S01–S10 文件）；  
- 可行性审计源码路径：只作**实施路径索引**，不是已经跑通；  
- `_drafts/A/`、`_drafts/B/` 及其 `snapshots/`（正式文件用 `cp` 复制约定交付物；snapshots 路径引用，不整目录再打包）；  
- 个人克隆：模型侧只读引用，**不是** PE Arena 冻结仓。

未打开、未引用目录名含「v1.0」的旧版存档。未 git commit。未复制 Feat8、xlsx 源表、FASTQ、`.pt`／`.pkl`／`.sav`／`.pth`、S09 全库 parquet 进本目录。未下载 SRA 或权重。未数值拟合。未跑真实模型。

Feat8 只作 lineage 引用：sha256 `7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263`，`feat8_copied=false`。

## 3. 交付清单（四份指南 S11 验收并集）

| 类 | 覆盖的指南验收 | 正式文件 | 权威 |
|---|---|---|---|
| 1. 参考案例 | 第一层来源→合法投影；总体／第二层 S11.1 真实错配（数据侧） | `reference_cases.yaml`、`参考案例.md` | A |
| 2. 信息消费 | 第一层读取／忽略／缺失；四态字段账 | `information_consumption.yaml` | A |
| 3. 请求身份 | 第一层乱序／分批、B1∩B2、backsub、生成器 | `request_identity.md` | A |
| 4. 预测合同 | 第二层／第三层最小键、四类 `output_kind`、连接政策 | `prediction_contract.yaml`、`预测合同.md` | B |
| 5. 运行状态 | 第二层／第三层六类状态与 reason_code | `run_status_policy.yaml` | B |
| 6. 族尝试行 | 第二层 S11.4 无权重不得 ok | `attempted_runs.yaml` | B |
| 7. 薄验收器 | 第二层 S11.8 工程性质（合成表） | `scripts/validate_prediction_contract.py` | B |
| 8. 校准未拟合 | 第二层 S11.5 公式登记 | `calibration_not_fit.md` | B |
| 9. TFM 普通模型登记 | 第二层 G：同一合同，无专属通道 | `TFM普通模型登记.md`、`tfm_registry.yaml`、`TFM登记_S11.md` | B |
| 10. 创新审计 | 各层 S11 C1／C2 | `创新审计_S11.md` | A 的 C1 + B 的 C2 |
| 11. 步审计 | 各层 S11 C1／C2 机读；案例数与尝试行复算 | `audits/S11_step_audit.yaml` | C 复算 |

本导航文件：`README.md`。

只读复算：`scripts/recount_s11_formal.py`（禁止写回 `_drafts/` 或 S01–S10）。

草稿 snapshots 路径引用（不复制大文件）：`_drafts/A/snapshots/`、`_drafts/B/snapshots/`。小导航：`snapshots/README.md`。

合成 `ok` 行仅 `SYNTH.engineering_only`，**不是** S02 模型，也不是正式母集评分。

## 4. 草稿与正式文件关系

正式包选定一套文件名。`_drafts/` 仍保留为过程文件。A／B 约定交付物用 **`cp` 原样复制**，不改 YAML 科学裁定。C 只新建 README、创新审计、步审计、TFM 正式摘要、snapshots 导航，以及只读复算脚本；正式验收脚本仅把 `PE_ARENA` 指到 arena 根，使其读取本目录 YAML 与 S02 注册表，**不写草稿**。

| 草稿 | 正式落点 | 处理 |
|---|---|---|
| `_drafts/A/reference_cases.yaml`、`参考案例.md` | 同名正式文件 | **原样 `cp`**。听 A |
| `_drafts/A/information_consumption.yaml` | 同名正式文件 | 听 A；静态预期 ≠ 已经消费 |
| `_drafts/A/request_identity.md` | 同名正式文件 | 听 A；本步无乱序实测 |
| `_drafts/A/数据侧创新审计草案.md` | `创新审计_S11.md` C1 | 与 C2 合并；草稿不改写 |
| `_drafts/B/prediction_contract.yaml`、`预测合同.md` | 同名正式文件 | **原样 `cp`**。听 B |
| `_drafts/B/run_status_policy.yaml` | 同名正式文件 | 听 B |
| `_drafts/B/attempted_runs.yaml` | 同名正式文件 | 听 B；真实 ok 非空分数 0 |
| `_drafts/B/scripts/validate_prediction_contract.py` | `scripts/validate_prediction_contract.py` | 听 B；正式副本只改 `PE_ARENA` 定位，不写草稿 |
| `_drafts/B/calibration_not_fit.md` | 同名正式文件 | 听 B；`fit_executed=false` |
| `_drafts/B/TFM登记_S11.md` | `TFM登记_S11.md` + `TFM普通模型登记.md` + `tfm_registry.yaml` | 听 B；U01–U12 仍 unknown |
| `_drafts/B/模型侧创新审计草案.md` | `创新审计_S11.md` C2 | 与 C1 合并 |

根目录此前无提前落盘的同名正式件（仅 `_drafts/` 与本步 C 新建）。本步不覆盖、不删除草稿。未复制 A／B 的草稿 README。

## 5. 硬默认（S11 必须保持）

- **C1／C2 decision** 只能是 **提案** 或 **未验证**。禁止支持／部分支持／不支持。  
- **peg_2：** aligned=**1431**，correct=**23**，corr_perc≈**1.607**（精确值 1.607267645003494）。真值不进输入。  
- DeepPrime 预期 **`missing_input` + `required_missing_wt74`**，score 空。不是 `data_missing`，不是把整族划出 U。禁止 hg38 补侧翼。  
- `attempted_runs` 里没有真实模型的 `status=ok` 且 score 非空。合成 ok 只属于 **`SYNTH.engineering_only`**。  
- 缺权重是**资产失败**，不是能力外，score 不是 0。  
- 不宣称原生已复现。源码观察 ≠ 已经跑通。1 bp 或少数 indel 行不能给全部编辑类型盖章。  
- 共同面板仍空。`task_eligible` false。`C_task`／`C_end` 未核定。`fit_executed` false。  
- TFM 无专属通道，U01–U12 unknown。未知读取不得写成 `ignored_by_model`。DeepPrime 对 60 nt sensor 的 ignored 是该入口的既有合同，不要推广成 TFM。  
- MinsePIE 未产出绝对效率。公共 Tm 未替换原生 Tm。  
- 本步拒绝结果不能当成模型表现。S12 才评分。S13 才封存。S14 才跑原生赛道正式结果。  
- PBS=13 是 OptiPrime 文库约束，不是 Gould 全表事实。HAP1 ≠ 原代 T。MinsePIE ≠ B1／B2。ClinVar 不是 PRIDICT2 新监督。  
- 禁止 `batch_corrected: true`。禁止 `min(k,N_g)`。`N_g<k` 为不适用。  
- 不得把 spacer_len 改成 19。PE2 没有 ngRNA：不适用，不是距离 0。Easy-Prime 四行组件 ≠ 四个候选。  
- `BLK.TP53.ZERO` ≠ 实测零 ≠ `AMB.DP.ZERO`。未知 MMR 不得写成 0。

## 6. 未决项与 A／B 并置差异

参考案例／信息消费／请求身份听 A；预测合同／运行状态／验收脚本／族尝试行／校准未拟合／TFM 听 B。下列差异**没有悄悄删除或升降级**。A 与 B **没有**「对象互相否定」要消掉的条款。

1. **DeepPrime×TP53 运行状态。** A：peg_2 预期 `missing_input` + `required_missing_wt74`，同时 `also_asset_unavailable=true`，score 空。B：DeepPrime **族**尝试行为 `runtime_error` + `asset_unavailable`；**另记** TP53 行为 `missing_input` + `required_missing_wt74`。两句都保留：缺 74 nt 是该来源×该入口；缺权重是资产失败。两者都不是整族 `unsupported_input`，都不是 score=0。  
2. **60 nt sensor 的 ignored。** A：静态预期 DeepPrime 入口忽略 60 nt，但 `consumption_evidence=not_run_no_weights`，本步不得写成模型已经忽略。B：`sensor_60nt_is_ignored_by_model_not_recovered_wt74` 是该入口既有合同。两句都保留。正式：DeepPrime 对 60 nt 的 ignored 是入口合同，**不要推广成 TFM**；未知读取不得写成 `ignored_by_model`。实际消费未验证。  
3. **信息消费账 vs 预测合同。** A 写 `information_consumption.yaml`（四态字段账，消费证据全是 `not_run_no_weights`）。B 写预测合同、运行状态机、族尝试行。两句都保留。正式字段账听 A；运行状态／尝试行听 B。不要用 B 的合同词把 A 的「未消费」升格成「已经 encoded／ignored」。  
4. **参考案例 vs 原生参考集。** A 交出 9 个真实来源→合法投影案例（peg_2 核回 aligned=1431、correct=23）。B：S11.1 真实原生输入／中间特征／原始输出参考集**未物化**（无冻结权重，不能编造作者输出）。两句都保留：A 的案例不是已物化的原生等价参考集。源码观察 ≠ 已经跑通。  
5. **panel_id。** A 草稿头 `panel_id=unassigned`，`common_panel=empty_prequalified_intersection`。S10 共同面板 `PAN.S10.common.prequalified.v0` 仍空。两句都保留：本步不开放主分析。  
6. **合成 ok。** B 验收脚本合成 `ok` 仅 `SYNTH.engineering_only`。A 本步 `status=ok` 非空模型分数 = 0。两句都保留。  
7. **请求身份。** A 写乱序／分批不改 `request_id` 的数据侧合同，本步无实测。B 薄验收器用合成表证明乱序不改 `request_id`。两句都保留：合成 PASS 不是乱序不变性已在真实模型上测过。  
8. **校准。** 听 B：公式只登记，`fit_executed=false`。A 未拟合。两句都保留。  
9. **TFM。** 听 B：U01–U12 仍 unknown。A 的 `LED.S11.A.TFM.unknown` 交叉引用：未知不得写成 ignored。两句都保留。  
10. **MinsePIE。** A：Gly4 percIns 只在 `sealed_truth`，无 `.sav`。B：未产出绝对效率。两句都保留。  
11. **HEK↔K562、两种零、74nt≠WT74、PBS=13、HAP1≠原代 T、公共 Tm、禁止共同 MAE、生成器不得替换已测 PBS／RTT。** 两边都保留，不删一句。

## 7. 下一步（本步不做）

- **S12** 才做任务感知评分闭环。本步拒绝结果不能当成模型表现。合成指标函数（2／5／20／40）不是正式评分。  
- **S13** 才封存。本步不锁定双赛道实验，不把合同 YAML 写成已封基准。  
- **S14** 才跑原生赛道的正式结果。本步不装载权重、不物化正式 `predictions.parquet`、不宣称原生已复现。  
- 需要拟合的校准仍然未执行。本步不把「需要桥接」写成「已经桥接成功」。不把空共同面板写成已开放主分析。S 仍未取得，所以不报告可评覆盖百分比，不计算已填的 `C_task`／`C_end`。

## 8. 自检结果

| 检查 | 结果 |
|---|---|
| 交付是否齐（第 3 节 11 类） | 是 |
| 是否改了 `_drafts/A/`、`_drafts/B/`、S01–S10、四份指南、架构图、可行性审计、baselines、其他成员 workspace | **否** |
| 是否读取或引用目录名含「v1.0」的旧版存档 | 否 |
| 是否把 Feat8、xlsx 源表、`.pt/.pkl/.sav/.pth`、FASTQ、S09 全库 parquet 复制进 S11 正式目录 | 否 |
| 是否下载 SRA 或权重 | 否 |
| 是否数值拟合或跑真实模型 | 否 |
| 是否改写草稿或「修正」数字 | 否（约定交付物 `cp` 原样；C 只复算；正式脚本仅改 `PE_ARENA` 定位） |
| 是否编造模型分数或宣称原生已复现 | 否 |
| 是否把源码观察写成已经跑通 | 否 |
| 是否用 hg38 补 74 nt 或把真值写入输入 | 否 |
| 真实 `ok` 且非空分数计数 | **0** |
| 是否把缺权重写成能力外或失败填 0 | 否 |
| 是否把 1 bp／少数 indel 给全部编辑类型盖章 | 否 |
| 是否把 MinsePIE 写成已产出绝对效率 | 否 |
| 是否用公共 Tm 替换原生 Tm | 否 |
| 是否把 TFM 未知读取写成 ignored_by_model，或把 DeepPrime 60 nt ignored 推广成 TFM | 否 |
| 是否宣称任务合格／模型可比较／主分析已开放 | 否 |
| 是否报告已计算的 C_task／C_end 或可评覆盖％ | 否 |
| S11 `decision` 是否均未写成支持 | 是（仅「提案」或「未验证」） |
| YAML 是否可被 `yaml.safe_load` 解析 | 是（写后复验） |
| `fit_executed` 是否全部 false | 是 |
| `task_eligible` 是否全部 false | 是 |
| 薄验收器正式副本是否通过 | **是**（exit 0） |
| 是否 git commit | 否 |
| `protocol_id` | `PROT.S08.draft` |

### 复算计数（提案，非正式验收）

正式 YAML／S09 只读 parquet 由 `/Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python` + `yaml.safe_load` + pandas 再读，不是口头抄写。

| 对象 | 复算 | 权威 | 不是 |
|---|---:|---|---|
| 参考案例 | **9** | A | 不是已物化原生等价参考集 |
| 字段账条目 | **18**；`not_run_no_weights` | A | 不是已经消费 |
| peg_2 aligned／correct／corr_perc | **1431**／**23**／**1.607267645003494** | A（S09 就地核回） | 不是模型分数 |
| peg_2 WT／byproduct | **1216**／**192**（和=1431） | A | 不得进输入 |
| DeepPrime WT74 `required_missing` | **113331／113331**；序列非空 **0** | A | 禁止 hg38 |
| S02 族／变体 | **18**／**33** | B | 不另造族 ID |
| 族尝试行 | **18**；另记 TP53 **1** | B | 不是原生已跑 |
| 尝试行状态（全部 19） | ok **0**；unsupported **0**；missing_input **1**；runtime_error **14**；timeout **0**；abstain **4** | B | 拒绝不是表现 |
| 真实 ok 且非空分数 | **0** | A 与 B | 合成 ok 只属 SYNTH.engineering_only |
| `task_eligible` true | **0** | A 与 B | |
| `C_task`／`C_end` | 未核定 | B | 不填 0 或 100 |
| `fit_executed` | false | A 与 B | 校准只登记 |
| 共同面板事先合格对象 | **0** | S10 A | 本步未开放 |
| `feat8_copied` | false | A 与 B | 只引用 sha256 |

更完整的逐条审计见 `audits/S11_step_audit.yaml`。
