# 跨任务观测共享（模型侧，S05 Agent B 草稿）

日期：2026-09-23。  
**decision：提案 / 未验证。**  
科学 CO 视图听第一层／Agent A；本文件只规定模型侧如何**保持同一 `observation_id`**，以及评分时禁止把共享观测计成多份独立支持。

同一观测被两个任务使用时保持同一个 `observation_id`。更换任务或计算特征不创建新实验。重新定量产生新的标签版本，并连接共同的测量身份。

---

## 1. 共享规则

| 规则 | 模型侧做法 |
|---|---|
| 一个来源服务多个任务 | 各任务各自 `request_id`；共享 `observation_id`／`design_id`／`construct_id` |
| 一个任务容纳多个来源 | 分层，不按名称并池；ClinVar 复用边不得当新独立来源 |
| B1 排序组引用基础编辑观测 | 组内每条候选指向已有 `observation_id`；不复制身份 |
| B2 引用相同观测作结果预测 | 同一 `observation_id`；与 B1 **禁止**当两份独立支持 |
| B3／B4／B5 是轴／预算 | 底层观测身份不变；改变的是分布或可见信息，不是新实验 |
| B6 纯度／产物可能来自同一次测序 | 共享 `measurement_id`；分母合同分列，仍同一测量事件 |
| 生成器未测提案 | 无 `observation_id`；不得用模型分冒充真值 |

---

## 2. B1 与 B2 共享观测（硬限制）

第一层指南：B1 排序组引用其基础编辑观测；B2 可引用相同观测作结果预测。

**模型侧合同：**

1. 对同一 `observation_id`，B1 的 `request_id` 与 B2 的 `request_id` 因 `scientific_task_id` 不同而不同。
2. 投影 `P_m` 可以相同（同一变体、同一窗、同一候选）。
3. 评价账本必须登记 `shared_observation_edge`：`B1 —obs→ B2`。
4. 不得把「B1 上选对 + B2 上 MAE 低」写成两个独立来源的互相印证。
5. 暴露：同一观测不允许在一处作为某任务最终 Q、另一处又参与开发学习（S08 冻结；本步只预登记依赖）。

Diverse 保守完整 WT／产物窗口：`n_groups_ge2=0` → **该窗 B1 无定义**（`BLK.DIVERSE.B1.FULLWIN`）。此时不存在「B1+B2 双计」问题，因为 B1 选择指标无定义；若将来证明侧翼可忽略才可能定义 B1，仍须共用原 `observation_id`。

MinsePIE `percIns` 只挂 `S01.ST.INS`，**不得**与 B2 共享后改名为绝对效率（`BLK.MINSEPIE.B2`）。

---

## 3. 真实行样例（身份引用，非已验收 N）

| 观测 | 可被哪些任务视图引用 | 禁止的双计 |
|---|---|---|
| TP53 D16 R1 `peg_2` counts（`EC.TP53.D16.unfiltered_counts.v0`） | 若 S06 批准：B2 单设计预测；若形成合格组：B1 组内一条候选 | 三重复当三个候选；backsub 当新实验；已核回方向写成任务已成立 |
| 同一 D16 `peg_0` 零对齐 | 设计行保留；B2 真值阻断（`BLK.TP53.ZERO`） | 当 `measured_zero`；与 Feat8 0（`AMB.DP.ZERO`）合并 |
| Diverse barcode `CGGTGCAT` 的 HEK 标签 | 单候选 B2（若终点识别）；**非**保守窗 B1 | 按 `Name` 与另一 barcode 并组；物理窗与训练窗当两次独立观测 |
| sheet 7 同行 reporter vs 内源 | B5 分层／配对；两套 `observation_id`（背景／位置不同） | 六个数字当六个候选；预测列填测量 |
| MinsePIE Gly4 `percIns` | 仅 INS；可选 B7（不同插入产物） | 与 D16／Feat8 共同 MAE；仿射后进 B2 池 |
| Feat8 Test 列一行 | 仅 R0 工程身份（`engineering_identity_only`） | 独立科学测试；PRIDICT2 共同未见（`BLK.CLINVAR.JOINT_UNSEEN`） |

---

## 4. 模型投影不得制造第二份观测

| 错误操作 | 为何会造假独立支持 | 正确做法 |
|---|---|---|
| 为每个任务复制一行特征 | 行数变多，身份分裂 | 任务视图引用，不复制 `observation_id` |
| 按张量去重后再分任务计分 | 删掉独立候选，或把不同 y 合成一次 | 等价类只解释分辨力 |
| 百分位／z-score／名次当分母 | 看起来像新终点 | `display_only_derived`；共享原观测 |
| 用 PRIDICT2 分数 × ePRIDICT 分数当「原生联合模型」 | 伪造新方法与新观测 | 分变体；乘积不是原生 |
| 位置缺失时借轨道制造候选差异 | 虚构观测 | `required_missing`／`missing_input` |

---

## 5. 本步未做

- 不物化跨任务暴露图实例；
- 不裁定哪些观测最终进入 B1 组（S06／S09）；
- 不把共享关系写成已经完成独立验证。
