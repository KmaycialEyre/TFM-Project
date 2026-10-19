# snapshots（只读路径，不拷贝大文件）

日期：**2026-10-05**。Agent A。本目录不复制指南、S01–S11 正式包、可行性审计大表、Feat8、FASTQ、xlsx、`.pt/.pkl/.sav/.pth`、S09 parquet 整包、个人克隆权重。未下载。未打开目录名含「v1.0」的旧版存档。

就地 `pandas.read_parquet` 核回；禁止把下列 parquet 整包拷进本 S12 草稿。组内数字必须能从 S09 parquet 复算，禁止口头抄写后改数。

`python = /Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python`

## 数据快照（只读核回）

路径均相对于 `PE arena/`。

| snapshot_id | 只读目录 | 本步用法 |
|---|---|---|
| `BM.S09.cand.TP53.D16/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.TP53.D16/v0/` | `task_manifest`：决策组、\(N_g\)、B1∩B2、重复；`sealed_truth`：peg_2 计数与零对齐；`model_inputs`：无 `corr_perc`、WT74 `required_missing`；`eligibility`：B1 需确定性恢复／B2 可直接纳入≠已验收；`split_manifest` 按 `observation_id` 连接。backsub 兄弟组只作「不进本池」对照。 |

本步实际选组：`du.TP53.6fe4c6a6e78512a0.ctx.A549.D16.no_nutlin.unfiltered`。锚观测 `obs.TP53.D16.R1.unfiltered.peg_2`。

S09 包内 `scope=data` 行不覆盖、不写回。Feat8 未打开、未拷贝。MinsePIE／Diverse 包本小面板不纳入。

## 书面合同（只读）

- `技术路线与执行步骤.md` S12（S13 只作边界：本步不封存、不锁定双赛道）
- `第一层数据与特征工程执行指南.md` S12
- `第三层多维评测执行指南.md` S12（指标状态词表；人工算例只验证工程，不是本组成绩）
- `S11_原生运行与输入输出验收/prediction_contract.yaml` 与 `预测合同.md`：失败 `score` 为空，不是 0；指标状态不得覆盖六类运行状态
- `S10_模型能力匹配与共同面板/group_size_audit.md`：该观测所在组先前线索 \(N_g=9\)；本步对 S09 parquet **重新计数**，不把 S10 普查 3850 写成已验收 N
- `S08_冻结划分暴露预算指标与审计分母/metric_spec.yaml`：k=[1,3,5]；\(N_g<k\) 不适用；禁止 `min(k,N_g)`

## 复算入口（不落盘结果表）

```text
task_manifest / sealed_truth / model_inputs
  filter decision_unit_id == du.TP53.6fe4c6a6e78512a0.ctx.A549.D16.no_nutlin.unfiltered
N_g = nunique(candidate_id)                 # 9
n_obs = nunique(observation_id)             # 27
n_req = nunique(request_id)                 # 10
peg_2 R1: aligned=1431, correct=23
corr_perc = 100 * correct / aligned         # 1.607267645003494
model_inputs: no corr_perc column; wt74 empty
```

本 `snapshots/` 目录除本 README 外无数据文件。
