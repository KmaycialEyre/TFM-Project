# 字段语义字典（S04.3）

每个映射记录：原字段、对象、子实验、单位、方向/边界、计算方法、取值范围、缺失含义、证据位置、目标字段、转换规则、证据等级。同名不得直接连接。

机器可读：`field_semantic_dictionary.yaml`。

## 高风险同名

### PBS / RTT 书写

| 原字段 | 来源 / 子实验 | 对象 | 方向 / 边界 | 目标字段 | 转换 | 等级 |
|---|---|---|---|---|---|---|
| `PBS`, `RTT`, `PBS_RTT_5to3` | TP53 设计 | design | `PBS_RTT_5to3` 已是 pegRNA 5'→3' 延伸；正链展示 PBS/RTT 需 **rev**（非 RC）后 RTT 在前 | `pbs_5to3`, `rtt_5to3`, `extension_5to3` | `+`: rev(RTT)+rev(PBS)；`-`: RTT+PBS。保存原串 | reconstructed（公式）+ source_explicit（列） |
| `PBS`, `RTT`, `Extension_seq` | PRIDICT2 sheet2/7 | design | 表内已是设计 5'→3'（本轮未发现需按链反转）；`Extension_seq` 可能含 overhang | 分段保存，禁止改拼 | 原样 | source_explicit |
| `RT-PBS_right4`, `RT-PBSlen`, `RTlen`, `PBSlen` | DeepPrime Feat8/Small | design | 名称 RT-PBS：长度 `RTlen+PBSlen=RT-PBSlen` 全表成立；右 4 nt 片段 | `rt_pbs_len` 等 | 不得改名为 `PBS_RTT` 后与 Gould 拼接 | source_explicit |
| `PBS`, `spacer`, `HA` | MinsePIE screendata / ST6 | design | 小写 spacer 常见；HA=homology arm ≠ TP53 homology_overhang 同一算法 | 原样 | 按靶点映射 | source_explicit |

### 长度

| 原字段 | 来源 | 是否含编辑/同源尾 | 转换 |
|---|---|---|---|
| TP53 `PBS_length`/`RTT_length` | 等于字符串长（28219/28219） | RTT 含编辑与 overhang（`homology_overhang` 另列） | 重算公共长度用确定片段；原生另存 |
| PRIDICT2 `PBSlength`/`RTTlength`/`RTToverhanglength`/`Correction_Length` | sheet2/7 | Correction_Length=校正区全长（特征词典 sheet1） | 不得与 `RTlen` 直接比 |
| DeepPrime `RTlen`/`PBSlen`/`RHA_len` | Feat8 | RHA=RT homology arm | 与 PRIDICT2 RTToverhang 需证据再对齐 |

### 编辑位置

| 原字段 | 基准 | 参考还是产物 | 缺失 / 多碱基 |
|---|---|---|---|
| TP53 `distance_to_nick` | 本轮 + 链与 1-based 基因组 nick 算术一致（peg_0） | 基因组变异相对 nick | 多碱基如何取点未全表核；保留区间 |
| TP53 `start`,`end` | 重建 1-based closed（SNV start=end） | 变异 | 内部 `[start-1,end)` |
| PRIDICT2 `Editing_Position` | 未声明 0/1 | 相对 wide 窗口（inferred） | `ambiguous` 至 notebook 冻结 |
| DeepPrime `Edit_pos`,`Edit_len` | 未声明 | 相对 WT74 | 不与 `distance_to_nick` 连 |
| sheet7 `Edit_position` | 未声明 | 与 Diverse 未必同原点 | 分合同 |

### 细胞 / 编辑器

| 原字段 | 查什么 | 规范 |
|---|---|---|
| `cell_line` MinsePIE | `HEK293T`,`HAP1`,`HAP1dMLH1`,`rc` | `rc`≠细胞；HAP1≠原代 T |
| DeepPrime 文件名 293T / A549 / PE2 / PE2max Opti | 母系、编辑器、Conv vs Opti | Cellosaurus 级 ID 本步未赋；context 分列。A549 Opti ≠ OptiPrime 研究 |
| PRIDICT2 列前缀 HEK/K562/AdV/HepG2 | 同研究多条件 | 空=未测 |
| `PE2`,`PEmax`,`PE4` 标签 | Cas/RT/辅助/ngRNA/递送 | 保存作者名+可核组成；未知不靠名称补齐。本轮 MinsePIE 实验名含 PE2/PBPE/FEN1/TREX1 |

### 效率列（不得互相填）

| 原字段 | 合同 | 单位 | 缺失含义 |
|---|---|---|---|
| `corr_perc` | EC.TP53.D16.unfiltered | 百分数；精确/对齐 | aligned=0 → 定义未知 |
| `corr_perc_backsub` | EC.TP53.D16.backsub | 百分数；max(0, −质粒) | 可为边界 0 |
| `HEKaverageedited` 等 | Diverse library | 百分数 native | 空=未测（HEK 空 7184 观察） |
| `K562_edited_percentage_endogenous` 等 | sheet7 | 百分数 | 空=该细胞未测 |
| `PE_editing_efficiency` | sheet12 | 未声明尺度的 native | 空=该整合未给 PE 值（1202 中 20 空观察） |
| `Measured_PE_efficiency` | DeepPrime | 处理后效率 | 0≠实测零编辑 |
| `percIns` | MinsePIE | 相对丰度 | 0≠B2 零效率 |
| `PEGG_score` | 设计 | 分数 | 不是测量 |
| `PRIDICT*` / `ePRIDICT*` / `DeepSpCas9_score` | 预测/特征 | — | 不得填测量 |

### 其他

- `Fold`：DeepPrime 配方成员 {0–4,Test}，不是重复 ID。
- `barcode`：Diverse 行主键（29803 唯一观察）；TRIP 整合标签（1202 唯一观察）。两库 barcode 空间不同，禁止跨库当 same_design。
- `wide_initial_target` vs `wide_initial_train`：见坐标文。
- `group` / `testset_fold`：作者相似组 / 折；不是位点，不是 B1。
- `variant_type` TP53：SNV/DEL/INS/ONV。ONV≠未测。
- `type_sub/ins/del`：独热（本轮和为 1）。可并存于作者多编辑时本表未见。
- `Reads_in_input` vs `Reads_aligned_all_amplicons`：后者才是 corr_perc 分母。
- `byproduct_all` vs `byproduct_INDEL`：包含关系，不可相加。
- `wt_qwc`/`edit_qwc`：CRISPResso 窗口字符串，常见 5-55；未用 FASTQ 核。
- MinsePIE `set` / `axis_name` / `experiment`：文库批次与条件键；`percIns_z` 按 axis_name 标准化。

证据位置一律指向 `可行性审计/原始资料/` 文件名 + 本步 snapshots JSON。转换规则默认：保存原生；仅在公式已核回时写 reconstructed 列。
