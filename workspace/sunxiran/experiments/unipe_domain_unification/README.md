# UniPE：异质知识统一、域冲突与成本不对称

独立实验目录。不修改成熟主流水线，不覆盖旧实验，不读取 DLD1 标签。

**UniPE 是 unify 的方法。** 目标是判断哪些规律能跨研究/实验室/时代/细胞共享，哪些差异必须保留。便宜细胞到贵细胞是高价值应用，不是方法定义。不预设 BO 必胜。

## 运行入口

环境：本机 `/Users/sunxiran/bin/aipy`（`ai_env_1`，含 sklearn/pandas）。不要用系统 Python。

```bash
cd /Users/sunxiran/meeeee/research/tfmgeneedit
EXP=workspace/sunxiran/experiments/unipe_domain_unification
export PYTHONPATH=$EXP

/Users/sunxiran/bin/aipy $EXP/scripts/run_tests.py
/Users/sunxiran/bin/aipy $EXP/scripts/run_audit.py
/Users/sunxiran/bin/aipy $EXP/scripts/run_pilot.py
/Users/sunxiran/bin/aipy $EXP/scripts/run_mechanisms.py
/Users/sunxiran/bin/aipy $EXP/scripts/run_application.py
/Users/sunxiran/bin/aipy $EXP/scripts/write_reports.py
# Round 2 (writes new run dirs only)
/Users/sunxiran/bin/aipy $EXP/scripts/run_diagnosis.py
/Users/sunxiran/bin/aipy $EXP/scripts/run_application_r2.py
/Users/sunxiran/bin/aipy $EXP/scripts/run_round2.py
# Round 3 n-shot domain binding (official local TabPFN; no download)
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_XET=1 \
  /Users/sunxiran/bin/aipy $EXP/scripts/run_round3_nshot.py
/Users/sunxiran/bin/aipy $EXP/scripts/analyze_round3_nshot.py
```

本地 ExtraTrees/Ridge 结果的科学类别是 `engineering_not_tabpfn3`。不得用它们回答 TabPFN 是否理解域偏移。第三轮正式表来自本机 `tabpfn==8.0.8` 与已缓存权重。

## 当前完成范围

A→E 的本机最小闭环已落地。第二轮完成验收修复、跨文献逐行冲突诊断、开发/评估种子分离的机制实验。第三轮在合成输入上跑了官方 TabPFN 的 n-shot 域绑定：无标记拼接对 shot 敏感但不自发定标；query-relative 标记才切换目标函数。完整说明见 `STATUS.md`、`reports/RESULTS.md`（第一轮历史）、`reports/ROUND2_RESULTS.md`、`reports/STORYLINE_V2.md`、`reports/ROUND3_NSHOT_RESULTS.md`、`reports/STORYLINE_V3_NSHOT.md`。

跨文献负迁移（0.7407 vs 0.6785）仍是已有 TabPFN3 发现集再分析。Sousa 上新方法仍未赢过 cheap Top-K。不要覆盖旧 `runs/`。
