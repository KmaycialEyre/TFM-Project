# S05-A 样例快照（2026-09-23）

本目录只含**新建**的身份核回摘录，用于验收「一个来源服务多个任务 / 一个任务容纳多个来源 / 合同收缩」。

- 不是 Feat8、FASTQ 或权重的复制。
- 数字是独立观察，**不是**已验收 N，也**不是** `task_eligible`。
- 源文件仍在 `可行性审计/原始资料/` 与 S04 snapshots；此处只保留任务合同所需的键。

| 文件 | 用途 |
|---|---|
| `s05_a_independent_probe_2026-09-23.json` | 本步独立核回：TP53 组键下见到 ≥2 `peg_id`；Diverse 完整窗 `n_groups_ge2=0`；MinsePIE 插入改产物 |
| `tp53_b1_b2_shared_observations_2026-09-23.json` | 同一 `obs.TP53.D16.R1.unfiltered.peg_2` 被 B1 与 B2 引用；R175H 变异名不足以并池 |
| `diverse_b2_b3_shared_barcode_2026-09-23.json` | 同一 barcode `ACGGGCAG` 的 HEK/K562 观测服务 B2 与 B3；`deletion_0` 不得按 Name 并池 |
| `minsepie_ins_not_b2_2026-09-23.json` | percIns ≠ B2，只挂 INS；同名 Gly4 可对应不同插入产物 |
| `contraction_examples_2026-09-23.json` | Diverse 保守窗 B1 无定义；Nutlin/FUNC 缺文件；TRIP 位置暂停 |
| `cross_source_cross_task_examples_2026-09-23.tsv` | 上列样例的一行一键摘录 |
