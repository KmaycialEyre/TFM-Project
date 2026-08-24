#!/usr/bin/env python
"""Generate Nature-style figures from published experiment summaries.

Backend: Python / matplotlib only.
Run with the `base` Miniforge environment:
    /opt/homebrew/Caskroom/miniforge/base/bin/python workspace/xudongran/scripts/make_nature_figures.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd

# ── MANDATORY editable-text settings ──────────────────────────────────────────
mpl.use("Agg")
mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans", "Liberation Sans"]
mpl.rcParams["svg.fonttype"] = "none"   # text stays editable in SVG
mpl.rcParams["pdf.fonttype"] = 42       # text stays editable in PDF
mpl.rcParams["font.size"] = 6.5
mpl.rcParams["axes.spines.right"] = False
mpl.rcParams["axes.spines.top"] = False
mpl.rcParams["axes.linewidth"] = 0.6
mpl.rcParams["xtick.major.width"] = 0.6
mpl.rcParams["ytick.major.width"] = 0.6
mpl.rcParams["legend.frameon"] = False
mpl.rcParams["axes.grid"] = False
mpl.rcParams["figure.facecolor"] = "white"
mpl.rcParams["savefig.facecolor"] = "white"

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "workspace" / "xudongran" / "experiments"
OUT = ROOT / "workspace" / "xudongran" / "reports" / "figures"
SRC = OUT / "source_data"
OUT.mkdir(parents=True, exist_ok=True)
SRC.mkdir(parents=True, exist_ok=True)

# ── Colour vocabulary (reused across panels) ─────────────────────────────────
C = {
    "blue_main": "#0F4D92",
    "blue_secondary": "#3775BA",
    "blue_soft": "#AFC7E8",
    "blue_tint": "#E8F0F9",
    "teal": "#42949E",
    "violet": "#9A4D8E",
    "orange": "#E28E2C",
    "grey": "#8A8A8A",
    "grey_light": "#C9C9C9",
    "red": "#B64342",
    "red_soft": "#E9A6A1",
    "green": "#2E9E44",
    "neutral_dark": "#4D4D4D",
    "neutral_black": "#272727",
}

MODEL_LABELS = {
    "tabpfn3_policy_per_query_ctx1000": "TabPFN3 + PolicyContext",
    "tabpfn3_random": "TabPFN3 + random context",
    "xgboost": "XGBoost",
    "deepprime": "DeepPrime-F1 (adapted)",
    "pridict2_74bp": "PRIDICT2-74bp (adapted)",
    "mlp": "MLP",
    "oped": "OPED (adapted)",
}
MODEL_SHORT = {
    "tabpfn3_policy_per_query_ctx1000": "TabPFN3-Policy",
    "tabpfn3_random": "TabPFN3-random",
    "xgboost": "XGBoost",
    "deepprime": "DeepPrime-F1",
    "pridict2_74bp": "PRIDICT2-74bp",
    "mlp": "MLP",
    "oped": "OPED",
}
MODEL_COLORS = {
    "tabpfn3_policy_per_query_ctx1000": C["blue_main"],
    "tabpfn3_random": C["blue_soft"],
    "xgboost": C["teal"],
    "deepprime": C["violet"],
    "pridict2_74bp": C["orange"],
    "mlp": C["grey"],
    "oped": C["grey_light"],
}

CELL_ORDER = [
    "A549",
    "HCT116",
    "HeLa",
    "K562",
    "K562-MLH1dn",
    "MDA-MB-231",
    "NIH3T3",
    "mouse_hepatocyte_in_vivo",
]
CELL_SHORT = {
    "mouse_hepatocyte_in_vivo": "mouse hep. in vivo",
    "K562-MLH1dn": "K562-MLH1dn",
}

GROUP_LABELS = {
    "design_geometry": "Design geometry",
    "spacer_and_local_sequence": "Spacer & local sequence",
    "extension_composition": "Extension composition",
    "thermodynamics": "Thermodynamics",
    "termination_risk": "Termination risk",
    "rna_structure": "RNA structure",
}
GROUP_COLORS = {
    "design_geometry": C["blue_main"],
    "spacer_and_local_sequence": C["blue_secondary"],
    "extension_composition": C["blue_soft"],
    "thermodynamics": C["grey"],
    "termination_risk": C["grey_light"],
    "rna_structure": C["grey_light"],
}

INTERVENTION_LABELS = {
    "A_pbs_thermal": "A: PBS thermal stability",
    "B_rtt_structure": "B: RTT structural axis",
    "C_extension_availability": "C: extension RNA availability",
    "D_edit_geometry": "D: edit geometry",
}
INTERVENTION_COLORS = {
    "A_pbs_thermal": C["blue_main"],
    "B_rtt_structure": C["teal"],
    "C_extension_availability": C["orange"],
    "D_edit_geometry": C["red"],
}


def save_pub(fig, stem: str) -> None:
    fig.savefig(OUT / f"{stem}.svg", bbox_inches="tight")
    fig.savefig(OUT / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(
        OUT / f"{stem}.tiff", dpi=600, bbox_inches="tight",
        pil_kwargs={"compression": "tiff_lzw"},
    )
    fig.savefig(OUT / f"{stem}.png", dpi=350, bbox_inches="tight")
    print("saved", stem)


def panel_label(ax, label: str, x: float = -0.08, y: float = 1.04) -> None:
    ax.text(
        x, y, label, transform=ax.transAxes, fontsize=8, fontweight="bold",
        color=C["neutral_black"], ha="left", va="bottom",
    )


def to_source(df: pd.DataFrame, name: str) -> None:
    df.to_csv(SRC / name, index=False)


# ═════════════════════════════════════════════════════════════════════════════
# Figure 1 — cross-cell benchmark, official weights, external OptiPrime check
# ═════════════════════════════════════════════════════════════════════════════
def make_figure1() -> None:
    formal = EXP / "hek293t_cross_cell_adaptation" / "reports" / "formal_v1"
    per_cell = pd.read_csv(formal / "main_experiment" / "per_cell_metrics.csv")
    ranking = pd.read_csv(formal / "main_experiment" / "ranking.csv")
    main = per_cell[per_cell["cell"] != "HepG2"].copy()
    to_source(main, "fig1_panel_a_main_experiment_per_cell.csv")

    # ---- panel a: macro ranking with per-cell spread ----
    # Nature double-column width.  The original 154-mm canvas made the three
    # lower panels compete for horizontal space, so long tick labels spilled
    # into neighbouring axes.
    fig = plt.figure(figsize=(183 / 25.4, 122 / 25.4))
    gs = fig.add_gridspec(
        2, 3, height_ratios=[0.82, 1.00], width_ratios=[1.15, 0.94, 1.04],
        hspace=0.52, wspace=0.72,
        left=0.070, right=0.985, top=0.925, bottom=0.105,
    )
    ax_a = fig.add_subplot(gs[0, :])
    order = list(ranking["model"])
    macro = ranking.set_index("model")["spearman"].to_dict()
    ypos = np.arange(len(order), dtype=float)
    rng = np.random.default_rng(1)
    for y, model in zip(ypos, order):
        vals = main[main["model"] == model]["spearman"].to_numpy()
        if model == "tabpfn3_policy_per_query_ctx1000":
            ax_a.axhspan(y - 0.38, y + 0.38, color=C["blue_tint"], zorder=0)
        ax_a.scatter(
            vals, np.full_like(vals, y, dtype=float) + rng.normal(0, 0.025, len(vals)),
            s=8, color=C["grey_light"], alpha=0.75, linewidths=0, zorder=2,
        )
        ax_a.scatter(
            [macro[model]], [y], s=46, marker="D", color=MODEL_COLORS[model],
            edgecolor=C["neutral_black"], linewidth=0.6, zorder=3,
        )
        ax_a.text(
            macro[model] + 0.006, y, f"{macro[model]:.3f}", va="center", ha="left",
            fontsize=6.2, color=C["neutral_black"],
        )
    ax_a.set_yticks(ypos)
    ax_a.set_yticklabels([MODEL_LABELS[m] for m in order])
    ax_a.invert_yaxis()
    ax_a.set_xlim(0.46, 0.86)
    ax_a.set_xlabel(
        "Mean Spearman across eight target cells\n(points: individual cells; diamonds: eight-cell macro mean)"
    )
    ax_a.set_xticks([0.5, 0.6, 0.7, 0.8])
    ax_a.set_title(
        "Performance across eight target cells", loc="left", pad=4,
        fontsize=6.8, fontweight="bold",
    )
    panel_label(ax_a, "a", x=-0.08, y=1.07)

    # ---- panel b: per-cell heatmap ----
    ax_b = fig.add_subplot(gs[1, 0])
    pivot = main.pivot(index="cell", columns="model", values="spearman").loc[CELL_ORDER, order]
    to_source(pivot.reset_index().rename_axis(None, axis=1), "fig1_panel_b_per_cell_spearman.csv")
    im = ax_b.imshow(pivot.to_numpy(), cmap="Blues", vmin=0.55, vmax=0.95, aspect="auto")
    ax_b.set_xticks(np.arange(len(order)))
    heatmap_labels = {
        "tabpfn3_policy_per_query_ctx1000": "TabPFN3\nPolicy",
        "tabpfn3_random": "TabPFN3\nrandom",
        "xgboost": "XGBoost",
        "deepprime": "DeepPrime\nF1",
        "pridict2_74bp": "PRIDICT2\n74 bp",
        "mlp": "MLP",
        "oped": "OPED",
    }
    ax_b.set_xticklabels(
        [heatmap_labels[m] for m in order], rotation=42, ha="right",
        rotation_mode="anchor", fontsize=4.8, linespacing=0.9,
    )
    ax_b.set_yticks(np.arange(len(CELL_ORDER)))
    ax_b.set_yticklabels([CELL_SHORT.get(c, c) for c in CELL_ORDER])
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            val = pivot.iloc[i, j]
            ax_b.text(
                j, i, f"{val:.2f}", ha="center", va="center", fontsize=5.1,
                color="white" if val > 0.78 else C["neutral_black"],
            )
    j_policy = order.index("tabpfn3_policy_per_query_ctx1000")
    ax_b.add_patch(
        plt.Rectangle(
            (j_policy - 0.5, -0.5), 1, pivot.shape[0],
            fill=False, edgecolor=C["blue_main"], linewidth=1.4,
        )
    )
    cb = fig.colorbar(im, ax=ax_b, fraction=0.046, pad=0.02)
    cb.ax.set_ylabel("Spearman", fontsize=5.5)
    cb.ax.tick_params(labelsize=5.2)
    ax_b.set_title("Eight-cell Spearman matrix", fontsize=6.5, pad=4, loc="left")
    panel_label(ax_b, "b", x=-0.14, y=1.06)

    # ---- panel c: strictly-clean official-weight audit ----
    ax_c = fig.add_subplot(gs[1, 1])
    pw = pd.read_csv(formal / "official_weights" / "contamination_audit" / "pairwise_per_weight.csv")
    ref_short = {
        "deepprime_base": "DeepPrime base",
        "deepprime_matched": "DeepPrime matched",
        "oped_official": "OPED",
        "pridict2_model_a_library1_hek": "PRIDICT2 A·Lib1 HEK",
        "pridict2_model_a_library1_k562": "PRIDICT2 A·Lib1 K562",
        "pridict2_model_b_library1_clinvar_hek": "PRIDICT2 B·ClinVar HEK",
        "pridict2_model_b_library1_clinvar_k562": "PRIDICT2 B·ClinVar K562",
    }
    refs = pw.groupby("reference").agg(
        cells=("cells", "first"),
        checkpoints=("checkpoint_id", "nunique"),
        official=("official_spearman_macro", "mean"),
        official_std=("official_spearman_macro", "std"),
        policy=("policy_spearman_macro", "mean"),
    ).reset_index()
    to_source(refs, "fig1_panel_c_official_weight_strict_clean.csv")
    refs = refs.sort_values("official")
    y_ticks = []
    y_labels = []
    for y, r in enumerate(refs.itertuples()):
        # Checkpoint/cell counts remain in source_data; compact row labels keep
        # this panel independent from the heatmap immediately to its left.
        lab = ref_short.get(r.reference, r.reference)
        ax_c.plot([r.official, r.policy], [y, y], color=C["grey_light"], lw=0.9, zorder=1)
        ax_c.scatter([r.official], [y], s=18, color=C["grey"], edgecolor=C["neutral_black"], linewidth=0.5, zorder=2)
        ax_c.scatter([r.policy], [y], s=22, marker="D", color=C["blue_main"], edgecolor=C["neutral_black"], linewidth=0.5, zorder=3)
        ax_c.text(r.official, y + 0.31, f"{r.official:.2f}", ha="center", va="center", fontsize=5.0, color=C["grey"])
        ax_c.text(r.policy, y - 0.31, f"{r.policy:.2f}", ha="center", va="center", fontsize=5.0, color=C["blue_main"])
        y_ticks.append(y)
        y_labels.append(lab)
    ax_c.set_yticks(y_ticks)
    ax_c.set_yticklabels(y_labels, fontsize=4.8)
    ax_c.tick_params(axis="y", length=0, pad=2)
    ax_c.set_ylim(-0.95, len(refs) - 0.05)
    ax_c.set_xlim(0.25, 0.90)
    ax_c.set_xlabel("Spearman on strictly-clean rows")
    ax_c.set_title(
        "Official weights vs TabPFN3-Policy",
        fontsize=5.8, pad=13, loc="left",
    )
    ax_c.text(
        0.0, 1.018, "circles: official; diamonds: policy; strict-clean audit",
        transform=ax_c.transAxes, ha="left", va="bottom", fontsize=4.6,
        color=C["neutral_dark"],
    )
    panel_label(ax_c, "c", x=-0.16, y=1.14)

    # ---- panel d: OptiPrime strict held-out external comparison ----
    ax_d = fig.add_subplot(gs[1, 2])
    opt = pd.read_csv(
        EXP / "optiprime_eval" / "runs" / "corrected_v2_seedwise" / "results"
        / "through_seed_43" / "metrics_by_cell_seed.csv"
    )
    strict = opt[opt["protocol"] == "strict_held_out"].groupby("cell", as_index=False).agg(
        optiprime=("optiprime_spearman", "mean"),
        policy=("policy_spearman", "mean"),
        n=("n", "mean"),
        seeds=("seed", "nunique"),
    )
    strict = strict.set_index("cell").loc[
        ["A549", "HCT116", "HeLa", "MDA-MB-231", "NIH3T3"]
    ].reset_index()
    to_source(strict, "fig1_panel_d_optiprime_strict_heldout.csv")
    x = np.arange(len(strict))
    w = 0.36
    ax_d.bar(x - w / 2, strict["optiprime"], width=w, color=C["grey"], edgecolor=C["neutral_black"], linewidth=0.5, label="OptiPrime")
    ax_d.bar(x + w / 2, strict["policy"], width=w, color=C["blue_main"], edgecolor=C["neutral_black"], linewidth=0.5, label="TabPFN3-Policy")
    for i, r in enumerate(strict.itertuples()):
        ax_d.text(i - w / 2, r.optiprime + 0.008, f"{r.optiprime:.2f}", ha="center", fontsize=5.0)
        ax_d.text(i + w / 2, r.policy + 0.008, f"{r.policy:.2f}", ha="center", fontsize=5.0)
    ax_d.set_xticks(x)
    ax_d.set_xticklabels(strict["cell"], rotation=28, ha="right", rotation_mode="anchor", fontsize=5.0)
    ax_d.set_ylim(0.45, 0.92)
    ax_d.set_ylabel("Spearman")
    ax_d.set_xlabel("DeepPrime author-test cell")
    ax_d.set_title("External OptiPrime check", fontsize=6.2, pad=13, loc="left")
    ax_d.text(
        0.0, 1.018, "two seeds; strict held-out",
        transform=ax_d.transAxes, ha="left", va="bottom", fontsize=4.8,
        color=C["neutral_dark"],
    )
    ax_d.legend(fontsize=4.8, loc="upper left")
    panel_label(ax_d, "d", x=-0.16, y=1.14)

    save_pub(fig, "Fig1_TFM_cross_cell_benchmark")
    plt.close(fig)


# ═════════════════════════════════════════════════════════════════════════════
# Figure 2 — context retrieval and feature/mechanism evidence
# ═════════════════════════════════════════════════════════════════════════════
def make_figure2() -> None:
    cc = json.load(open(ROOT / "workspace" / "xudongran" / "reports" / "cross_cell_context" / "result.json"))
    methods = pd.DataFrame(cc["comparison_methods"])
    hist = pd.DataFrame(cc["historical_references"])
    methods = pd.concat([methods, hist], ignore_index=True)
    methods["method_short"] = methods["method"].map({
        "TabPFN3 + unified-pool stratified context": "TabPFN3 unified-pool",
        "TabPFN3 + PolicyContext regression adaptation": "TabPFN3 Policy",
        "TabPFN3 + full TL-ANDI (tl_andi)": "TabPFN3 TL-ANDI",
        "TabPFN3 + HeLa labeled data only": "TabPFN3 HeLa-only",
        "ElasticNet + unified-pool stratified context": "ElasticNet",
        "RandomForest + unified-pool stratified context": "RandomForest",
        "XGBoost + unified-pool stratified context": "XGBoost",
        "SmallMLP + unified-pool stratified context": "SmallMLP",
        "TabPFN3 + original 8,023-row context": "TabPFN3 original 8,023",
    })
    to_source(methods, "fig2_panel_a_cross_cell_context_retrieval.csv")

    feat = ROOT / "workspace" / "xudongran" / "experiments" / "tabpfn_feature_mechanism" / "reports" / "exploration_v1"
    group_effect = pd.read_csv(feat / "global_group_effects.csv")
    to_source(group_effect, "fig2_panel_b_feature_group_effects.csv")

    align = ROOT / "workspace" / "xudongran" / "experiments" / "tfm_next_step_validation" / "01_tfm_optiprime_pseudorate_alignment" / "reports" / "alignment_v1"
    rate = pd.read_csv(align / "group_rate_alignment.csv")
    to_source(rate, "fig2_panel_c_tfm_optiprime_rate_alignment.csv")

    inter = ROOT / "workspace" / "xudongran" / "experiments" / "tfm_next_step_validation" / "13_tfm_intervention_experiment" / "reports" / "intervention_v1"
    dose = pd.read_csv(inter / "continuous_dose_metrics.csv")
    dose_pool = dose[dose["cell"] == "pooled"].copy()
    to_source(dose_pool, "fig2_panel_d_intervention_dose_pooled.csv")

    fig = plt.figure(figsize=(183 / 25.4, 124 / 25.4))
    gs = fig.add_gridspec(
        2, 2, height_ratios=[1.0, 0.96], hspace=0.48, wspace=0.46,
        left=0.075, right=0.975, top=0.91, bottom=0.105,
    )

    # ---- panel a: context retrieval ----
    ax_a = fig.add_subplot(gs[0, 0])
    methods = methods.sort_values("spearman", ascending=True)
    ypos = np.arange(len(methods))
    colors = []
    for m in methods["method"]:
        if "PolicyContext" in m:
            colors.append(C["blue_main"])
        elif "full TL-ANDI" in m:
            colors.append(C["red"])
        elif m.startswith("TabPFN3"):
            colors.append(C["blue_secondary"])
        else:
            colors.append(C["grey_light"])
    ax_a.barh(ypos, methods["spearman"], color=colors, height=0.62, edgecolor="white", linewidth=0.4)
    for y, (_, r) in zip(ypos, methods.iterrows()):
        ax_a.text(r.spearman + 0.006, y, f"{r.spearman:.3f}", va="center", fontsize=5.0)
    ax_a.set_yticks(ypos)
    ax_a.set_yticklabels(methods["method_short"], fontsize=5.2)
    ax_a.set_xlim(0.30, 0.80)
    ax_a.set_xlabel("Held-out HeLa Spearman")
    ax_a.set_title(
        "Context construction on grouped HeLa query",
        fontsize=6.4, pad=13, loc="left",
    )
    ax_a.text(
        0.0, 1.018, "8,023-row budget (HeLa-only: 812; TL-ANDI: 2,463)",
        transform=ax_a.transAxes, ha="left", va="bottom", fontsize=4.8,
        color=C["neutral_dark"],
    )
    panel_label(ax_a, "a", x=-0.14, y=1.14)

    # ---- panel b: feature-group perturbation ----
    ax_b = fig.add_subplot(gs[0, 1])
    ge = group_effect.sort_values("global_rank")
    label_offsets = {
        "design_geometry": (-5, 7, "right"),
        "spacer_and_local_sequence": (6, 6, "left"),
        "extension_composition": (6, 7, "left"),
        "thermodynamics": (6, 7, "left"),
        "termination_risk": (7, 8, "left"),
        "rna_structure": (7, -7, "left"),
    }
    for _, r in ge.iterrows():
        xerr = np.array([
            [r.mean_absolute_effect - r.minimum_cell_effect],
            [r.maximum_cell_effect - r.mean_absolute_effect],
        ])
        ax_b.errorbar(
            r.mean_absolute_effect, r.mean_spearman_drop,
            xerr=xerr, fmt="o", ms=7, color=GROUP_COLORS[r.group],
            ecolor=C["grey_light"], elinewidth=0.9, capsize=2.2,
            markeredgecolor=C["neutral_black"], markeredgewidth=0.5, zorder=3,
        )
        dx, dy, ha = label_offsets[r.group]
        ax_b.annotate(
            GROUP_LABELS[r.group],
            (r.mean_absolute_effect, r.mean_spearman_drop),
            xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
            fontsize=5.0, color=C["neutral_black"],
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.82, "pad": 0.3},
        )
    ax_b.set_xlabel("Mean |Δ predicted efficiency| (percentage points)")
    ax_b.set_ylabel("Mean Spearman drop after group replacement")
    ax_b.set_xlim(0, 0.118)
    ax_b.set_ylim(-0.005, 0.21)
    ax_b.set_title("Feature-group sensitivity of TabPFN3", fontsize=6.5, pad=13, loc="left")
    panel_label(ax_b, "b", x=-0.15, y=1.14)

    # ---- panel c: TFM-OptiPrime pseudorate alignment heatmap ----
    ax_c = fig.add_subplot(gs[1, 0])
    rate_order = ["pe_on", "pe_off", "syn", "u_fen1", "rep_u", "rep_e", "muts_on", "muts_off", "mmr"]
    rate_short = {
        "pe_on": "PE on", "pe_off": "PE off", "syn": "Synthesis", "u_fen1": "FEN1",
        "rep_u": "Repair unedited", "rep_e": "Repair edited", "muts_on": "Mut. on",
        "muts_off": "Mut. off", "mmr": "MMR",
    }
    group_order = ["spacer_and_local_sequence", "extension_composition", "design_geometry"]
    mat = rate.pivot(index="group", columns="rate", values="spearman").loc[group_order, rate_order]
    qmat = rate.pivot(index="group", columns="rate", values="spearman_q").loc[group_order, rate_order]
    im = ax_c.imshow(mat.to_numpy(), cmap="RdBu_r", vmin=-0.45, vmax=0.45, aspect="auto")
    ax_c.set_xticks(np.arange(len(rate_order)))
    ax_c.set_xticklabels([rate_short[r] for r in rate_order], rotation=45, ha="right", rotation_mode="anchor", fontsize=5.0)
    ax_c.set_yticks(np.arange(len(group_order)))
    ax_c.set_yticklabels([GROUP_LABELS[g] for g in group_order], fontsize=5.2)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat.iloc[i, j]
            if pd.isna(v):
                ax_c.text(j, i, "·", ha="center", va="center", fontsize=6, color=C["grey"])
            else:
                star = "*" if (not pd.isna(qmat.iloc[i, j])) and qmat.iloc[i, j] < 0.05 else ""
                ax_c.text(
                    j, i, f"{v:.2f}{star}", ha="center", va="center", fontsize=4.9,
                    color="white" if abs(v) > 0.25 else C["neutral_black"],
                )
    cb = fig.colorbar(im, ax=ax_c, fraction=0.046, pad=0.02)
    cb.ax.set_ylabel("Spearman (log Δrate)", fontsize=5.5)
    cb.ax.tick_params(labelsize=5.2)
    ax_c.set_title("TFM group perturbation ↔ OptiPrime pseudorates", fontsize=6.5, pad=26, loc="left")
    ax_c.text(0.5, -0.32, "* q < 0.05 (multiple-test corrected)", transform=ax_c.transAxes, ha="center", fontsize=4.8, color=C["grey"])
    panel_label(ax_c, "c", x=-0.14, y=1.18)

    # ---- panel d: continuous intervention dose response ----
    ax_d = fig.add_subplot(gs[1, 1])
    for iv in ["A_pbs_thermal", "B_rtt_structure", "C_extension_availability", "D_edit_geometry"]:
        d = dose_pool[dose_pool["intervention"] == iv].sort_values("dose")
        ax_d.errorbar(
            d["dose"], d["mean_effect"],
            yerr=[d["mean_effect"] - d["ci_low"], d["ci_high"] - d["mean_effect"]],
            color=INTERVENTION_COLORS[iv], lw=1.0, marker="o", ms=3.5,
            capsize=2.0, elinewidth=0.7, label=INTERVENTION_LABELS[iv],
        )
    ax_d.axhline(0, color=C["grey_light"], lw=0.7, ls="--")
    ax_d.set_xticks([-1, -0.5, 0.5, 1])
    ax_d.set_xlabel("Intervention dose on target feature")
    ax_d.set_ylabel("Δ TFM predicted efficiency (pct. points)")
    ax_d.set_ylim(-0.056, 0.012)
    ax_d.set_title("Continuous single-feature interventions", fontsize=6.5, pad=26, loc="left")
    ax_d.legend(
        fontsize=4.6, loc="lower left", ncol=2, bbox_to_anchor=(0.0, 1.01),
        borderaxespad=0.0, handlelength=1.6, columnspacing=1.0,
    )
    panel_label(ax_d, "d", x=-0.15, y=1.18)

    save_pub(fig, "Fig2_context_and_feature_mechanism")
    plt.close(fig)


# ═════════════════════════════════════════════════════════════════════════════
# Supplementary Figure S1 — initial grouped CV feasibility benchmark
# ═════════════════════════════════════════════════════════════════════════════
def make_figure_s1() -> None:
    d = json.load(open(ROOT / "workspace" / "wangheyi" / "reports" / "benchmarks" / "group_cv_training_cells.json"))
    models = d["models"]
    order = ["TabICL", "SmallMLP", "ElasticNet", "XGBoost", "RandomForest"]
    rows = []
    for m in order:
        mm = models[m]
        rows.append({
            "model": m,
            "mean": mm["spearman_summary"]["mean"],
            "std": mm["spearman_summary"]["std"],
            "fold_1": mm["spearman_by_fold"][0],
            "fold_2": mm["spearman_by_fold"][1],
            "fold_3": mm["spearman_by_fold"][2],
            "fold_4": mm["spearman_by_fold"][3],
            "fold_5": mm["spearman_by_fold"][4],
        })
    df = pd.DataFrame(rows)
    to_source(df, "figS1_group_cv_training_cells.csv")

    fig, ax = plt.subplots(figsize=(89 / 25.4, 54 / 25.4))
    fig.subplots_adjust(left=0.26, right=0.98, top=0.84, bottom=0.20)
    ypos = np.arange(len(order))
    ax.axhspan(-0.38, 0.38, color=C["blue_tint"], zorder=0)
    for i, m in enumerate(order):
        r = df[df.model == m].iloc[0]
        folds = [r[f"fold_{k}"] for k in range(1, 6)]
        color = C["blue_main"] if m == "TabICL" else C["grey_light"]
        ax.scatter(folds, np.full(5, i), s=8, color=color, alpha=0.8, linewidths=0)
        ax.scatter([r["mean"]], [i], marker="D", s=30, color=color, edgecolor=C["neutral_black"], linewidth=0.5)
        ax.errorbar([r["mean"]], [i], xerr=[r["std"]], fmt="none", ecolor=C["neutral_dark"], elinewidth=0.7, capsize=2.0)
    ax.set_yticks(ypos)
    ax.set_yticklabels(order)
    ax.invert_yaxis()
    ax.set_xlim(0.29, 0.50)
    ax.set_xlabel("Spearman")
    ax.set_title(
        "Initial 5-fold GroupKFold feasibility (24 features)",
        fontsize=6.5, pad=4, loc="left", fontweight="bold",
    )
    panel_label(ax, "a", x=-0.16, y=1.07)
    save_pub(fig, "FigS1_initial_group_cv_feasibility")
    plt.close(fig)


if __name__ == "__main__":
    make_figure1()
    make_figure2()
    make_figure_s1()
    (OUT / "README.md").write_text(
        "# Generated figures\n\n"
        "- Fig1_TFM_cross_cell_benchmark: formal_v1 main benchmark, per-cell matrix, strict-clean official-weight audit, OptiPrime strict held-out comparison.\n"
        "- Fig2_context_and_feature_mechanism: grouped HeLa context retrieval, feature-group sensitivity, TFM-OptiPrime pseudorate alignment, continuous intervention dose response.\n"
        "- FigS1_initial_group_cv_feasibility: initial TabICL vs baselines 5-fold GroupKFold smoke benchmark.\n\n"
        "All quantitative panels are exported from the corresponding source CSVs in `source_data/`.\n"
        "Exports: SVG (primary, editable text), PDF, TIFF (600 dpi), PNG (350 dpi).\n",
        encoding="utf-8",
    )
    print("done")
