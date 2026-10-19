# S03 装载探查日志（正式）

日期：2026-09-17。integrator：Agent C。装载状态 **听 B**（承接 `_drafts/B/load_probe_log.md`）。  
对应机器文件：`load_probe_log.yaml`。键名快照路径引用：`_drafts/B/snapshots/`（不整目录复制；无 `.pt` 复制）。

**结论先行：** 没有任何变体被标为原生已复现。最多做到「源码已读」或「单个 state_dict 键名可读」。**keys-only ≠ `load_state_dict` ≠ dummy forward ≠ 官方查询 ≠ 原生复现。未建容器。** `strict=False` 未使用，因此也没有用它掩盖缺层。个人克隆只读探查 ≠ PE Arena 冻结仓。

探查环境：`.venv-pridict2` + torch 2.0.1 cpu，仅 `torch.load(..., map_location="cpu")` 读键。未 `load_state_dict`，未 dummy forward，未官方查询，未装 TF/ViennaRNA，未下载大权重。

## 状态定义（本包）

| load_status | 含义 |
|---|---|
| source_inspected | 本地/缓存代码可读 |
| state_dict_keys_read | 至少一个权重文件 keys-only 成功；≠ 完整方法、≠ 原生复现 |
| not_attempted_missing_weights | 本地无权重（或轨道/json），未装载 |
| not_attempted_weights_present_no_member_load | 文件在本地但未对该变体执行 load |
| attempted_state_dict_read_failed | 尝试打开失败 |
| not_applicable | 规则/定量脚本/禁止替身 |

## 按变体

**DeepPrime.GuideRNA_existing** — `state_dict_keys_read`。`model_0.pt` 47 键；`d.0.weight (96,24)`、`head.2.weight (1,140)`。集成 5 成员只读了 1 个。DeepSpCas9 / ViennaRNA / 其余 4 个 .pt 未接入。源码：缓存 `genet_PrimeEditor.py`。

**DeepPrime.DeepPrime_generate** — `source_inspected`。未生成。

**DeepPrime.base_and_FT_family** — 权重目录在个人克隆；未 load。18 个 FT 族，HEK PE2max 20 成员。

**DeepPrime.Off_specified_site** — 五 .pt 哈希已录；未 load。

**PRIDICT.v1** — `state_dict_keys_read`（run_0 `decoder.pkl`，`W_mu (3,72)`）。PE Arena 无 v1 推理 py 缓存。11×5 pkl 未齐读。

**PRIDICT2.deeppridict** — 缓存 `pridict2_*.py` 已读；`decoder_HEK.pkl` keys-only。默认部署 fold-1（run_0）≠ 五折平均 ≠ 逐 fold。Model B、K562 头、DeepCas9_Final 未 load。

**PRIDICT2.pegRNA_design_generate** — `source_inspected`。

**DeepPE 三子模型 / OptiPrime / MinsePIE 权重 / OPED / Easy-Prime / ePRIDICT / DeepPrime6/7** — `not_attempted_missing_weights`（MinsePIE 源码已读）。可重建 URL 见 YAML。

**PrimeNet.with_epigenetics** — `attempted_state_dict_read_failed`（zip 无 central directory）。**PrimeNet.no_epigenetics** — 文件在、未 load。他模型目录禁止装载冒充。

**PrimeDesign / SimpleFixed** — `not_applicable`（无拟合权重）。

**TFM** — 公开包无，未装载；研究内 unknown。

作者公开测试只可用于 R0 工程核验身份，本日志**没有**把任何作者 test 当独立科学测试跑过。
