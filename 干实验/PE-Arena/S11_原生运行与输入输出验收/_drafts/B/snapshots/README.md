# S11 Agent B 快照

日期：2026-10-04。只放本步新建的小摘要说明。不整文复制指南。不复制源数据。不复制 Feat8、FASTQ、`.xlsx`、`.pt`／`.pkl`／`.sav`／`.pth`。未引用目录名含「v1.0」的旧版存档。未从个人克隆拷权重。未下载权重。

本目录**没有** `predictions.parquet`、权重、FASTQ 或原生参考输出。PE Arena 无冻结权重，快照不得存放 `status=ok` 且 `score` 非空的真实模型行。

| 上级文件 | 内容 | 明确不是 |
|---|---|---|
| `../prediction_contract.yaml`、`../预测合同.md` | M08 预测合同：最小键、四类 `output_kind`、失败空分 | 不是已物化的预测长表 |
| `../run_status_policy.yaml` | 六类状态与 reason_code | 不是已取得的 S |
| `../attempted_runs.yaml` | 18 族尝试行 + TP53×DeepPrime 另记 | 不是原生已复现 |
| `../scripts/validate_prediction_contract.py` | 合成小表工程验收 | 不是正式母集评分 |
| `../calibration_not_fit.md` | 校准公式登记 | 不是已拟合的 `b` |
| `../TFM登记_S11.md` | U01–U12 仍 unknown | 不是已取得 TFM 权重 |
| `../模型侧创新审计草案.md` | C2；提案／未验证 | 不是支持／不支持结论 |

引用但不复制：

- S02 正式 `model_registry.yaml`（族 ID 来源）
- S10 草稿 `planned_prediction_keys.yaml`（行数 0，本步仍未物化）
- S09 正式包标识 `BM.S09.cand.TP53.D16`／`INS.MinsePIE`／`Diverse.B1`（不把包内序列拷入）

未把真实源表整库导进本目录。未跑真实模型。未数值拟合。未 git commit。
