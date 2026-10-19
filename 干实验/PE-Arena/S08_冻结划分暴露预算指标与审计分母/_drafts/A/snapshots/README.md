# S08-A 只读路径（2026-09-26）

本目录**不复制**指南、S05–S07 正式包、可行性审计或任何大表。下列路径仅供核回书面合同。未打开、未引用目录名含「v1.0」的旧版存档。未复制 Feat8、FASTQ、`.pt`／`.pkl`／`.sav`。未物化 parquet 七表。

## 书面合同（S08 正文）

- `PE arena/技术路线与执行步骤.md` — 仅 S08；S09 只作边界（七表／物化／数据侧验收，本步不执行）。  
- `PE arena/第一层数据与特征工程执行指南.md` — S08.1–S08.5 全文。

第二层／第三层 S08 只在起草时核对不互相否定的边界用语，**不**整文引入本目录。

## S05–S07 承接（只读）

- `PE arena/S05_任务CO与任务合同/README.md`  
- `PE arena/S05_任务CO与任务合同/task_contracts.yaml` — 科学任务仍为 `S01.ST.*`；`S05.TS.*` 只是 `task_spec_id`。  
- `PE arena/S06_来源任务资格与基准成立审计/README.md` — 资格词不得升格；可直接纳入 ≠ 已验收。  
- `PE arena/S07_协调规则特征与桥接设计/README.md`  
- `PE arena/S07_协调规则特征与桥接设计/compatibility_graph.yaml` — 头部与关系计数（可确定对应 5／需要桥接 5／分别评价 28；合计 38 边／35 节点，不是已验收 N）。  
- `PE arena/S07_协调规则特征与桥接设计/bridge_design.md` — 开发／验证预先分开；本步仍不拟合。  
- `PE arena/S07_协调规则特征与桥接设计/e2_conditions.yaml` — 条件要点；`fit_executed`／`e2_executed` 在 S07 已为 false，本步保持不执行。

## 暴露约束（不是已验收 N）

- `PE arena/可行性审计/可比性与独立评测可行性审计.md` — **第 6 节**。其中行数、Test 重合、spacer／PBS／RTT 键计数只作暴露约束。

## 本步草稿自己的机读文件

写在 `_drafts/A/` 根下，不在本 `snapshots/` 内复制副本：

- `dependency_edges.yaml`  
- `split_protocol.yaml`  
- `set_definitions.yaml`  
- `support_budget.yaml`
