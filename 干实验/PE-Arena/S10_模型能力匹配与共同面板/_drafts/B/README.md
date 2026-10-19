# S10 Agent B 草稿（模型能力匹配、U／R 规划、共同面板与原生覆盖）

日期：2026-09-30  
角色：PE Arena S10 模型侧起草代理（Agent B）  
**decision：提案 / 未验证。**

本目录只含**新建**文件。未改写任何已存在源文件。未读目录名含「v1.0」的旧版存档。未实现 adapter。未跑模型。未下载权重。未数值拟合。未 git commit。未复制 Feat8、FASTQ、`.xlsx`、`.pt`／`.pkl`／`.sav`。未把 S09 parquet 整包拷入。未导出全库序列。

书面合同优于架构图勾选。工程试跑 ≠ 正式母集。接口匹配 ≠ 科学兼容。键名对上 ≠ 原生复现。个人克隆不是冻结仓。静态匹配 ≠ 原生运行已通过。`S_m` 本步不取得。正式运行是 S11–S14。

`task_eligible` 不得 true。`accepted_benchmark` 为 false。`panel_id` 仍 **unassigned**。共同面板成员为空。`C_task` 与 `C_end` **未核定**（S 尚未运行），不填 0 或 100。k 仍 **[1, 3, 5]**。`δ` 为 **null**。多数阈值 **unset**。`fit_executed=false`。禁止 `batch_corrected: true`。

## 变体与资格（本步）

- 复用 S02 `model_registry.yaml` 的 **33** 个 `model_variant_id`（18 个 `model_family_id`），不另造族 ID。
- 静态输入状态复用 S06 `static_input_supervision.yaml`，不把静态可用升格为已参评。
- 每个变体 × 四个候选包（`BM.S09.cand.TP53.D16`、`BM.S09.cand.INS.MinsePIE`、`BM.S09.cand.Diverse.B1` 阻断、以及 S06 已登记但未物化的 `SRC.S06.ClinVar.Feat8`）× 包内任务，共 **198** 行 `scope=model` 资格。
- `eligibility_version=ELIG.S10.model.v0`。引用 S09 快照与 Feat8 哈希，**不覆盖** S09 `scope=data` 行。
- `in_S=false`，`s_status=not_yet_run`。`verified_unseen_count=0`（作者 Test／Fold 不自动产生 `verified_unseen`）。

| 集合 | 本步怎么标 |
|---|---|
| `in_U` | 能力内才为 true；不因缺权重或未实现 adapter 而否。能力未知（TFM／DP6／DP7／PrimeNet 重训目录）**单列 unknown，不删行**。 |
| `in_R` | 源事实、终点、组池、独立性就绪。**缺权重不缩小 R**。本步仅 3 行 true：DeepPrime GuideRNA／FT × ClinVar B2，MinsePIE × INS。 |
| `in_S` | 全部 false。 |

缺权重的主要原因是 **`asset_unavailable`**，没有改成 `intrinsic_capability_limit`。TP53×DeepPrime 的输入原因是 **`required_missing_wt74`**，不是 `data_missing`，且 DeepPrime 整族仍留在 U。Diverse B1 对有 B1 能力的变体是 **`endpoint_unidentifiable`（组数 0）**，不是工程缺口。ClinVar→PRIDICT2 是 **`exposure_disqualified`**，不得重划洗掉。MinsePIE 只挂 INS，仿射进 B2 禁止。

## 硬限制（本步不放开）

- Diverse 保守完整窗口 B1 组数为 0，指标无定义，不得用桥接凑组。
- MinsePIE ≠ B1／B2。ClinVar ≠ PRIDICT2 新监督或共同未见。
- 启发式 74 nt ≠ WT74；禁止 hg38 补侧翼。60 nt sensor 是 `ignored_by_model`，不是 74 nt 已恢复。
- PBS=13。HAP1 ≠ 原代 T。两种零分列。Feat8／D16／Diverse 禁止共同 MAE。
- 公共 Tm 不得替换 DeepPrime 原生 Tm。校准修不了分母。
- 生成器与打分器分开。外层生成限制不得直接判成底层打分器能力外。
- B3–B5 不要求同名 API。没有细胞输入仍可做未条件化跨细胞外推，不得伪称已按该背景建模。
- 排序分数只进排序／选择；无校准不得直接当绝对率。比例估计才进匹配的 B2。不同分母不互换。
- 纯度 `E/(E+I)` 只在同一分母、类别互斥且定义匹配时**登记公式**；分母为零则 `abstain`，`reason_code=derived_target_undefined`，不冒充原生弃权。本步不假装已输出这对头。
- 主分析默认必需预测完整。失败不填零效率。本步不生成真实预测行。
- `decision` 只能 **提案** 或 **未验证**。

## 交付

| 文件 | 内容 |
|---|---|
| `capability_paths.yaml` | 逐变体原生头 → `output_target`／单位 → 终点合同 → 科学任务／主指标 |
| `输出头到指标.md` | 同上的可读表 |
| `model_eligibility.yaml` | `scope=model` 资格；`ELIG.S10.model.v0` |
| `model_eligibility.parquet` | 同上的序列无关压缩表（无全库序列） |
| `planned_prediction_keys.yaml` | 预期键模板；行数 0 |
| `task_access_plan.yaml` | 每项任务需要哪些候选／头、失败政策、何时算完整完成 |
| `native_coverage.md` | 各族合法范围另报；共同面板为空 |
| `information_ledger.yaml` | 静态预期 `encoded`／`routing_only`／`ignored_by_model`／`required_missing` |
| `TFM登记_S10.md` | ordinary unpublished；U01–U12 仍 unknown |
| `模型侧创新审计草案.md` | C2；decision 仅提案／未验证 |
| `snapshots/` | 本步小摘要；不复制源数据 |
| `build_s10_draft_b.py` | 生成器；不是模型运行 |

YAML 均经 `.venv` 的 `yaml.safe_load` 解析。

## 本步明确不做

不实现 adapter，不装载权重，不原生运行，不拟合 `b`，不物化共同面板成员，不计算 `C_task`／`C_end`，不生成 `predictions.parquet` 真值行，不把静态可用写成已参评，不把工程试跑写成正式母集。
