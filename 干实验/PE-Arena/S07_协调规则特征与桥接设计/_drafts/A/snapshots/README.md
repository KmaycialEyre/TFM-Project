# S07-A 样例快照（2026-09-26）

本目录只含**新建**的兼容图摘录。不是 Feat8、FASTQ 或权重的复制。数字是本草稿图的目录计数，**不是**已验收 N，也不是已认证配对数。

| 文件 | 用途 |
|---|---|
| `emit_s07_a_graph.py` | 校验 YAML 可 `safe_load` 并生成索引／计数 |
| `s07_a_edge_index_2026-09-26.tsv` | edge_id × relation_type × edge_class |
| `s07_a_counts_2026-09-26.json` | 节点／边／三类关系目录计数与未拟合项 |

运行：`TFM Project/.venv/bin/python emit_s07_a_graph.py`。不对全库跑特征。
