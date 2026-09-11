#!/usr/bin/env python3
"""Regime-split read of the frozen feature-perturbation reports. No GPU."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[4]
EXPLORATION = (
    REPO
    / "workspace/xudongran/experiments/tabpfn_feature_mechanism/reports/exploration_v1"
)
ALIGNMENT = (
    REPO
    / "workspace/xudongran/experiments/tfm_next_step_validation"
    / "01_tfm_optiprime_pseudorate_alignment/reports/alignment_v1"
)
DEFAULT_OUT = Path(__file__).resolve().parent / "reports" / "regime_v1"

CELL_META = {
    "A549": {
        "regime": "epithelial_adherent",
        "species": "human",
        "optiprime_spec": "exact_released",
    },
    "HeLa": {
        "regime": "epithelial_adherent",
        "species": "human",
        "optiprime_spec": "exact_released",
    },
    "K562": {
        "regime": "high_mae_geometry",
        "species": "human",
        "optiprime_spec": "exact_released",
    },
    "mouse_hepatocyte_in_vivo": {
        "regime": "high_mae_geometry",
        "species": "mouse",
        "optiprime_spec": "out_of_spec_hela_default",
    },
}

REGIME_LABEL = {
    "epithelial_adherent": "HeLa / A549（贴壁上皮）",
    "high_mae_geometry": "K562 / 小鼠肝 in vivo",
}


def load_inputs() -> dict[str, pd.DataFrame]:
    groups = pd.read_parquet(EXPLORATION / "cell_group_effects.parquet")
    pairs = pd.read_parquet(EXPLORATION / "cell_pair_interactions.parquet")
    geometry = pd.read_csv(EXPLORATION / "design_geometry_edit_type_control.csv")
    pair_edit = pd.read_csv(EXPLORATION / "design_pair_edit_type_control.csv")
    alignment = pd.read_csv(ALIGNMENT / "cell_group_efficiency_alignment.csv")
    alignment_exact = pd.read_csv(ALIGNMENT / "group_efficiency_alignment.csv")
    alignment_all = pd.read_csv(ALIGNMENT / "all_context_group_efficiency_alignment.csv")
    return {
        "groups": _annotate(groups),
        "pairs": _annotate(pairs),
        "geometry": _annotate(geometry),
        "pair_edit": _annotate(pair_edit),
        "alignment": _annotate(alignment),
        "alignment_exact": alignment_exact,
        "alignment_all": alignment_all,
    }


def _annotate(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    meta = out["cell"].map(CELL_META)
    if meta.isna().any():
        unknown = sorted(out.loc[meta.isna(), "cell"].astype(str).unique())
        raise ValueError(f"unknown cell in published table: {unknown}")
    out["regime"] = [item["regime"] for item in meta]
    out["species"] = [item["species"] for item in meta]
    out["optiprime_spec"] = [item["optiprime_spec"] for item in meta]
    out["regime_label"] = out["regime"].map(REGIME_LABEL)
    return out


def relative_coefficients(groups: pd.DataFrame) -> pd.DataFrame:
    out = groups.copy()
    out["effect_over_mae"] = out["mean_absolute_effect"] / out["baseline_mae"]
    out["median_over_mae"] = out["median_absolute_effect"] / out["baseline_mae"]
    out["effect_pp"] = 100.0 * out["mean_absolute_effect"]
    out["median_pp"] = 100.0 * out["median_absolute_effect"]
    out["rank_by_effect"] = out.groupby("cell")["mean_absolute_effect"].rank(
        ascending=False, method="min"
    )
    out["rank_by_spearman_drop"] = out.groupby("cell")["spearman_drop"].rank(
        ascending=False, method="min"
    )
    out["rank_by_effect_over_mae"] = out.groupby("cell")["effect_over_mae"].rank(
        ascending=False, method="min"
    )
    return out.sort_values(["regime", "cell", "rank_by_effect_over_mae"])


def regime_group_effects(relative: pd.DataFrame) -> pd.DataFrame:
    keys = ["regime", "regime_label", "group"]
    agg = (
        relative.groupby(keys, as_index=False)
        .agg(
            n_cells=("cell", "nunique"),
            mean_absolute_effect=("mean_absolute_effect", "mean"),
            median_absolute_effect=("median_absolute_effect", "mean"),
            mean_spearman_drop=("spearman_drop", "mean"),
            mean_effect_over_mae=("effect_over_mae", "mean"),
            mean_median_over_mae=("median_over_mae", "mean"),
            mean_baseline_mae=("baseline_mae", "mean"),
            mean_baseline_spearman=("baseline_spearman", "mean"),
        )
        .sort_values(["regime", "mean_effect_over_mae"], ascending=[True, False])
    )
    agg["rank_by_effect"] = agg.groupby("regime")["mean_absolute_effect"].rank(
        ascending=False, method="min"
    )
    agg["rank_by_spearman_drop"] = agg.groupby("regime")["mean_spearman_drop"].rank(
        ascending=False, method="min"
    )
    agg["rank_by_effect_over_mae"] = agg.groupby("regime")["mean_effect_over_mae"].rank(
        ascending=False, method="min"
    )
    return agg


def same_edit_type_geometry(groups: pd.DataFrame, geometry: pd.DataFrame) -> pd.DataFrame:
    same = geometry.loc[geometry["same_edit_type"]].set_index("cell")
    cross = geometry.loc[~geometry["same_edit_type"]].set_index("cell")
    rows = []
    for cell, cell_groups in groups.groupby("cell"):
        ranked = cell_groups.sort_values("mean_absolute_effect", ascending=False)
        leader = ranked.iloc[0]
        spacer = cell_groups.loc[cell_groups["group"] == "spacer_and_local_sequence"].iloc[0]
        extension = cell_groups.loc[cell_groups["group"] == "extension_composition"].iloc[0]
        same_effect = float(same.loc[cell, "mean_absolute_effect"])
        cross_effect = float(cross.loc[cell, "mean_absolute_effect"])
        competitors = {
            "spacer_and_local_sequence": float(spacer["mean_absolute_effect"]),
            "extension_composition": float(extension["mean_absolute_effect"]),
        }
        competitor_name, competitor_effect = max(competitors.items(), key=lambda item: item[1])
        still_first = same_effect > competitor_effect
        rows.append(
            {
                "cell": cell,
                "regime": CELL_META[cell]["regime"],
                "regime_label": REGIME_LABEL[CELL_META[cell]["regime"]],
                "species": CELL_META[cell]["species"],
                "baseline_leader": leader["group"],
                "baseline_geometry_effect": float(
                    cell_groups.loc[cell_groups["group"] == "design_geometry", "mean_absolute_effect"].iloc[0]
                ),
                "same_edit_type_geometry_effect": same_effect,
                "cross_edit_type_geometry_effect": cross_effect,
                "inflation_cross_over_same": cross_effect / same_effect,
                "same_edit_type_donor_rows": int(same.loc[cell, "donor_rows"]),
                "same_edit_type_queries": int(same.loc[cell, "unique_queries"]),
                "strongest_other_group": competitor_name,
                "strongest_other_effect": competitor_effect,
                "geometry_still_first_if_same_edit_only": still_first,
                "same_edit_type_geometry_pp": 100.0 * same_effect,
                "cross_edit_type_geometry_pp": 100.0 * cross_effect,
            }
        )
    return pd.DataFrame(rows).sort_values(["regime", "cell"])


def alignment_spec(alignment: pd.DataFrame, exact: pd.DataFrame, all_context: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row in alignment.itertuples(index=False):
        rows.append(
            {
                "scope": "per_cell",
                "cell": row.cell,
                "regime": row.regime,
                "species": row.species,
                "optiprime_spec": row.optiprime_spec,
                "group": row.group,
                "n": int(row.n),
                "spearman": float(row.spearman),
                "spearman_ci_low": float(row.spearman_ci_low),
                "spearman_ci_high": float(row.spearman_ci_high),
                "usable_in_primary_claim": row.optiprime_spec == "exact_released",
            }
        )
    for scope, frame, spec, usable in (
        ("exact_released_pooled", exact, "exact_released", True),
        ("all_context_includes_mouse", all_context, "mixed_includes_out_of_spec", False),
    ):
        for row in frame.itertuples(index=False):
            rows.append(
                {
                    "scope": scope,
                    "cell": "",
                    "regime": "",
                    "species": "",
                    "optiprime_spec": spec,
                    "group": row.group,
                    "n": int(row.n),
                    "spearman": float(row.spearman),
                    "spearman_ci_low": float(row.spearman_ci_low),
                    "spearman_ci_high": float(row.spearman_ci_high),
                    "usable_in_primary_claim": usable,
                }
            )
    epithelial = alignment.loc[
        (alignment["regime"] == "epithelial_adherent")
        & (alignment["optiprime_spec"] == "exact_released")
    ]
    human_exact = alignment.loc[alignment["optiprime_spec"] == "exact_released"]
    for scope, frame in (
        ("epithelial_equal_cell", epithelial),
        ("human_exact_equal_cell", human_exact),
    ):
        for group, sub in frame.groupby("group"):
            rows.append(
                {
                    "scope": scope,
                    "cell": "",
                    "regime": "epithelial_adherent" if scope.startswith("epithelial") else "human_exact",
                    "species": "human",
                    "optiprime_spec": "exact_released",
                    "group": group,
                    "n": int(sub["n"].sum()),
                    "spearman": float(sub["spearman"].mean()),
                    "spearman_ci_low": float("nan"),
                    "spearman_ci_high": float("nan"),
                    "usable_in_primary_claim": True,
                }
            )
    return pd.DataFrame(rows)


def regime_pairs(pairs: pd.DataFrame) -> pd.DataFrame:
    top = (
        pairs.sort_values(["cell", "rank_within_cell"])
        .groupby("cell", as_index=False)
        .head(1)[
            [
                "cell",
                "regime",
                "regime_label",
                "group_a",
                "group_b",
                "mean_absolute_synergy",
                "double_perturbation_spearman_drop",
            ]
        ]
    )
    return top.sort_values(["regime", "cell"])


def write_outputs(output_dir: Path, tables: dict[str, pd.DataFrame]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(output_dir / f"{name}.csv", index=False)
    relative = tables["relative_coefficients"]
    regimes = tables["regime_group_effects"]
    geometry = tables["same_edit_type_geometry"]
    alignment = tables["alignment_spec_status"]
    pairs = tables["regime_top_pairs"]
    manifest = {
        "analysis": "feature_perturbation_regimes",
        "version": 1,
        "not_a_species_comparison": True,
        "prediction_std_available": False,
        "prediction_std_reason": "per-query predictions live in gitignored runs/ and are not on this machine",
        "sources": {
            "exploration": str(EXPLORATION.relative_to(REPO)),
            "alignment": str(ALIGNMENT.relative_to(REPO)),
        },
        "regimes": REGIME_LABEL,
        "cells": CELL_META,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (output_dir / "RESULTS.md").write_text(
        _markdown(relative, regimes, geometry, alignment, pairs),
        encoding="utf-8",
    )


def _markdown(
    relative: pd.DataFrame,
    regimes: pd.DataFrame,
    geometry: pd.DataFrame,
    alignment: pd.DataFrame,
    pairs: pd.DataFrame,
) -> str:
    lines = [
        "# 特征扰动：工况分层，而不是物种比较",
        "",
        "只读已发表的 `exploration_v1` 与 `alignment_v1` 汇总表。没有重跑 TabPFN，也没有改扰动协议。",
        "",
        "**不要写成人和小鼠的差异。** 小鼠只有体内肝细胞一个条件，和物种、器官、in vivo 叠在一起。K562 是人的，扰动谱更像小鼠肝。",
        "",
        "## 1. 两种工况",
        "",
        "| 工况 | 细胞 | 基线 Spearman | 基线 MAE | 排序最怕换谁 | 最强交互 |",
        "|---|---|---:|---:|---|---|",
    ]
    for cell in ("A549", "HeLa", "K562", "mouse_hepatocyte_in_vivo"):
        cell_rows = relative.loc[relative["cell"] == cell]
        lead = cell_rows.sort_values("spearman_drop", ascending=False).iloc[0]
        pair = pairs.loc[pairs["cell"] == cell].iloc[0]
        base = cell_rows.iloc[0]
        lines.append(
            "| {regime} | {cell} | {spearman:.3f} | {mae:.3f} | {group} (drop {drop:.3f}) | {a} × {b} |".format(
                regime=base["regime_label"],
                cell=cell,
                spearman=base["baseline_spearman"],
                mae=base["baseline_mae"],
                group=lead["group"],
                drop=lead["spearman_drop"],
                a=pair["group_a"],
                b=pair["group_b"],
            )
        )
    lines.extend(
        [
            "",
            "等权平均后的组排名：",
            "",
            "| 工况 | 按 Δŷ/MAE 第 1 | 按 Spearman 下降第 1 | 几何 Δŷ/MAE | spacer Δŷ/MAE |",
            "|---|---|---|---:|---:|",
        ]
    )
    for regime in ("epithelial_adherent", "high_mae_geometry"):
        sub = regimes.loc[regimes["regime"] == regime]
        by_rel = sub.sort_values("rank_by_effect_over_mae").iloc[0]
        by_drop = sub.sort_values("rank_by_spearman_drop").iloc[0]
        geom = sub.loc[sub["group"] == "design_geometry"].iloc[0]
        spacer = sub.loc[sub["group"] == "spacer_and_local_sequence"].iloc[0]
        lines.append(
            f"| {REGIME_LABEL[regime]} | {by_rel['group']} | {by_drop['group']} | {geom['mean_effect_over_mae']:.2f} | {spacer['mean_effect_over_mae']:.2f} |"
        )
    lines.extend(
        [
            "",
            "## 2. 同编辑类型后，几何还是不是第一",
            "",
            "其他组没有同编辑类型过滤，所以这是「只把几何换成干净 donor」的保守重排名，不是六组都重做。",
            "",
            "| 细胞 | 原来的几何 (pp) | 同类型 (pp) | 跨类型 (pp) | 跨/同 | 同类型后是否仍第一 | 被谁压过 |",
            "|---|---:|---:|---:|---:|---|---|",
        ]
    )
    for row in geometry.itertuples(index=False):
        still = "是" if row.geometry_still_first_if_same_edit_only else "否，spacer 仍更大"
        if row.cell in {"K562", "mouse_hepatocyte_in_vivo"} and row.geometry_still_first_if_same_edit_only:
            still = "是，但差距缩小"
        lines.append(
            "| {cell} | {base:.2f} | {same:.2f} | {cross:.2f} | {ratio:.2f} | {still} | {other} |".format(
                cell=row.cell,
                base=100 * row.baseline_geometry_effect,
                same=row.same_edit_type_geometry_pp,
                cross=row.cross_edit_type_geometry_pp,
                ratio=row.inflation_cross_over_same,
                still=still,
                other=row.strongest_other_group,
            )
        )
    mouse_spacer = alignment.loc[
        (alignment["scope"] == "per_cell")
        & (alignment["cell"] == "mouse_hepatocyte_in_vivo")
        & (alignment["group"] == "spacer_and_local_sequence")
    ].iloc[0]
    exact_spacer = alignment.loc[
        (alignment["scope"] == "exact_released_pooled")
        & (alignment["group"] == "spacer_and_local_sequence")
    ].iloc[0]
    all_spacer = alignment.loc[
        (alignment["scope"] == "all_context_includes_mouse")
        & (alignment["group"] == "spacer_and_local_sequence")
    ].iloc[0]
    epi_spacer = alignment.loc[
        (alignment["scope"] == "epithelial_equal_cell")
        & (alignment["group"] == "spacer_and_local_sequence")
    ].iloc[0]
    lines.extend(
        [
            "",
            "## 3. 相对系数：Δŷ / MAE",
            "",
            "逐 query 预测标准差不在本机（`runs/` 被 gitignore）。跨细胞比较用基线 MAE 做分母。",
            "",
            "| 细胞 | spacer Δŷ/MAE | 几何 Δŷ/MAE | spacer Spearman 下降 | 几何 Spearman 下降 |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for cell in ("A549", "HeLa", "K562", "mouse_hepatocyte_in_vivo"):
        sub = relative.loc[relative["cell"] == cell]
        spacer = sub.loc[sub["group"] == "spacer_and_local_sequence"].iloc[0]
        geom = sub.loc[sub["group"] == "design_geometry"].iloc[0]
        lines.append(
            f"| {cell} | {spacer['effect_over_mae']:.2f} | {geom['effect_over_mae']:.2f} | {spacer['spearman_drop']:.3f} | {geom['spearman_drop']:.3f} |"
        )
    lines.extend(
        [
            "",
            "## 4. OptiPrime 对齐：小鼠标成 out-of-spec",
            "",
            "官方发布权重对 A549 / HeLa / K562 有精确条件。小鼠肝用的是 HeLa 默认组，**不能进主声明**。",
            "",
            f"- 精确条件、按配对汇总的 spacer ρ = **{exact_spacer['spearman']:.3f}**（n={int(exact_spacer['n'])}）。这是 01 号实验已经发表的主数字。",
            f"- HeLa / A549 等权平均 spacer ρ = **{epi_spacer['spearman']:.3f}**。",
            f"- 把小鼠加进 all-context 后，spacer ρ 掉到 **{all_spacer['spearman']:.3f}**。这是稀释，不是新发现。",
            f"- 小鼠单独 spacer ρ = **{mouse_spacer['spearman']:.3f}**［{mouse_spacer['spearman_ci_low']:.3f}, {mouse_spacer['spearman_ci_high']:.3f}］。区间贴着 0，且条件错配，不能写成「小鼠不用 spacer」。",
            "",
            "| 范围 | 组 | ρ | 能否写进主声明 |",
            "|---|---|---:|---|",
        ]
    )
    shown = alignment.loc[
        alignment["scope"].isin(
            [
                "per_cell",
                "exact_released_pooled",
                "all_context_includes_mouse",
                "epithelial_equal_cell",
            ]
        )
        & alignment["group"].isin(
            ["spacer_and_local_sequence", "design_geometry", "extension_composition"]
        )
    ]
    for row in shown.itertuples(index=False):
        label = row.cell or row.scope
        usable = "是" if row.usable_in_primary_claim else "否"
        lines.append(f"| {label} | {row.group} | {row.spearman:.3f} | {usable} |")
    lines.extend(
        [
            "",
            "## 解释边界",
            "",
            "- 主假设如果跟湿实验细胞走，应写 HeLa / A549 的 spacer，而不是四细胞宏平均后的几何。",
            "- K562 / 小鼠混用 donor 时几何是 16–17 pp；只留同编辑类型后降到 10.0 / 11.9 pp，跨类型会再胀到约 22 pp。清洗后仍比上皮大，但不是原来那个表象。",
            "- 没有做 06 残差化。同编辑类型只清洗了几何组。",
            "- 没有把扰动系数写进排序或 BO。变大不等于机制更真。",
            "",
        ]
    )
    return "\n".join(lines)


def run(output_dir: Path) -> dict[str, pd.DataFrame]:
    raw = load_inputs()
    relative = relative_coefficients(raw["groups"])
    tables = {
        "relative_coefficients": relative,
        "regime_group_effects": regime_group_effects(relative),
        "same_edit_type_geometry": same_edit_type_geometry(raw["groups"], raw["geometry"]),
        "alignment_spec_status": alignment_spec(
            raw["alignment"], raw["alignment_exact"], raw["alignment_all"]
        ),
        "regime_top_pairs": regime_pairs(raw["pairs"]),
    }
    write_outputs(output_dir, tables)
    return tables


def main() -> int:
    parser = argparse.ArgumentParser(description="Regime-split feature-perturbation analysis")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    run(args.output_dir)
    print(f"wrote {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
