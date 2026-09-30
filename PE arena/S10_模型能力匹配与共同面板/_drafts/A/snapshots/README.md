# snapshots（只读路径，不拷贝大文件）

本目录不复制指南、S01–S09 正式包、可行性审计大表、Feat8、FASTQ、xlsx、`.pt/.pkl/.sav`、S09 parquet 整包。未下载 SRA。未打开目录名含「v1.0」的旧版存档。

日期：**2026-09-30**。Agent A。`protocol_id=PROT.S08.draft`。`eligibility_version=ELIG.S10.model.v0`。

## 数据快照（只读核回）

路径均相对于 `PE arena/`。就地 `pandas.read_parquet` 计数；禁止把下列 parquet 整包拷进本 S10 草稿。

| snapshot_id | 只读目录 | 本步用法 |
|---|---|---|
| `BM.S09.cand.TP53.D16/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.TP53.D16/v0/` | B1 `task_manifest` 按 `decision_unit_id` 计 `N_g`；`model_inputs` 核 `required_missing`；`sealed_truth` 核 aligned／`in_design`／455 |
| `BM.S09.cand.INS.MinsePIE/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.INS.MinsePIE/v0/` | results 40436 与 screendata 27362 分视图计数；禁止相加 |
| `BM.S09.cand.Diverse.B1/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.Diverse.B1/v0/` | 阻断包：`n_groups_ge2=0`；未重解析 xlsx |

S09 包内 `scope=data` 行**不覆盖、不写回**。本步资格若存在，只写在 `S10_.../_drafts/A/`，`scope` 可为 `model`，并引用上表 snapshot_id。

## 书面合同（只读，不整文复制）

- `技术路线与执行步骤.md` S10（S11 只作边界：本步不验收原生运行）
- `第一层数据与特征工程执行指南.md` S10.1–S10.2
- `S09_基准包构建与数据侧验收/README.md` 第 7 节与硬默认
- `S06_来源任务资格与基准成立审计/首批可行基准.md`、`source_task_eligibility.md`（可直接纳入 ≠ 已验收）
- `S08_冻结划分暴露预算指标与审计分母/覆盖与失败政策.md`、`审计分母.md`（k=1,3,5；`N_g<k` 不适用）

Feat8 只引用 S09 lineage 已登记哈希，不打开、不拷贝：sha256 `7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263`。
