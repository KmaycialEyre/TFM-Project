# S07 草稿 A（数据侧协调规则、特征合同与桥接设计）

**步骤：** S07｜确定任务特异协调、特征与桥接路径（第一层 M04 协调规则）  
**角色：** Agent A（数据侧）  
**日期：** 2026-09-26  
**状态：** 提案／未验证。本步写方案、成员规则、失败域和 E2 条件。不拟合桥接参数，不跑 ComBat，不用全局 z-score 证明尺度一致。不冻结划分／暴露／预算／k／δ／面板（S08）。不物化七表（S09）。不跑模型。不升格 S06「可直接纳入」为已验收基准。普查计数不是已验收 N。指南／审计里 56／56／54 对只作风险索引，不是已验收配对数。

本目录只含**新建**文件。未改写 S01–S06、四份指南、可行性审计、baselines、v1.0。未读 v1.0。未 git commit。未复制 Feat8／FASTQ／权重。未对全库跑特征计算。

关系只使用三个词：**可确定对应**／**需要桥接**／**分别评价**。禁止一个全局 `batch_corrected=true`。C1／C2 decision 只能是 **提案** 或 **未验证**。

## 交付

| 文件 | 内容 |
|---|---|
| `compatibility_graph.yaml` | 测量合同×背景节点；边含终点对应、转换、证据、限制、版本、关系类型 |
| `compatibility_graph.md` | 兼容图说明、硬限制、边计数 |
| `harmonization_policies.yaml` | 字段同义／确定性重建／经验桥接／语义不可联合 四类政策 |
| `confounding_identifiability.md` | 研究×细胞×编辑器×递送×测量×文库；绑定与文库选择偏差 |
| `bridge_design.md` | 已有配对候选 vs 缺连接；开发／验证预先分开；本步不拟合 |
| `e2_conditions.yaml` | E2 验证条件；缺连接则分层 |
| `public_feature_contracts.yaml` | F0–F4 合同草案（可执行规则，未全库计算） |
| `public_feature_contracts.md` | 公共合同 ≠ 模型原生合同；条码与排除列 |
| `missingness_ledger.md` | 未测／不适用／重建不足／算法失败／证据冲突 |
| `数据侧创新审计草案.md` | C1／C2；无法证明兼容则分层 |
| `snapshots/` | 边索引与计数小样例；不复制源大表 |

## 本步明确未拟合

MinsePIE Set1／Set2 缩放乘数；`percIns_z`；sheet7 reporter→内源映射；任何跨实验室尺度；ComBat／全局 z-score；查询集标签标准化。拟合成员规则留给 S08 划分冻结后。
