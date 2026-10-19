# snapshots（只读路径，不拷贝大文件）

日期：**2026-10-04**。Agent A。本目录不复制指南、S01–S10 正式包、可行性审计大表、Feat8、FASTQ、xlsx、`.pt/.pkl/.sav/.pth`、S09 parquet 整包、个人克隆权重。未下载权重或 SRA。未打开目录名含「v1.0」的旧版存档。

就地 `pandas.read_parquet` 核回；禁止把下列 parquet 整包拷进本 S11 草稿。

## 数据快照（只读核回）

路径均相对于 `PE arena/`。

| snapshot_id | 只读目录 | 本步用法 |
|---|---|---|
| `BM.S09.cand.TP53.D16/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.TP53.D16/v0/` | `model_inputs`：60 nt sensor、PBS／RTT／`PBS_RTT_5to3`、`deepprime_wt74_status`；`sealed_truth`：peg_2／peg_0 计数。效率列不得进输入。 |
| `BM.S09.cand.INS.MinsePIE/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.INS.MinsePIE/v0/` | Gly4 插入物；`percIns` 只在 `sealed_truth`；输入无 `mmr` 列。results 与 screendata 禁止相加。 |
| `BM.S09.cand.Diverse.B1/v0` | `S09_基准包构建与数据侧验收/packages/BM.S09.cand.Diverse.B1/v0/` | 阻断包一行；`sequences_exported_from_xlsx=false`；spacer／PBS／RTT 皆空。不重解析 xlsx。 |

S09 包内 `scope=data` 行不覆盖、不写回。

## 座标／源码／已抽单元格（只读，不整文复制）

- `S04_科学对象与测量含义/coordinate_and_product_recovery.md`：正链 `PBS_RTT_5to3 = rev(RTT)+rev(PBS)`（不是反互补）；负链 Gould 表 `RTT+PBS`。
- `S04_科学对象与测量含义/_drafts/A/snapshots/e1_probability_rows_2026-09-23.json`：`peg_7047`／`peg_26392` 设计表抽查。
- `S04_科学对象与测量含义/_drafts/A/snapshots/e1_stress_rows_2026-09-23.json`：额外 G（`singlebpreplacement_0` spacer 20 nt）；`peg_0` 零对齐。
- `S04_科学对象与测量含义/representative_row_maps.md`：`barcode=CGGTGCAT` 的 19 nt 结合窗索引。
- `可行性审计/原始资料/genet_PrimeEditor.py`：只读核 74 nt 检查（约 L293）与 `seq_MFE4 = 'G' + self.spacer[1:]`（约 L349）。**不复制该文件。**
- `S03_原始证据与版本冻结/_drafts/A/snapshots/easyprime_rawX_four_component_rows_2026-09-17.md`：四组件行规则；rawX 文件未取得。

## 书面合同（只读）

- `技术路线与执行步骤.md` S11（S12 只作边界）
- `第一层数据与特征工程执行指南.md` S11
- `第二层模型适配执行指南.md` S11.1–S11.3（实施路径，不是已跑通）

Feat8 只引用 S09 lineage 已登记哈希，不打开、不拷贝：sha256 `7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263`。
