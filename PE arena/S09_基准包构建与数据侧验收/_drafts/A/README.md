# S09 Agent A 数据侧候选包草稿

- 日期：**2026-09-29**。Agent A。`protocol_id=PROT.S08.draft`。
- **decision：提案 / 未验证。** `scope=data`。全部 `task_eligible=false`。`accepted_benchmark=false`。`panel_id=unassigned`。`fit_executed=false`。`batch_corrected=false`。
- 不是 S10 面板，不是 S11 原生运行，不是 S13 封存。不宣称基准已验收、主分析已开放、模型可比较、原生已复现、学习已获益。
- 只写入本目录。未改 S01–S08、四份指南、架构图、可行性审计、baselines、其他成员 workspace。未读 v1.0。未 git commit。未复制 Feat8／FASTQ／xlsx／`.pt/.pkl/.sav`。未下载 SRA。未数值拟合。未跑模型。未跑 DataSAIL。

## 范围

把已冻结规则物化成 **数据侧候选包**，并做数量链、E1 抽查、E2 结论（未拟合的桥接保持分层）。书面合同优于架构图勾选。

## 包清单

| benchmark_id | version | 性质 |
|---|---|---|
| BM.S09.cand.TP53.D16 | v0 | D16 六 CSV 物化观测 |
| BM.S09.cand.INS.MinsePIE | v0 | 原生 percIns，results/screendata 分账 |
| BM.S09.cand.Diverse.B1 | v0 | 显式阻断包（0 多候选组） |

来源缺件账见 `来源缺件账.md`（不是第五个全库包）。

## 各表行数

| 包 | task_manifest | model_inputs | sealed_truth | eligibility | split_manifest | support_manifest | lineage |
|---|---:|---:|---:|---:|---:|---:|---:|
| TP53.D16 | 339993 | 113331 | 170679 | 341358 | 170679 | 1 | 170679 |
| INS.MinsePIE | 67798 | 67798 | 67798 | 67800 | 67798 | 1 | 67798 |
| Diverse.B1 | 1 | 1 | 1 | 3 | 1 | 1 | 3 |

`label_usage_manifest` 仅作派生审计，不能替代七表。

## 数量链摘要（独立观察，不是已验收 N）

- TP53 unfiltered 每重复 28674；backsub 每重复 28219；R1 不在设计表 455（保留）。
- R1 零对齐 6386 vs backsub 5934：已知未消解差异，未删行。
- 组键 construct 3850；≥2 peg 3740；aligned>0 且 ≥2 3054；≥2 重复≥100 12445。
- MinsePIE results 40436、screendata 27362，禁止相加。
- Diverse 保守窗 ≥2 组 = 0；本步不重解析 xlsx。

## peg_2

命中=True。aligned=1431 correct=23 corr_perc=1.607267645003494。B1 与 B2 共享，不复制成两次实验。

## E2

未拟合。确定性边在包内复算；需要桥接的边保持未拟合。禁止共同 MAE。四族跨实验室桥接边 0。

## 没做什么

S10 共同面板；S11 原生运行；S13 封存；拟合桥接/校准/`b`/乘数/z；跑模型；跑 DataSAIL；下载 SRA；复制 Feat8 或 288793 行；把普查计数写成已验收 N；`scope=model`；`task_eligible=true`。

## C1 decision 词表

本草稿只用 **提案** 或 **未验证**。禁止支持／部分支持／不支持。
