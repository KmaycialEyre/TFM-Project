# S12 正式快照（路径引用，不拷贝大文件）

日期：**2026-10-05**。Agent C。`protocol_id=PROT.S08.draft`。  
**decision：提案 / 未验证。**

本目录只放本步导航。不整文复制指南。不复制 Feat8、FASTQ、`.xlsx`、`.pt`／`.pkl`／`.sav`／`.pth`、S09 parquet 整包、个人克隆权重。未引用目录名含「v1.0」的旧版存档。未下载权重或 SRA。

本目录**没有** `predictions.parquet`、权重、FASTQ 或真实模型分数。人工例与合成缺失组不是模型结果。真实 TP53 组没有分数。不得把上级 `reference_results.yaml` 拷成科学排行榜。

草稿 snapshots 路径引用（不整目录再打包）：

- `_drafts/A/snapshots/`：S09 `BM.S09.cand.TP53.D16/v0` 只读核回路径；组 `du.TP53.6fe4c6a6e78512a0.ctx.A549.D16.no_nutlin.unfiltered`；锚观测 `obs.TP53.D16.R1.unfiltered.peg_2`
- `_drafts/B/snapshots/`：指标执行器／人工例／合成缺失组的说明；无权重、无真实预测行

S09 数据快照就地只读，**禁止**把下列 parquet 整包拷进本 S12 正式目录：

| snapshot_id | 只读目录 | 本步用法 |
|---|---|---|
| `BM.S09.cand.TP53.D16/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.TP53.D16/v0/` | `task_manifest` 核 \(N_g=9\)、54 行、27 观测、B1∩B2；`sealed_truth` 核 peg_2；`model_inputs` 核无 `corr_perc`、WT74 `required_missing`。效率列不得进输入。 |

Feat8 只引用 S09 lineage 已登记哈希，不打开、不拷贝：sha256 `7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263`，`feat8_copied=false`。

S09 包内 `scope=data` 行**不覆盖、不写回**。本步不物化正式 `predictions.parquet`。MinsePIE／Diverse 包本小面板不纳入。
