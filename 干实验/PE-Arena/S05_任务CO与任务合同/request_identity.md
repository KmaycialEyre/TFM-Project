# 请求身份与观测／候选关系（S05 正式交付）

- 日期：2026-09-23。Agent C 整合。`request_id`、输入等价类、已有候选 vs 生成 **听 B**。`observation_id`／`construct_id`／组键 **听 A**。
- 草稿：`_drafts/B/request_identity.md`。样例：`_drafts/B/snapshots/request_identity_examples.tsv`（路径引用）。
- decision：**提案 / 未验证**。本步**不生成**正式实例主键，只定关系。
- `benchmark_id=BM.S05.draft`（占位，freeze=S08）；`panel_id=unassigned`（freeze=S10）。B 原写「本步未冻」：正式用占位 ≠ 已冻结。
- 输入等价类只解释分辨力，**不按张量去重删候选**。

**C 绑定：** 换任务换 `request_id`，不换 `observation_id`。B1 与 B2 可对同一 `obs.TP53.D16.R1.unfiltered.peg_2` 发出不同请求。Diverse 保守窗 B1 无定义 ≠ 缺 `request_id` 规则。

身份以科学请求为准。`candidate_id`／`decision_unit_id` 听 S04 第三层定义；组键组成听 A。`construct_id`／`observation_id` 听 A。`task_id` 本步可草案。

未定正式模型母集。未做 S06 资格。输入等价类只解释分辨力，**不按张量去重删候选**。

---

## 1. 五层身份（不得压成一行号）

| 层 | 标识 | 本步状态 | 一条记录是什么 | 权威 |
|---|---|---|---|---|
| 科学问题 | `scientific_task_id` | 沿用 `S01.ST.*` 提案 | 问什么科学问题 | S01 任务卡；听 A |
| 数据／协议资产 | `benchmark_id` / `version` | **占位 `BM.S05.draft`**（freeze=S08） | 哪一份来源视图＋测量合同＋协议快照 | S08 才钉 |
| 任务实例 | `task_id` | **草案** | 科学任务 × 基准 × 分布 × 信息预算 × 赛道 × 面板 | 第三层；B1–B7／R0 只是索引 |
| 预测请求 | `request_id` | 草案规则 | 确定的预测输入＋合法信息配置 | 本文件 |
| 观测／候选 | `observation_id` / `candidate_id` | 沿用 S04 | 一次测量；决策组内一条完整设计 | A / B 第三层 |

T01–T15 不是 `task_id`。可行性审计研究族不是全领域。

---

## 2. `request_id` 必须钉住的配置

一次 `request_id` 表示：**在冻结的合法信息配置下，对一个确定科学对象发出一次模型预测／选择／生成。**

草案组成（本步不哈希、不物化）：

1. `scientific_task_id`（提案挂接，不是资格）；
2. `model_variant_id`（S02／S04 的 29 变体之一；工程试跑 ≠ 母集）；
3. `candidate_id` 或生成作业键（已有候选评分必须指向原设计；生成器另出一条 ≠ 原请求）；
4. 输入视图：读哪一窗／哪一方向／哪一链（如 `F.P2.wide_initial_target` vs `F.P2.wide_initial_train`；DeepPrime 74 nt vs TP53 60 nt sensor）；
5. 信息配置：检查点／decoder 头、`run_ids`、mean/std 文件名、支持集摘要、表观轨道版本；
6. 原生资产锁：S03 `acquisition_status` 与完整方法角色（keys-only ≠ 复现）。

**改变上述任一项 = 新 `request_id`。** 同一请求可以对应多个观测／重复、多个任务引用、多个输出头。

草案键写法（非正式）：

```text
REQ.draft.{scientific_task_id}.{model_variant_id}.{input_view}.{info_config}.{candidate_or_job}
```

