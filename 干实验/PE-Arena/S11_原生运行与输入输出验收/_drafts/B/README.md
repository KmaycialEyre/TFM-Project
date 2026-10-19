# S11 Agent B 草稿（预测合同、运行状态机与薄验收器）

日期：2026-10-04  
角色：PE Arena S11 模型侧起草代理（Agent B）  
**decision：提案 / 未验证。**

本目录只含**新建**文件。未改写任何已存在源文件。未读目录名含「v1.0」的旧版存档。未实现真实 adapter。未跑真实模型。未下载权重。未从个人克隆拷权重。未复制 Feat8、FASTQ、`.xlsx`、`.pt`／`.pkl`／`.sav`／`.pth`。未数值拟合校准参数 `b`。未 git commit。未写 S11 目录根级正式文件。未写 `_drafts/A/`。

书面合同优于架构图勾选。工程试跑 ≠ 正式母集。接口匹配 ≠ 科学兼容。键名对上 ≠ 原生复现。个人克隆不是冻结仓。本步不宣称原生已复现、模型可比较、主分析已开放。

`task_eligible` 不得 true。`C_task` 与 `C_end` **未核定**，不填 0 或 100。S 仍未取得。`fit_executed=false`。禁止 `batch_corrected: true`。公共 Tm 不替换原生 Tm。`decision` 只能 **提案** 或 **未验证**。

PE Arena 内没有冻结权重，因此**没有** `status=ok` 且 `score` 非空的真实模型行。缺权重记 asset 级失败或 missing，`score` 留空，失败键仍留在表里。合成例子只证明工程性质，不代表任何模型。

族 ID 复用 S02 `model_registry.yaml`（18 个 `model_family_id`，33 个 `model_variant_id`），不另造。

## 硬限制（本步不放开）

- 失败行 `score` 为空，不是 0。NaN／Inf 是失败。
- 禁止用成功行 inner join 当任务全集。禁止按行号回接真值。空模型键不互配。乱序不改 `request_id`。
- 把效率列塞进输入会被拒绝。
- 缺权重不得写成能力外。TP53×DeepPrime 的 74 nt 写 `missing_input` + `required_missing_wt74`，不是 data 被删掉，也不是把整个 DeepPrime 划出 U。
- 单例拒绝不是批量覆盖。
- MinsePIE 不要写成已产出绝对效率。
- TFM 无专属通道，U01–U12 仍 unknown，不因缺席退出分母。
- `N_g<k` 为不适用，禁止 `min(k,N_g)`。
- 校准公式只登记，不拟合。严格单调不提高组内排序。校准修不了分母。正式区间与上下文是 S14／S15。
- 有限越界原生回归值若将来真的跑出来须保留并担误差；本步不编造。

## 交付

| 文件 | 内容 |
|---|---|
| `prediction_contract.yaml` | 最小键、四类 `output_kind`、字段与连接政策 |
| `预测合同.md` | S11.1–S11.6 可读合同 |
| `run_status_policy.yaml` | 六类状态与 reason_code |
| `scripts/validate_prediction_contract.py` | 合成小表薄验收器 |
| `attempted_runs.yaml` | 18 族尝试行 + DeepPrime×TP53 另记 |
| `calibration_not_fit.md` | `sigmoid(logit(p*)+b)` 只登记 |
| `TFM登记_S11.md` | ordinary unpublished；U01–U12 仍 unknown |
| `模型侧创新审计草案.md` | C2；decision 仅提案／未验证 |
| `snapshots/` | 本步说明；无权重、无真实预测行 |

YAML 均经 `.venv` 的 `yaml.safe_load` 解析。

## 验收脚本

命令：

```text
/Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python \
  "/Users/kmaycial/Downloads/agent/TFM Project/PE arena/S11_原生运行与输入输出验收/_drafts/B/scripts/validate_prediction_contract.py"
```

结果（2026-10-04，上述命令，exit 0）：**全部通过。**

- 失败行 `score` 为空不是 0；NaN／Inf 为失败。
- 缺少预期键时 left join 保留全部键，inner join 成功子集被拒绝。
- 乱序不改 `request_id`；空模型键不互配；效率列塞进输入被拒绝。
- 人工例：k=2 选中 5 与 20 → 最佳所选 20，后悔 20，随机期望 27.5，相对随机 −7.5（只验证指标函数，不是模型分数）。
- `N_g<k` 为不适用，禁止 `min(k,N_g)`。
- `attempted_runs`：`ok_nonempty_score_in_attempted_runs: 0`。18 族均非 `ok`，`score` 空；DeepPrime×TP53 为 `missing_input` + `required_missing_wt74`。
- 合成 `ok` 行仅 `SYNTH.engineering_only`，不是 S02 模型。

## 本步明确不做

不装载权重，不原生运行，不拟合 `b`，不跑区间／上下文，不物化正式 `predictions.parquet`，不把合成 PASS 写成科学排行榜，不把静态可用写成已参评。
