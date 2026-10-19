# S10 正式快照（路径引用，不拷贝大文件）

日期：**2026-09-30**。Agent C。`protocol_id=PROT.S08.draft`。`eligibility_version=ELIG.S10.model.v0`。  
**decision：提案 / 未验证。**

本目录只放本步新建的小摘要。不整文复制指南。不复制 Feat8、FASTQ、`.xlsx`、`.pt`／`.pkl`／`.sav`、S09 parquet 整包。未引用目录名含「v1.0」的旧版存档。

| 本目录文件 | 内容 | 明确不是 |
|---|---|---|
| `eligibility_summary.yaml` | 从 `_drafts/B/snapshots/` **原样 `cp`** 的 198 行 U／R／S 计数 | 不是覆盖百分比；不是已验收 N |

草稿 snapshots 路径引用（不整目录再打包）：

- `_drafts/A/snapshots/`
- `_drafts/B/snapshots/`

S09 数据快照就地只读，**禁止**把下列 parquet 整包拷进本 S10 正式目录：

| snapshot_id | 只读目录 |
|---|---|
| `BM.S09.cand.TP53.D16/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.TP53.D16/v0/` |
| `BM.S09.cand.INS.MinsePIE/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.INS.MinsePIE/v0/` |
| `BM.S09.cand.Diverse.B1/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.Diverse.B1/v0/` |

Feat8 只引用 S09 lineage 已登记哈希，不打开、不拷贝：sha256 `7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263`，100178352 字节，`feat8_copied=false`。

S09 包内 `scope=data` 行**不覆盖、不写回**。本步 `scope=model` 只写在 S10 正式资格文件 `model_eligibility.yaml`（听 B），版本 `ELIG.S10.model.v0`。
