# CO 类型与版本（S05 正式交付）

- 日期：2026-09-23。Agent C 整合。CO 类型／版本、最小事实、允许缺项 **听 A**。
- 草稿：`_drafts/A/CO类型与版本.md`、`_drafts/A/co_types.yaml`。机器可读：`co_types.yaml`。
- 模型编码是 `P_m` 关联视图，不是本文件主键。四态听 B 的 `投影合同.md`。
- decision：**提案 / 未验证**。定稿类型的最小事实、允许缺项与版本号。不把类型存在写成任务合格。
- CO = Canonical Observation（规范观测）。版本 `v1` 表示本步语义合同，不是数据冻结、不是已验收基准。

## 1. 原则

- 任务公共必需字段只表达**科学事实**。某模型的固定窗口、Tm、RNA 结构或列顺序由模型输入合同决定；缺一项只影响需要它的模型，不改写 CO 类型。
- 实际终点、条件或对象身份缺失，按科学资格处理（S06），不靠更换终点来迁就模型输入。
- 效率观测和候选组通过**引用**连接；纯度、产物、脱靶按各自粒度扩展，避免复制独立身份。
- 版本 `v1` 表示本步语义合同，不是数据冻结、不是已验收基准。
- 后三者（功能／筛选／细胞）保持**扩展类型**：可登记、可收缩，不晋升主任务。

## 2. 类型一览

| co_type_version | 中文 | 最小事实 | 允许缺项 | 主要挂接 |
|---|---|---|---|---|
| `CO.precise_edit_result.v1` | 精准编辑结果 | 构建、设计、背景、精确产物、观测/重复、标签合同 | 位点未知可做来源内任务；无类别计数则不换分母 | B2 及叠加轴 |
| `CO.fixed_edit_candidate_group.v1` | 固定编辑候选组 | 多条已测设计共享产物×构建×背景×EC；成员引用同一批 observation_id | 无组则保留 B2；重复 ≠ 候选 | B1 |
| `CO.product_purity.v1` | 产物/纯度 | 产物定义、分母、窗口、与编辑观测关系 | 标量纯度可单独存在；缺互斥类则不做完整分布 | B6 扩展 |
| `CO.offtarget.v1` | 脱靶 | 在靶设计、位点、检测方法、定量或检出 | 无阴性空间则不做全基因组特异性 | B6 扩展 |
| `CO.scheme_selection.v1` | 方案选择 | 允许产物、可变组件、联合设计、约束、预算、整体实测 | 未测建议无离线真值 | B7 扩展 |
| `CO.relative_insertion.v1` | 相对插入 | 插入序列、靶构建、相对分母、尺度版本 | 绝对效率保持缺失 | INS 扩展 |
| `CO.functional_recovery.v1` | 功能恢复 | 功能测定合同与供体背景 | **缺文件不编造** | FUNC 扩展 |
| `CO.screen_enrichment.v1` | 筛选 | 压力、时间、丰度分母 | Nutlin 未缓存则空 | SCREEN 扩展 |
| `CO.edited_cell_fraction.v1` | 细胞/植株比例 | 计数对象与阶段分母 | UtPE 未取则空 | CELL 扩展 |
| `CO.r0_native_replay.v1` | R0 | 作者材料、暴露状态、原生头 | 缺权重 ≠ 已复现 | R0 |

## 3. 与避免重复计量

B1 组**引用**基础精准编辑观测；B2 可引用**相同** `observation_id`；B6 若来自同一次测量，只增加产物关系，不增加独立实验。这些结果在统计上不会自动形成多份独立支持——记账留给后续步骤，身份在本步固定。

## 4. 硬限制如何进入类型（不是缺下载）

- Diverse 保守完整窗口：`CO.fixed_edit_candidate_group.v1` **无定义**（本步独立观察 `n_groups_ge2=0`）。不得靠放宽侧翼让该类型「变得有定义」。
- TP53 在 `(WT_sensor, CorrectEdit_sensor)` × A549 × D16 unfiltered 下，本步见到 ≥2 `peg_id` 组（独立观察，非已验收 N）。类型有定义 ≠ 来源已任务合格。
- MinsePIE percIns：只属于 `CO.relative_insertion.v1`，不能升级为 `CO.precise_edit_result.v1`。不同插入改变产物，不能全部进入固定编辑组。
- 启发式 74 nt ≠ DeepPrime WT74：TP53 对该模型 74 nt 产物保持缺项，不改 CO 的产物定义去迁就入口。
- FUNC／SCREEN／CELL：缺文件时类型仍登记，实例为扩展占位，**零发明观测**。

## 5. 不为套进 B1／B2 改变测量含义

插入相对丰度、纯度、功能、筛选、细胞比例各自有类型。不允许把 percIns 仿射变换后当作精准编辑结果，也不允许把筛选富集写入 B1／B2 真值。PE3 是背景；ngRNA 方案走 B7。

## 6. 与模型投影的关系（C 绑定）

FUNC／SCREEN／CELL 类型仍登记、实例为扩展占位。**模型侧不得为这些任务填默认真值。** 29 变体的 `task_spec_attachments` 均未挂 `S05.TS.FUNC.*`／`SCREEN.*`／`CELL.*`。

忽略字段（`ignored_by_model`）不改变本文件的最小事实。DeepPrime 不读 60 nt sensor ≠ 该 CO 不合格；兼容 74 nt `required_missing` 也不改 CO 产物定义。