例：`REQ.draft.S01.ST.B2.DeepPrime.GuideRNA_existing.view74.ckpt_base.des.SF.TP53.GOULD2024.peg_2`  
在 TP53 上该请求的 74 nt 为 `required_missing`，请求仍保留身份，输出为缺输入，不填 hg38 侧翼。

---

## 3. 同一 `request_id` 可挂多条观测

| 共享什么 | 必须分列什么 | 真实行（S04 代表行，非已验收 N） |
|---|---|---|
| 设计＋合法输入＋信息配置 | D16 R1／R2／R3 三次 `observation_id` | `peg_2` 的 counts 是三次观测，不是三个候选 |
| 同上 | unfiltered vs backsub 两个 `observation_id`（`requant_copy`） | 同一测量的处理版本，不是新湿实验 |
| 已有候选 `candidate_id` | 生成器枚举出的新 PBS／RTT | 新设计；**不算原请求成功** |
| 决策组 | Easy-Prime rawX 四组件行 | 四行是四组件，不是四个候选 |

评分器不按重复行数增加 `candidate_id`。`construct_id` 不含 B1 可变 PBS／RTT。

---

## 4. 输入等价类：投影相同仍保留各自身份

模型输入等价类 = 「在该变体、该上下文、该支持状态下，`P_m(CO)` 张量相同」。

**允许：** 解释「模型无法分辨这两条候选／观测」。  
**禁止：** 按张量去重删 `candidate_id`、缩小决策组、抬高覆盖、把两条观测合成一次独立支持。

S04 已登记约束：Feat8 Small 例 `No_test=1506` 与 `No_train=11` 可共享 WT74／几何而 y 不同 → 相同张量、相同分数，评价仍保留两条身份。编码等价不是新增知识，也不是删除独立观测的理由。

等价类键还必须固定：

- `model_variant_id` 与检查点／集成成员；
- `input_view`（物理窗 vs 训练窗不得因「张量碰巧可对齐」合并）；
- 支持状态（空支持 vs B4 预算内支持是不同请求）；
- 不得用行号、文件序、Train/Test 列当破并列键。

---

## 5. 已有候选评分 vs 生成

已有候选评分的 `request_id` **必须**绑定原请求的 spacer、PBS、RTT、scaffold、共编辑及任务规定的 ngRNA。缺角色则该请求 `missing_input`／`unsupported_input`，不得填距离 0 或静默换成生成器输出。

| 入口 | 原请求成功？ |
|---|---|
| `*.existing` / `PREDICT` / `deeppridict` / `PE2_score` 对已测 `candidate_id` 打分 | 仅当组件完整且未改产物 |
| `*.generate` / `DESIGN_PE` / `pegRNA_design_generate` / `rule_generate` 另出可实现同一编辑的设计 | **否**；新 `candidate_id`，走 B7 |
| PE3 联合 guide | 整体候选；两条 guide 分数相乘 ≠ 联合效率 |
| 允许改组件的 B7 | 与 B1 分 `scientific_task_id`，不得共用「原请求成功」键 |

---

## 6. 与跨任务共享的接口

多个 `task_id` 可以引用同一 `observation_id`（见 `cross_task_observation_sharing.md`）。  
此时：

- `request_id` 可以不同（不同科学问题或不同信息配置）；
- `observation_id` 必须相同；
- 统计上不得当成两份独立实验支持。

B1 选择组引用其基础编辑观测；B2 可对同一观测做结果预测。Diverse 保守完整窗口 **B1 无定义**（`BLK.DIVERSE.B1.FULLWIN`），不等于缺 `request_id` 规则。

---

## 7. 本步不生成的东西

- 冻结后的正式 `benchmark_id/version`（本步仅占位 `BM.S05.draft`）；
- 实例级 `task_id` 清单；
- 物化 `request_id` 哈希表或七表；
- 按张量去重后的「唯一输入」评测集。

样例键见 `snapshots/request_identity_examples.tsv`。
