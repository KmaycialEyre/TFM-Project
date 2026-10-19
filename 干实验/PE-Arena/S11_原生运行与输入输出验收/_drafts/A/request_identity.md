# S11 请求身份（Agent A 数据侧）

- 日期：**2026-10-04**。Agent A。**decision：提案 / 未验证。**
- 承接 S05 `request_identity.md` 的关系，不另发明主键方案。本步**不跑模型**，因此没有乱序／分批实测；下列是数据侧必须保持的合同。
- `scientific_task_id` 仍为 `S01.ST.*`。`task_eligible=false`。

## 1. 乱序、分批不改 `request_id`

一次 `request_id` 钉住：科学任务、候选／作业、输入视图、信息配置、资产锁。来源字段排序、分批大小、行乱序**不得**改 `request_id`，也不得按剩余行号回接真值。

同张量不同请求可共享合格的纯计算缓存，但支持信息、背景、模型／特征版本及状态必须满足缓存合同。本步无缓存命中证据（未跑）。

预测长表键（实施路径，本步无真实预测行）：`(run_id, request_id, model_variant_id, output_kind, output_target)`。

## 2. 同一观测挂 B1 与 B2 不增加独立实验

真实行：`obs.TP53.D16.R1.unfiltered.peg_2`

| `request_id` | `scientific_task_id` | 是否新实验 |
|---|---|---|
| `req.data.BM.S09.cand.TP53.D16.v0.B2.unfiltered.peg_2` | `S01.ST.B2.matched_endpoint_precise_edit_prediction` | 否 |
| `req.data.BM.S09.cand.TP53.D16.v0.B1.unfiltered.6fe4c6a6e78512a0` | `S01.ST.B1.exact_edit_candidate_selection` | 否；同一观测进决策组 |

R2／R3 是另两次观测、同一个 `candidate_id`，不是三个候选。输入等价类只解释分辨力，**不按张量去重删候选**。

## 3. backsub 不是新实验

`obs.TP53.D16.R1.backsub.peg_2` 的 `derived_from` 指向 unfiltered 行。同一 `meas.TP53.D16.R1`。`not_a_new_wet_experiment=true`。不得与 unfiltered 混组当两次湿实验，也不得一个进训练一个进最终查询。

对应输入请求：

- `req.data.BM.S09.cand.TP53.D16.v0.B2.backsub.peg_2`
- `req.data.BM.S09.cand.TP53.D16.v0.B1.backsub.6fe4c6a6e78512a0`

换终点合同换 `request_id`，不换设计，不升格 B1。

## 4. 生成器不得替换已测候选的 PBS／RTT

已有候选评分必须绑定原 spacer、PBS、RTT、scaffold、共编辑。`peg_2` 的 PBS=`AACCTCCGTC`、RTT=`GCAGCGCTCATGGTGGGGGCAGTGCCTCAC` 不得被 `DeepPrime` 生成入口、`DESIGN_PE`、`pegRNA_design_generate` 换成「更优」片段后仍用原 `request_id`／`candidate_id`。

找不到精确匹配时记录缺口，不选最相近设计替代。生成器另出设计 = 新 `candidate_id`，走 B7，不算原请求成功。

PE2 无 ngRNA：不适用，不是填距离 0 后宣称组件完整。

## 5. 本步没有的东西

- 真实乱序／分批一致性测试输出
- 非空 `predictions.parquet`
- `status=ok` 模型分数
- 用生成器「修复」后的 PBS／RTT
