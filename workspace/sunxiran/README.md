# sunxiran 工作区

用于孙希然负责的实验、分析和记录。新增内容请在本文件中维护入口说明。

## 入口

- `reports/THESIS_PIVOT.md`：2026-09-08 立意转向工作稿。主问题从「跨细胞 64-shot 排序」改为「同编辑下便宜细胞先验 + 贵细胞少轮 BO」。联邦学习只作口头比喻，不进方法名。
- `reports/EXPENSIVE_CELL_DATA_SEARCH.md`：原代 / iPSC / 类器官 PE 数据检索口径。
- `reports/EXPENSIVE_CELL_PAPERS.md`：带 pegRNA 序列和效率的贵细胞论文清单。先读 Sousa 2024、OptiPrime SI、Bulcaen 2024、Bonnycastle 2024。
- `data/expensive_cell_pe/`：上述论文补充表的本地副本（未进统一大表）。下载状态见 `data/expensive_cell_pe/manifest.json`。Bonnycastle Table S2 已下（docx）。
- `presentations/tfm_pe_teacher_report_20260818/`：给老师讲竞赛方案的 PPT（Prime Editing / TFM pegRNA 排序）。成品在 `output/TFM_PrimeEditing_教师汇报_竞赛方案.pptx`。每张图的讲解见 `presentations/tfm_pe_teacher_report_20260818/每图说明.md`。
- `experiments/in_silico_bo/`：多轮 BO 的历史数据回放（不是湿实验）。别人接手先读 `experiments/in_silico_bo/HANDOFF.md`。演示：`python workspace/sunxiran/experiments/in_silico_bo/run_replay.py --demo`。
- `experiments/feature_perturbation_regimes/`：特征扰动按工况分层（HeLa/A549 vs K562/小鼠肝），不是人鼠比较。`python workspace/sunxiran/experiments/feature_perturbation_regimes/analyze.py`。证据阶梯、生物原理和「不要把毛系数做大」见 `experiments/feature_perturbation_regimes/reports/regime_v1/EVIDENCE_MEMO.md`。
- `experiments/unipe_domain_unification/`：异质知识统一、域冲突与成本不对称。先读 `STATUS.md`。第一轮 `reports/RESULTS.md`；第二轮 `ROUND2_RESULTS.md`、`STORYLINE_V2.md`；第三轮 n-shot 域绑定 `ROUND3_NSHOT_RESULTS.md`、`STORYLINE_V3_NSHOT.md`。本机入口用 `aipy` 跑 `scripts/run_tests.py`、`run_round3_nshot.py`（官方 TabPFN，禁止下载）。ExtraTrees 试点不是 TabPFN。不要覆盖旧 `runs/`。
