# S03 Agent B 快照说明（2026-09-17）

本目录只保存**小体积身份快照**。来源文件未被改写。`.pt` / `.pkl` / 大权重**没有**复制到此处。

| 文件 | 来源 | 用途 |
|---|---|---|
| `DeepPrime_base_mean.csv` / `DeepPrime_base_std.csv` | `workspace/wangheyi/external/DeepPrime/models/DeepPrime/DeepPrime_base/` 只读复制 | 训练脚本列名（`PBSlen`/`Tm1`/`Tm2new`/`TmD`/`nGCcnt*`） |
| `DeepPrime_base_mean_231124.csv` / `DeepPrime_base_std_231124.csv` | 2026-09-17 自 `Goosang-Yu/genet-models` raw 取得（785 B 级，非权重仓库） | GenET 推理列名（`PBS_len`/`Tm1_PBS`/…） |
| `DeepPrime_base_model_0_state_dict_keys.txt` | 对本地 `model_0.pt` 只读 `torch.load` 键名 | 装载探查附件 |
| `PRIDICT2_pridict1_1_run0_decoder_HEK_keys.txt` | 对本地 `decoder_HEK.pkl` keys-only | 单 pkl ≠ 完整方法 |
| `PRIDICT_v1_run0_decoder_keys.txt` | 对本地 v1 `decoder.pkl` keys-only | 单 pkl ≠ 完整方法 |

**数值观察（提案，未验收数值等价）：** `mean.csv` 与 `mean_231124.csv` 的 24 个数值相同，但列名不同；`Tm2new` 对应 Genet 的 `Tm3_RTT_cTarget_replaced`。用错文件名会在 pandas 按索引对齐时错位。

本地 `hkimlab/DeepPrime` 克隆**没有** `mean_231124.csv`。完整 GenET 方法需要 genet-models 包内该文件。
