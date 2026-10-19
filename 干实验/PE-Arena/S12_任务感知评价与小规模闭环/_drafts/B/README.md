# S12 Agent B 草稿（任务感知评价：指标核对与合成缺失组）

日期：2026-10-05  
角色：PE Arena S12 评价侧起草代理（Agent B）  
**decision：提案 / 未验证。**

本目录只含**新建**文件。未改写任何已存在源文件。未写 S12 目录根级正式文件。未写 `_drafts/A/`。未读目录名含「v1.0」的旧版存档。未实现真实 adapter。未跑真实模型。未下载或复制权重。未复制 Feat8。未数值拟合。未 git commit。未生成科学排行榜。未编造真实模型分数。

书面合同优于架构图勾选。工程试跑 ≠ 正式母集。接口匹配 ≠ 科学兼容。键名对上 ≠ 原生复现。人工例 ≠ 模型表现。小闭环（本步甚至尚未贯通真实开发包）≠ 完整 benchmark 已运行。

`task_eligible` 不得 true。`C_task` 与 `C_end` 对真实模型 **未核定**，不填 0 或 100。S 仍未取得。`fit_executed=false`。k 仍为 `[1, 3, 5]`。`δ` 为 null。多数阈值 unset。禁止用测试集百分位当成功阈值。不同终点的 MAE 不直接平均。`decision` 只能 **提案** 或 **未验证**。

不宣称模型可比较、主分析已开放、原生已复现。本步没有给 TFM 打分。

## 硬限制（本步不放开）

- 主指标回答固定已测池上的选优动作：`gain_over_random_at_k`。
- `N_g < k` 为不适用，禁止 `min(k, N_g)`。`k = N_g` 不得当方法有效证据。
- 失败与不可定义仍留在账：`incomplete`／`undefined`／`not_applicable`／`invalid_contract`；失败分数不是 0；候选池不缩小。
- 指标五态不覆盖运行六态。
- MinsePIE 相对插入、纯度、事件概率不能当绝对编辑率去算 MAE。
- 位点等权 MAE 与行平均、平均组 RMSE 与汇合开方，必须分开命名。
- 合成例子只证明工程性质，不代表任何模型。

## 交付

| 文件 | 内容 |
|---|---|
| `scripts/score_references.py` | 十条人工断言 + 合成缺失组；写出 YAML |
| `reference_results.yaml` | 脚本写出的断言结果 |
| `metric_executor.md` | 冻结公式如何落地；哪些只是工程验证 |
| `TFM登记_S12.md` | ordinary unpublished；U01–U12 仍 unknown；未打分 |
| `模型侧创新审计草案.md` | C2；decision 仅提案／未验证 |
| `snapshots/` | 本步说明；无权重、无真实预测行 |

## 验收脚本

命令：

```text
/Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python \
  "/Users/kmaycial/Downloads/agent/TFM Project/PE arena/S12_任务感知评价与小规模闭环/_drafts/B/scripts/score_references.py"
```

YAML 用 `yaml.safe_load` 回读。要求 exit 0。

### 脚本通过记录

结果（2026-10-05，上述命令，exit 0）：**全部通过。** 数字如下，均来自脚本，不是模型分数。

1. **人工例 y=2、5、20、40 百分点，k=2，选中 5 与 20。** 最佳所选 **20**，后悔 **20**，随机期望 **27.5**（组合闭式与六种穷举一致：最佳为 5、20、40、20、40、40），相对随机 **−7.5**。
2. **常数分数。** top-k 期望 = 随机期望 **27.5**，四种行序相同。非法的行号破并列会随行序变成不同最佳值。Spearman：`undefined`，`value` 为 null，**不是 0**。
3. **y=0 与 100 全并列，k=1，τ=75%。** 期望成功率 **50%**。对期望最高值 50 再取阈值会得到 0；本步不走这条错路。τ 来自书面场景例，不是测试集百分位。
4. **严格单调变换（exp）且无新增并列。** 选择不变。MAE 内部用 fraction，展示 ×100 为百分点；2／5／20／40 对 0／10／20／30 的展示 MAE = **4.25** 百分点。漏乘 100 会得到 0.0425，已被拒绝当作展示单位。
5. **边界。** N=2、k=3 → `not_applicable`，未用 `min(k,N)`。k=N=3 → 增益 0、后悔 0，标记不得当有效证据。全零标签：选择增量 **0**；Spearman／NDCG 为 `undefined`。
6. **删一条预测、丢失必需头、或重复主键。** 三者都是 `incomplete`；N_g 仍为 4；池不缩小；主指标不是 0；不产生排名。
7. **两位点，候选 100 与 1，误差恒 0 与 50 百分点。** `locus_equal_weight_MAE` = **25**；`row_equal_weight_MAE` = **50/101** ≈ 0.4950495。两名不混用。
8. **一组 RMSE=0，另一组 RMSE=50，组等权。** `mean_group_RMSE` = **25**；`pooled_equal_group_weight_RMSE` = **50/√2 ≈ 35.355339**。后者不叫平均组 RMSE。
9. **MinsePIE 相对插入、纯度、事件概率当绝对编辑率 MAE。** 三例均为 `invalid_contract`，`value` 为 null。跨终点平均 MAE 同样拒绝。
10. **指标状态** 只用 `ok`／`undefined`／`not_applicable`／`incomplete`／`invalid_contract`。运行六态仍是 `ok`／`unsupported_input`／`missing_input`／`runtime_error`／`timeout`／`abstain`。分字段，不覆盖。

### 合成缺失小组（工程性质，不是模型）

三个候选有真值；预测全部 `missing_input`，`score` 空。

- 主指标 `gain_over_random_at_k` 的 `metric_status` = **incomplete**（k=1 与 k=N=3 皆如此）
- `value` = null（不是 0；即使 k=N 也不得记成观测最优）
- `N_g` = 3，`pool_ids` 仍为三名，`pool_shrunk` = false
- `ranking_produced` = false
- 预测行运行态仍为 `missing_input`
- k=5 因 N_g<k 为 `not_applicable`，池仍不缩小
- 空字符串 score 同样 `incomplete`
- 身份是 `SYNTH.engineering.missing_input.g1`，不是 Agent A 的 TP53 真实组，也不是任何模型分数

## 本步明确不做

不装载权重，不原生运行，不拟合 `b`，不物化正式预测长表，不贯通真实开发闭环，不计算真实 `C_task`／`C_end`，不把合成 PASS 写成科学排行榜，不把静态可用写成已参评，不给 TFM 打分。不读、不写 `_drafts/A/`，不对 Agent A 的 TP53 真实组算出选优收益或 MAE。
