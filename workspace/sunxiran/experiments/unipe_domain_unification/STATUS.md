# UniPE 域统一实验状态

日期：2026-09-13。执行模型：Cursor Grok 4.6。
项目根：`/Users/sunxiran/meeeee/research/tfmgeneedit`。
Git dirty（本实验目录 + `workspace/sunxiran/README.md` + `workspace/sunxiran/tasks/`）。未 commit、未 push。

## 当前阶段

- 第一轮 A–E：**完成**（`reports/RESULTS.md`，旧 `runs/` 保留）
- 第二轮：**完成**（`reports/ROUND2_RESULTS.md`，`STORYLINE_V2.md`）
- 第三轮：**完成（范围内）**
  - 装置：协议、路径审计、`unipe/nshot/`、测试、逐查询文件
  - TFM 机制：本机官方 TabPFN 8.0.8 + 已有权重，合成小矩阵已跑
  - 真实 PE 的 X/shot_y 新推理：**未运行**（本机无 `prepared.npz`）

本轮研究问题：n-shot 是否被模型识别为对下面目标查询的定标证据。预测受 shot 影响 ≠ 正确利用了目标域关系。已暂停继续堆可靠度选择器。未覆盖前两轮运行。

## 完成标准拆分

- **实验装置完成：是。** `reports/ROUND3_NSHOT_PROTOCOL.md`、`NSHOT_PATHWAY_AUDIT.md`，`unipe/nshot/`，`scripts/run_round3_nshot.py`，`tests/test_nshot_binding.py`，`runs/round3_nshot/p{1,2}_queries*.csv`。
- **TFM 科学问题已回答：是（合成机制，不是真实 PE）。** ExtraTrees/Ridge 未填正式表。结论见 `reports/ROUND3_NSHOT_RESULTS.md`、`STORYLINE_V3_NSHOT.md`。
  - 敏感：满足（弱；主要靠 Jacobian 与 k=16）
  - 归属特异：尺度与局部反转满足
  - 正确适配：尺度满足；局部反转字面满足、k=4 弱
  - 远点推广：证据不足

## 本轮产物

- 代码：`unipe/nshot/`，`configs/round3_nshot.yaml`，`scripts/run_round3_nshot.py`，`scripts/analyze_round3_nshot.py`
- 运行：`runs/round3_nshot/`（唯一新目录；含 Jacobian `.npy`、`decisions.json`）
- 报告：`ROUND3_NSHOT_PROTOCOL.md`，`NSHOT_PATHWAY_AUDIT.md`，`ROUND3_NSHOT_RESULTS.md`，`STORYLINE_V3_NSHOT.md`
- 数学更正：`MATHEMATICAL_FRAMEWORK.md` 文末第三轮不可辨识 / 敏感≠定标

## 保留未覆盖

`runs/{evidence_audit,local_pilot_control,local_pilot_control_v2,mechanism_stress,mechanism_stress_v2,application_pilot,conflict_diagnosis_64shot,round2_mechanisms,application_pilot_r2}/`

## 明确不做

不自动下载大模型、不升级依赖、不启动远程/GPU 大作业、不读 DLD1、不 commit/push、不把 Ridge 结果写成 TabPFN。
