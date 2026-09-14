# 证据审计

生成自 `runs/evidence_audit/audit.json`。数字来自已有机器可读结果的重算，或明确标为无法独立重算。
Git：`644bf8e` dirty=True。

## 数据与特征

- 统一包 prime_editing_unified v1.1。
- 标签单位：editing_efficiency_fraction in [0,1]; source units were percent。
- 本机宽表未物化：`wide_table_locally_present=False`。
- `source_study` 在 never_features 中；新域条件化只能作为可消融实验，不能偷加进正式 F1。
- 实验室/年代：无真实字段，不从 study 名猜测。
- DLD1 在审计细胞计数中出现，但本实验 fail-closed，不读其效率标签、不用其选方法。全表 DLD1 11,369 行，严格 PE2max 路线 4,085 行；训练宽表默认仍含标签，密封是程序约束不是列删除。
- 跨源重叠（2026-08-11 审计，只报告不合并）：精确共享 `design_id` 4 个，精确共享 `target_locus_id` 76 个，Hamming-1 近靶 86 对。
- 本机未见统一包与 DeepPrime 原始工作簿；PRIDICT2 原始表可在 `data/pridict2/` 找到。实验室/年代仍无字段。

## Claim-to-evidence

| claim | status | evidence | protocol |
| --- | --- | --- | --- |
| DeepPrime HEK PE2 → PRIDICT2 HEK PE2 64-shot: target-only rho≈0.7407 > mixed 0.6785 | verified | recomputed from calibration_metrics.csv; matches RESULTS.md | Q_rank, B=1000, N=20000, shared loci excluded, TabPFN3 |
| This negative transfer equals 'domain shift always hurts' | no_evidence | single study pair, already used for development | cannot extrapolate to labs/eras |
| formal_v1 PolicyContext beats random HEK context on 8-cell macro | verified | recomputed per_run_metrics; policy-random=0.1085 | Q_rank, B=1000 vs 8023, not matched budget |
| Cross-literature negative transfer and cross-cell Policy gain have the same cause | no_evidence | protocols differ in cell match, B, N, exclusion, and question | do not attribute comparatively |
| OptiPrime 179-group cheap Top-K stronger than current BO | verified | optiprime_summary_metrics.csv; groups mix design categories | Q_accel-like replay but intended-edit not held fixed |
| cheap_to_expensive_optimization CFTR results are real primary-cell Sousa | no_evidence | loader synthesizes expensive labels; real Sousa is sousa_cftr_replay | synthetic expensive y |
| source_study is a registered F1 model feature | no_evidence | feature_registry_v1.yaml never_features includes source_study | n/a |
| Lab and era can be read from study names | no_evidence | contract has no lab/era fields | n/a |
| Conflict-aware fallback recovers ranking under local reversal in semi-synthetic tests | implemented | mechanism_stress_v2: fallback equals target-only (V=0); not biological | semi-synthetic |
| New method beats cheap Top-K on expensive cells | no_evidence | Sousa 16-condition ExtraTrees pilot ties cheap Top-K, does not beat it | Q_accel |
| DLD1 (DLD1) labels were used to choose a method | no_evidence | fail-closed guards; inventory uses row counts only | sealed |
| Negative transfer under this protocol: adding DeepPrime source context hurt rank | verified | V_mae=-0.0389 (negative => source increases MAE) | Q_rank cross-literature |
| Same-cell negative transfer already appears at k=32 in the earlier sweep | verified | v2_final_20260909: mixed 0.5909 < target-only 0.6044 | Q_rank cross-literature, different run |
| HeLa cross_cell_context: Policy helps, TL-ANDI hurts vs unified pool | verified | result.json: Policy 0.7265 (+0.0152), TL-ANDI 0.4853 (−0.226), HeLa-only 0.5206 | Q_rank, shared B=8023 pool |
| A549 75th-percentile hits are well-defined on all-zero edits | no_evidence | 4/12 edits have max y=0, so p75=0 and any measurement is a trivial hit | Q_accel small panel |
| PRIDICT2 in-vivo cheap-to-expensive pools are independent biological campaigns | no_evidence | get_pridict2_clustered_pools uses KMeans; not a real campaign | Q_accel |

## 跨文献 64-shot（已有 TabPFN3 结果重算）

源：DeepPrime HEK293T PE2。目标：PRIDICT2 HEK293T PE2。B=1000，N=20000，k=64，共享位点排除。
target-only Spearman 均值 0.7407；
混合源 0.6785。
V_MAE=-0.0389，V_neg_spearman=-0.0622（负值表示加入源域提高风险）。
与报告核对：{'target_only_spearman_0.7407': True, 'mixed_spearman_0.6785': True, 'target_only_mae_0.1586': True, 'mixed_mae_0.1975': True}。
五个种子上 target-only 都高于混合源。更早的 `real_batched_v2_final_20260909` 在 k=32 同样负迁移（0.5909 vs 0.6044）。

HeLa `reports/cross_cell_context/result.json`（共享 8,023 行预算）：Policy 0.7265（相对分层池 +0.0152），TL-ANDI 0.4853（−0.226），仅 HeLa 标签 0.5206。formal_v1 的 Policy 搜索曾用 A549/HeLa/K562，正式运行关闭搜索。

## 跨细胞 formal_v1（汇总重算）

Policy vs random 宏平均差 0.1085。发布 ranking 与 per_run 重算最大绝对差 3.24962e-13。
B_policy=1000，B_random=8023，不能解释为纯检索消融。逐行预测不在本机。

## 应用资产

- OptiPrime 179 组：cheap Top-K 强于 BO=True；多设计类别组 179；特征碰撞组 179。不是同 intended edit。
- A549：12 个编辑，每编辑候选数 [4]，全零 4。全零组第 75 百分位为 0，任一实测都算命中，会抬高汇总命中率。原实验无无-cheap 消融；BO 未优于 oneshot。
- 真实 Sousa：16 个 16HBE 条件，细胞+递送联合变化，单任务。规则基线 16 点到特征中心等距，并列被固定顺序打破。
- PRIDICT2 体内 `cheap_to_expensive_optimization` 池是 KMeans 聚类，不是独立湿实验战役。
- `cheap_to_expensive_optimization` 的 CFTR 贵细胞标签是公式，不是正式 Sousa/TabPFN3 结果。模板化 SUMMARY.md 正面措辞不是证据。
