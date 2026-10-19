# S05 Agent B 草稿（模型侧投影 `P_m(CO)`）

日期：2026-09-23  
角色：PE Arena S05 模型侧投影代理（Agent B）  
**decision：提案 / 未验证。**

本目录只含**新建**文件。未改写任何已存在源文件。未读 v1.0。未实现 adapter。未跑正式查询当科学测试。未宣称原生已复现。未做 S06 资格表。未定正式模型母集（S08/S13）。未统一全特征矩阵。未 git commit。未复制权重、Feat8 全表、FASTQ。

科学对象名、`EC.*`、`S01.ST.*` 绑定 **S04 正式文件** 与 **S01 任务卡**。起草时 Agent A 的 S05 草稿目录不存在；本草案不发明与 S04 冲突的 construct。挂 `S01.ST.*` 仅为提案，不是任务已成立。

S03 keys-only ≠ 原生复现。个人克隆只读引用 = `personal_clone_inspected_not_frozen`。源事实充足但入口未接通 = **工程问题**（adapter 未实现），不是 S06 数据不合格。

## 交付

| 文件 | 内容 |
|---|---|
| `projection_contracts.yaml` | 29 变体 × 相关科学任务的 `P_m` 机读合同 |
| `投影合同.md` | 人读投影合同；家族可合并写表，四态落到变体 |
| `task_input_whitelist.md` | 预测前可编码 vs forbidden vs scoring_only，落地 S04 字段名 |
| `request_identity.md` | `request_id` 与观测／候选关系；输入等价类不删候选 |
| `legal_output_targets.md` | 合法输出目标草表 |
| `cross_task_observation_sharing.md` | 同一 `observation_id`；B1 与 B2 共享观测禁止当两份独立支持 |
| `TFM登记_S05.md` | 无新材料；U01–U12 unknown |
| `模型侧创新审计草案.md` | C1／C2；忽略 vs 缺必需分开；decision 仅提案／未验证 |
| `snapshots/` | 本步新建小索引；不复制源数据 |

## 四态（每个投影字段必须登记其一）

| 状态 | 含义 | 不是什么 |
|---|---|---|
| `encoded` | 进入序列、数值或原生特征 | 不是新增知识；编码等价不能删独立观测 |
| `routing_only` | 按合法元数据选原生资产／配置 | 不是新特征 |
| `ignored_by_model` | 模型不读取；科学身份保留 | **不是**缺必需 |
| `required_missing` | 此入口必需的事实缺失 | **不是**忽略 |

投影可以有损，不能要求从张量反推完整 CO。CO 可以包含模型不用的信息。
