# 原生资产白名单（S07 正式）

日期：2026-09-26。Agent C 整合。**decision：提案 / 未验证。**  
**原生资产白名单听 B。** 草稿：`_drafts/B/native_asset_whitelist.md`（路径引用，未改写）。  
每个资产单独登记用途。按确定 ID 对接 CO，不能靠行序或文件名推断背景。  
**个人克隆 ≠ PE Arena 冻结仓。** keys-only ≠ 复现。未复制权重／Feat8／FASTQ 进本目录。可原样引用 ≠ 已验收数值。

三档：**可原样引用（合同／列名／源码）**／**个人克隆探查**／**missing**。  
交给模型前必须排除：目标标签、完整来源路径、用于验证选模的统计、未获准背景、文件名路由、查询集百分位／全局 z。

---

## 0. 三档

| 档 | 含义 | 本步可否当完整方法输入 |
|---|---|---|
| **可原样引用（合同／列名／源码）** | PE Arena 可行性缓存或 S03 已登记的小合同文件；只读 | 可写进 `feature_spec`；**不等于**已验收数值 |
| **个人克隆探查** | `workspace/wangheyi/external` 只读看见文件 | `acquisition_status=personal_clone_inspected_not_frozen`。可引用路径与哈希线索；**不可**写成已冻结权重 |
| **missing** | 未取回、未安装、未装载、或损坏禁用 | 完整方法 `required_missing`。禁止填 0／借他模型目录 |

S03：`pe_arena_feasibility_cache` 与个人克隆必须分列。可行性审计缓存 ≠ 再分发许可。

---

## 1. 可原样引用（合同资产，非权重）

这些服务**列名对齐、入口语义、缩放常数定义**。不把它们当已跑通的原生推理。

| `native_asset_id` 提案 | 内容 | 位置（路径引用，不复制） | 用途 | 明确不是 |
|---|---|---|---|---|
| `NA.DP.select_cols.genet` | GenET `select_cols` 24 列名 | `可行性审计/原始资料/genet_PrimeEditor.py` L1115–1121 | 推理列顺序 | 官方函数已复现 |
| `NA.DP.select_cols.train` | 训练 `select_cols` 24 列名 | `可行性审计/原始资料/dp_utils_data.py` L52–55 | 与 `mean.csv` 对齐 | 与 Genet 列名相同 |
| `NA.DP.meanstd.train_colnames` | `mean.csv`／`std.csv` 列名合同 | S03 快照路径引用 `_drafts/B/snapshots/DeepPrime_base_mean.csv`（S03，非本目录复制） | 训练脚本标准化 | Genet 推理文件 |
| `NA.DP.meanstd.genet_231124_colnames` | `mean_231124.csv`／`std_231124.csv` 列名合同 | S03 快照 `DeepPrime_base_mean_231124.csv` | Genet 推理标准化 | 个人 hkimlab 克隆里的同名文件（该克隆**无**此文件名） |
| `NA.P2.minmax_max_scale` | 固定最大值缩放 | `可行性审计/原始资料/pridict2_dataset.py` `MinMaxNormalizer` | 长度／50、MFE／120、Tm／200、GC／100 | 在本批数据上找 max；查询集重算 |
| `NA.MP.feat_core` | 10 个核心特征名 | `可行性审计/原始资料/minsepie_modelling.py` `feat_core` | INS 入口列集合 | `.sav` 已装载 |
| `NA.S03.keys_only.dp_model0` | `model_0.pt` 键名列表 | S03 `DeepPrime_base_model_0_state_dict_keys.txt` | 形状线索 `d.0.weight (96,24)` | 五成员集成；forward |
| `NA.S03.keys_only.p2_decoder_hek` | `decoder_HEK.pkl` 键名 | S03 `PRIDICT2_pridict1_1_run0_decoder_HEK_keys.txt` | `W_mu (3,72)` 形状 | 三维头名；五折；Model B |

**列名观察（S03，未用官方函数验收）：** `mean.csv` 与 `mean_231124.csv` 的 24 个**数值**相同、**列名**不同；`Tm2new` ↔ Genet `Tm3_RTT_cTarget_replaced`。用错文件名会在按列名对齐时错位，相关仍可能看起来高。本地 `hkimlab/DeepPrime` 克隆没有 `mean_231124.csv`；完整 GenET 方法需要 genet-models 包内该文件。

---

## 2. 个人克隆探查（不是冻结仓）

只读引用。`weight_location_class=personal_clone_inspected_not_frozen`。本步未 `load_state_dict`、未 dummy forward、未 TF session。

| 变体 | 看见什么 | 探查上限 | 禁止写成 |
|---|---|---|---|
| `DeepPrime.GuideRNA_existing` | base `model_0..4.pt`；`mean.csv`／`std.csv`；`dp_mean`／`dp_std`；DeepSpCas9 目录 | S03 keys-only **仅** `model_0` | PE Arena 已冻结权重；原生已复现 |
| `DeepPrime.base_and_FT_family` | FT 权重目录在个人克隆 | 未 load；18 个 FT 族未逐文件哈希 | 未映射条件已覆盖 |
| `DeepPrime.Off_specified_site` | 五 .pt 哈希已录 | 未 load | 指定位点已可评 |
| `PRIDICT.v1` | run_0 `decoder.pkl` keys-only | 11×5 pkl 未齐读；无 v1 推理 py 缓存 | 与 PRIDICT2 同头 |
| `PRIDICT2.deeppridict` | Model A／B 多 run pkl；百分位 CSV sha256 `07225b63…`（24135 行）；DeepCas9_Final 目录 | 默认 run_0 decoder_HEK keys-only；百分位**未**在推理中调用 | 五折平均；物理窗已证实为拟合窗 |
| `PrimeNet.no_epigenetics` | 文件在 | 未 load | 与含表观头相同 |
| `PrimeNet.with_epigenetics` | zip 无 central directory | **损坏禁用** | 可读权重 |

