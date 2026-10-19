# S11 正式快照（路径引用，不拷贝大文件）

日期：**2026-10-04**。Agent C。`protocol_id=PROT.S08.draft`。  
**decision：提案 / 未验证。**

本目录只放本步导航。不整文复制指南。不复制 Feat8、FASTQ、`.xlsx`、`.pt`／`.pkl`／`.sav`／`.pth`、S09 parquet 整包、个人克隆权重。未引用目录名含「v1.0」的旧版存档。未下载权重或 SRA。

本目录**没有** `predictions.parquet`、权重、FASTQ 或原生参考输出。PE Arena 无冻结权重，快照不得存放 `status=ok` 且 `score` 非空的真实模型行。

草稿 snapshots 路径引用（不整目录再打包）：

- `_drafts/A/snapshots/`：S09 三包只读核回路径；正反链／额外 G／Easy-Prime 四组件的已抽座标；`genet_PrimeEditor.py` 只读核 74 nt 与 `G+spacer[1:]`（源码观察 ≠ 已经跑通）
- `_drafts/B/snapshots/`：预测合同／尝试行／合成验收的说明；无权重、无真实预测行

S09 数据快照就地只读，**禁止**把下列 parquet 整包拷进本 S11 正式目录：

| snapshot_id | 只读目录 | 本步用法 |
|---|---|---|
| `BM.S09.cand.TP53.D16/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.TP53.D16/v0/` | `sealed_truth` 核回 peg_2；`model_inputs` 核 60 nt／`required_missing` WT74。效率列不得进输入。 |
| `BM.S09.cand.INS.MinsePIE/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.INS.MinsePIE/v0/` | Gly4 插入物；`percIns` 只在 `sealed_truth`。results 与 screendata 禁止相加。 |
| `BM.S09.cand.Diverse.B1/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.Diverse.B1/v0/` | 阻断包一行；不重解析 xlsx。 |

Feat8 只引用 S09 lineage 已登记哈希，不打开、不拷贝：sha256 `7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263`，`feat8_copied=false`。

S09 包内 `scope=data` 行**不覆盖、不写回**。本步不物化正式 `predictions.parquet`。
