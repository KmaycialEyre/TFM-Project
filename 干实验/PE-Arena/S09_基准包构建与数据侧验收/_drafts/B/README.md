# S09 Agent B 草稿（模型与评价侧：交接权限、schema、空键、标签账、可见范围）

日期：2026-09-29  
角色：PE Arena S09 模型与评价侧起草代理（Agent B）  
**decision：提案 / 未验证。**

本目录只含**新建**文件。未改写任何已存在源文件。未读目录名含「v1.0」的旧版存档。未实现 adapter。未跑模型。未拟合。未物化 TP53／MinsePIE 全库（Agent A）。未把真实源表整库导进草稿。未 git commit。未复制 Feat8、FASTQ、`.pt`／`.pkl`／`.sav`。未下载 SRA。

书面合同优于架构图勾选。工程试跑 ≠ 正式母集。接口匹配 ≠ 科学兼容。个人克隆不是冻结仓。合成固件 ≠ 真实模型表现，≠ 已验收基准，≠ 本步正式评分。

`task_eligible` 不得 true。`panel_id` 仍 **unassigned**。本步不生成共同面板成员。不按某模型成功预测集缩减基准本体。不宣称任务合格已验收、模型可比较、原生已复现、主分析已开放。

## 固件脚本结果：**通过**

命令：

```text
/Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python \
  fixtures/run_s09_handoff_checks.py
```

`FIRMWARE_PASSED=true`。YAML 均经 `yaml.safe_load` 解析。

| 检查 | 结果 |
|---|---|
| 空键主动拒绝（pandas 空字符串会互配；`validate=` 不能替代） | 通过 |
| `model_inputs` 出现效率列或结果路径 | 拒绝 |
| `scope=model` 缺 `model_variant_id` | 拒绝；本步亦禁止任何 `scope=model` 行 |
| 失败预测填成零效率 | 拒绝；合法失败行 `score` 为空 |
| 指标人工例 | 通过（只验证指标） |
| `N_g<k` | `not_applicable`；禁止 `min(k,N_g)` |
| 推理端挂载 `sealed_truth` | 拒绝 |

### 指标人工例（只验证指标，不代表任何模型，不是本步正式评分）

候选效率 **2、5、20、40**；**k=2** 选中 **5** 与 **20**。

| 量 | 值 |
|---|---|
| 最佳所选 | **20** |
| 观测后悔 | **20** 个百分点 |
| 随机期望最佳 | **27.5** |
| 相对随机收益 | **−7.5** |

`N_g=2, k=3` → **不适用**，不得改成 `min(3,2)=2` 再评分。

k 仍为 **[1, 3, 5]**。`δ` 为 **null**。多数阈值 **unset**。本步不评正式模型。

## 责任分开（本步强制）

| 操作 | 本目录是否裁定 |
|---|---|
| 七表 schema、基数、`model_inputs` 禁列、scope 规则 | 是（规则；不物化真实库） |
| 推理／评分／训练可见范围与挂载隔离 | 是 |
| 空键拦截；pandas `merge(validate=)` 不能替代科学身份 | 是（固件证明） |
| `request_mapping`／`input_validation` 工程记录 schema | 是；**不填真实模型调用** |
| 标签使用账（获取一次、用途分列、Q 不进训练） | 是；`fit_executed=false` |
| 来源信息仍缺失 ∥ 执行器尚未接通 | 分列；不计算 `C_task`／`C_end` |
| 真实七表／TP53／MinsePIE 全库 | **否**（Agent A） |
| 共同面板、`scope=model`、正式评分 | **否**（S10 及以后） |

## 硬限制（本步不放开）

- Diverse 保守完整窗口 B1 组数为 0，指标无定义，不得用桥接凑组。
- MinsePIE ≠ B1／B2。ClinVar ≠ PRIDICT2 新监督。
- 启发式 74 nt ≠ WT74；禁止 hg38 补侧翼。
- PBS=13；HAP1 ≠ 原代 T。
- 两种零分列。Feat8／D16／Diverse 禁止共同 MAE。
- 公共 Tm 不得替换 DeepPrime 原生 Tm。校准修不了分母。
- 禁止 `batch_corrected: true`。`fit_executed` 全部 **false**。
- 缺权重不得变成能力外。adapter 未写 ≠ 数据不合格。
- 零分母：不适用。未知分母：未核定。不填 0 或 100%。
- `U` 不以平台已实现或权重已取得定义。
- `decision` 只能 **提案** 或 **未验证**。
- 模型族 ID 复用 S02，不另造。

## 模型族（复用 S02，不另造）

`DeepPrime`／`PRIDICT`／`PRIDICT2`／`DeepPE`／`OptiPrime`／`MinsePIE`／`OPED`／`EasyPrime`／`PrimeNet`／`ePRIDICT`／`PrimeDesign`／`SimpleFixedReference`／`TFM`／`DeepPrime6`／`DeepPrime7`／`NYGenomePrimeEdit`／`PrimeVar`／`PRIMEDel`。

## 交付

| 文件 | 内容 |
|---|---|
| `seven_table_schema.yaml` | 七表必需列、粒度、1:1／1:n／n:1／n:n、`model_inputs` 禁列；`scope=data` 无模型 ID 为正常粒度；`scope=model` 必须非空 `model_variant_id` 且本步禁止产生 |
| `权限与可见范围.md` | 推理只看无标签请求与合法支持；评分持有 `sealed_truth`；训练只看获准投影；执行进程不得挂载含 truth 的整目录 |
| `request_mapping_schema.yaml` | 第二层工程记录，不是主数据表；本步不填真实调用 |
| `input_validation_schema.yaml` | 同上 |
| `label_usage_rules.yaml` | 获取一次计一次实验量；用途分列；最终查询不进训练；目标拟合变换不得藏在确定性清洗名下 |
| `fixtures/` | 合成 CSV／Parquet + `run_s09_handoff_checks.py` |
| `接通与缺口.md` | 来源信息仍缺失 ∥ 执行器尚未接通 |
| `TFM登记_S09.md` | 承接 S08；ordinary unpublished；公开 public_unavailable；研究内 unknown；U01–U12 仍 unknown |
| `模型侧创新审计草案.md` | C2；decision 仅提案／未验证 |
| `snapshots/` | 本步新建小索引；不复制源数据 |

## 本步明确不做

不物化真实基准包，不计算 `C_task`／`C_end`，不选模，不跑正式查询，不拟合 `b`，不把静态可用升格为已参评，不把固件通过写成任务合格已验收。
