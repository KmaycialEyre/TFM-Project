from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import json
import sys
from pathlib import Path

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
sys.path.insert(0, str(ROOT))

from unipe.paths import experiment_path


def _md_table(rows: list[dict], columns: list[str]) -> str:
    header = "| " + " | ".join(columns) + " |"
    sep = "| " + " | ".join("---" for _ in columns) + " |"
    body = []
    for row in rows:
        body.append("| " + " | ".join(_cell(row.get(col)) for col in columns) + " |")
    return "\n".join([header, sep, *body])


def _cell(value) -> str:
    if value is None:
        return ""
    text = str(value).replace("\n", " ")
    return text.replace("|", "/")


def main() -> None:
    audit = json.loads((experiment_path("runs", "evidence_audit", "audit.json")).read_text())
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    cross = audit["cross_literature_64"]
    formal = audit["formal_v1"]
    opt = audit["optiprime"]
    claims = audit["claims"]
    evidence = f"""# 证据审计

生成自 `runs/evidence_audit/audit.json`。数字来自已有机器可读结果的重算，或明确标为无法独立重算。
Git：`{audit['git']['commit_short']}` dirty={audit['git']['dirty']}。

## 数据与特征

- 统一包 {audit['domains']['package']} {audit['domains']['package_version']}。
- 标签单位：{audit['domains']['label_unit']}。
- 本机宽表未物化：`wide_table_locally_present={audit['domains']['wide_table_locally_present']}`。
- `source_study` 在 never_features 中；新域条件化只能作为可消融实验，不能偷加进正式 F1。
- 实验室/年代：无真实字段，不从 study 名猜测。
- DLD1 在审计细胞计数中出现，但本实验 fail-closed，不读其效率标签、不用其选方法。

## Claim-to-evidence

{_md_table(claims, ['claim', 'status', 'evidence', 'protocol'])}

## 跨文献 64-shot（已有 TabPFN3 结果重算）

源：DeepPrime HEK293T PE2。目标：PRIDICT2 HEK293T PE2。B=1000，N=20000，k=64，共享位点排除。
target-only Spearman 均值 {cross['recomputed']['target_only']['spearman']['mean']:.4f}；
混合源 {cross['recomputed']['in_context_policy']['spearman']['mean']:.4f}。
V_MAE={cross['V_mae']:.4f}，V_neg_spearman={cross['V_neg_spearman']:.4f}（负值表示加入源域提高风险）。
与报告核对：{cross['matches_report']}。

## 跨细胞 formal_v1（汇总重算）

Policy vs random 宏平均差 {formal['policy_minus_random']:.4f}。发布 ranking 与 per_run 重算最大绝对差 {formal['max_abs_diff_vs_published_ranking']:.6g}。
B_policy=1000，B_random=8023，不能解释为纯检索消融。逐行预测不在本机。

## 应用资产

- OptiPrime 179 组：cheap Top-K 强于 BO={opt['cheap_topk_stronger_than_bo']}；多设计类别组 {opt['groups_with_multiple_design_categories']}；特征碰撞组 {opt['groups_with_feature_collisions']}。不是同 intended edit。
- A549：{audit['a549']['n_edits']} 个编辑，每编辑候选数 {audit['a549']['candidates_per_edit_values']}，全零 {audit['a549']['all_zero_edits']}。
- 真实 Sousa：16 个 16HBE 条件，细胞+递送联合变化，单任务。
- `cheap_to_expensive_optimization` 的 CFTR 贵细胞标签是公式，不是正式 Sousa/TabPFN3 结果。
"""
    (reports / "EVIDENCE_AUDIT.md").write_text(evidence, encoding="utf-8")
    print("wrote reports/EVIDENCE_AUDIT.md")


if __name__ == "__main__":
    main()