百分位 CSV：`workspace/wangheyi/external/PRIDICT2/dataset/20230913_Library_Diverse_Ranking_Percentile.csv`。绑定 **Diverse 文库**作者参考。不得在 PE Arena 测试集重定义。个人克隆探查 ≠ 已接入 `optional_author_percentile_lookup`。

DeepSpCas9（DeepPrime 目录）与 DeepCas9_Final（PRIDICT2 目录）**文件名不同**，哈希证明相同前视为不同上游资产。禁止混用。

---

## 3. missing（完整方法缺件）

| 资产 | 变体 | 缺什么 | 平台政策 |
|---|---|---|---|
| ViennaRNA | DeepPrime／PRIDICT2／MinsePIE | 本机未核到可用安装。DeepPrime 提案 2.5.1（clone 2.5.0a5）；MinsePIE 提案 2.4.18。跨模型小版本不得自动共用 | 未装 ≠ 已验收数值。MFE 计算失败**不填零能量** |
| DeepSpCas9 TF | DeepPrime；EasyPrime 上游 | TF checkpoint 未装载 | 24 维缺该列 → `required_missing`，不得填 0 |
| DeepCas9_Final TF | PRIDICT2 | 未 TF 装载 | 不得用 DeepSpCas9 顶替 |
| 集成 `model_1..4` | DeepPrime GuideRNA | 未 keys-only 装入架构 | 单成员 ≠ 完整方法 |
| 官方函数可重复输出 | 全部学习器 | S03／S04 blocked | R0 原生复现当前不成立 |
| Genet `mean_231124` 在 hkimlab 克隆 | DeepPrime Genet 入口 | 该克隆无此文件名 | 必须用 genet-models 树或 S03 列名快照对齐，不得 silently 改读 `mean.csv` |
| MinsePIE `.sav` | `MinsePIE.relative_insertion` | `reconstructible_not_fetched` | 结构特征合同可写；不能推理 |
| MinsePIE 结构参照种子／随机序列表 | 同上 | Tm／VF 随机基线 mean/std 成员 unknown | 不得用查询集重算 z |
| OptiPrime `weights/*`、`pe_model.rx` | PREDICT／DESIGN | 未取回 | 文件名 `stem.split` **forbidden** 当路由 |
| DeepPE 三子权重 | DeepPE.* | `reconstructible_not_fetched` | PrimeNet 仓内 `deeppe.pth` **禁止冒充** |
| OPED 权重＋k-mer 字典＋max-len | OPED | missing | 不得用全局默认 padding |
| Easy-Prime 模型文件／rawX | EasyPrime | rawX blocked | 四组件行 ≠ 四候选 |
| ePRIDICT light／full 轨道 | ePRIDICT | light ~6 轨／5.3GB、full ~455 轨／624GB **未下载**（禁止为本探查下载） | light 不得冒充 full；缺覆盖不得填 0 |
| PrimeNet.pth（含表观） | with_epigenetics | zip 损坏 | 未知表观不填 0；改用 no_epigenetics 或 `missing_input` |
| DeepPrime6／7 `weights.zip` | DP6／DP7 | 未下载 | 不得填 DeepPrime 74 nt 默认 |
| TFM 任何执行包 | TFM | 公开 unavailable；研究内 unknown | 不得借用他模型资产 |
| PRIDICT v1 推理源码 | PRIDICT.v1 | 未进 PE Arena 缓存 | 不得用 PRIDICT2 预处理顶替 |

Feat8 全表含作者 Tm／MFE／DeepSpCas9 列：S03 标 `author_feature`，**不得当第二套实验**，也不得整表挂进 `P_m`（标签回流）。若将来核验对象／版本／拟合成员后原样使用作者特征，须独立检查是否已含标签统计（S05 未调查项，保持 unknown）。

---

## 4. 明确不在白名单（默认 forbidden 进模型）

来源 ID、文库名、文件名、sheet、行号、技术索引条码、实验批次名、训练／测试标记、查询池均值／方差、事后 topX、图勾选、推荐统一列、`F.P2.PRIDICT_pred` 表内预测列（forbidden 当 y 也 forbidden 当默认特征）。

生物设计条码（写入基因组／RTT 的序列）保留在相应序列字段，不因列名含 `barcode` 删除。

---

## 5. 使用顺序（第二层；本步不执行）

1. 有作者特征且对象／版本／拟合成员可核实 → 原样使用并抽查重算。  
2. 扩展到新设计 → 同版本官方生成器。  
3. 独立重实现 → 保留原生中间量与数值对照。  

本步停在第 0 步：只写合同与白名单。未抽查重算。未调用官方生成器。
