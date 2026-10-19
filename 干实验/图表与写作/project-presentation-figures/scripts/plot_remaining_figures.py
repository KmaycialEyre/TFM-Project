"""Render G6–G8 with source checks and the approved title-free English style."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import csv
import hashlib
import json
import os
import statistics

os.environ.setdefault("MPLCONFIGDIR", "/private/tmp/tfm-presentation-matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", "/private/tmp/tfm-presentation-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
import numpy as np

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
DATA = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/results')
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures')
FEATURES = [
    ("design_geometry", "Edit\ngeometry"),
    ("spacer_and_local_sequence", "Spacer / local\nsequence"),
    ("extension_composition", "Extension\ncomposition"),
    ("thermodynamics", "Thermal\nstability"),
    ("termination_risk", "Termination\nrisk"),
    ("rna_structure", "RNA\nstructure"),
]
COLORS = ["#C5DFF7", "#85C684", "#BEADCB", "#FBC48F", "#FFF59A", "#E8B3BF"]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 17, "axes.labelsize": 22,
    "xtick.labelsize": 17, "ytick.labelsize": 18,
    "text.color": "black", "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
    "svg.fonttype": "none", "pdf.fonttype": 42, "savefig.facecolor": "white",
})


def read(name):
    with (DATA / name).open() as f:
        return list(csv.DictReader(f))


def axis_style(ax):
    ax.grid(False)
    ax.tick_params(axis="both", direction="out", length=6, width=1, pad=9)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        ax.spines[side].set_color("black")
        ax.spines[side].set_linewidth(1)


def finish(fig, stem, preview, metadata, sources, rows):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    texts = list(fig.texts)
    for ax in fig.axes:
        texts += [ax.xaxis.label, ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(), *ax.texts]
    for text in texts:
        if not text.get_visible() or not text.get_text():
            continue
        box = text.get_window_extent(renderer)
        assert box.x0 >= 0 and box.y0 >= 0 and box.x1 <= fig.bbox.width and box.y1 <= fig.bbox.height, (stem, text.get_text())
    for ext in ["png", "svg", "pdf"]:
        fig.savefig(OUT / (stem + "." + ext), dpi=300)
    fig.savefig(OUT / (preview + ".png"), dpi=120)
    metadata.update(title=None, statistical_significance_annotations=None,
                    png_pixels=[round(x * 300) for x in fig.get_size_inches()],
                    sources=[dict(path=str((DATA / name).relative_to(HERE)),
                                  sha256=hashlib.sha256((DATA / name).read_bytes()).hexdigest()) for name in sources])
    (OUT / (stem + "_数据说明.json")).write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    with (OUT / (stem + "_作图数据.csv")).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    plt.close(fig)
    print(stem, flush=True)


def g6():
    rows = [r for r in read("G6_update_pairs.csv") if r["method"] == "target_only"]
    assert len(rows) == 5
    raw = []
    for experiment in ["E09", "E10"]:
        with (HERE / f"inputs/{experiment}/calibration_metrics.csv").open() as f:
            raw.extend(csv.DictReader(f))
    for r in rows:
        for k in [32, 64]:
            match = next(x for x in raw if x["method"] == "target_only" and x["seed"] == r["seed"] and int(x["k"]) == k)
            assert abs(float(match["spearman"]) - float(r[f"spearman_{k}"])) < 1e-12
            assert abs(float(match["mae"]) * 100 - float(r[f"mae_{k}_pp"])) < 1e-12
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 8), dpi=120)
    fig.subplots_adjust(left=0.105, right=0.98, top=0.94, bottom=0.32, wspace=0.34)
    for ax, keys, ylabel, ylim, yticks in [
        (axes[0], ["spearman_32", "spearman_64"], "Spearman correlation coefficient (ρ)", (0, 1), np.arange(0, 1.01, 0.2)),
        (axes[1], ["mae_32_pp", "mae_64_pp"], "Mean absolute error (percentage points)", (0, 30), range(0, 31, 5)),
    ]:
        for row in rows:
            ax.plot([32, 64], [float(row[key]) for key in keys], "o-", color="#A0A0A0",
                    linewidth=1.3, markersize=5, markeredgecolor="white", markeredgewidth=0.3, zorder=2)
        means = [statistics.mean(float(r[key]) for r in rows) for key in keys]
        ax.plot([32, 64], means, "o-", color="#555555", linewidth=3,
                markersize=10, markerfacecolor=COLORS[0], markeredgecolor="black", markeredgewidth=1, zorder=3)
        ax.set_xlim(27, 69)
        ax.set_xticks([32, 64])
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        if keys[0].startswith("spearman"):
            ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: "0" if x == 0 else f"{x:.1f}"))
        ax.set_xlabel("Target samples in context (n)", labelpad=18)
        ax.set_ylabel(ylabel, labelpad=18, fontsize=20)
        axis_style(ax)
    handles = [Line2D([], [], color="#A0A0A0", marker="o", markersize=5, linewidth=1.3, label="Individual seed"),
               Line2D([], [], color="#555555", marker="o", markersize=9, markerfacecolor=COLORS[0],
                      markeredgecolor="black", linewidth=3, label="Mean across 5 seeds")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.54, 0.115), ncol=2,
               frameon=False, fontsize=16, columnspacing=2)
    fig.text(0.54, 0.055, "PrimeTab · Target-only context · Fixed model weights · 18,199 test samples",
             ha="center", va="center", fontsize=14)
    finish(fig, "E09-E10_新增32条上下文样本_五次运行的预测表现变化", "E09-E10_32至64条样本配对变化_预览",
           dict(experiments=["E09", "E10"], figure="G6", method="target_only", pairing="Same seed and fixed evaluation set",
                line="one seed", bold_line="arithmetic mean across five seeds", metric_units=["dimensionless", "percentage points"],
                validation="20 plotted per-seed values checked against original E09/E10 metric rows"),
           ["G6_update_pairs.csv"], rows)


def g7():
    effects = {r["group"]: r for r in read("G7_feature_effects.csv")}
    pairs = read("G7_feature_interactions.csv")
    assert len(effects) == 6 and len(pairs) == 15
    fig = plt.figure(figsize=(20, 10), dpi=120)
    left = fig.add_axes([0.075, 0.34, 0.355, 0.59])
    heat = fig.add_axes([0.60, 0.34, 0.30, 0.59])
    cax = fig.add_axes([0.92, 0.34, 0.016, 0.59])
    vals = [float(effects[g]["effect_percentage_points"]) for g, _ in FEATURES]
    for (g, _), value in zip(FEATURES, vals):
        assert abs(value - 100 * float(effects[g]["mean_absolute_effect"])) < 1e-12
    left.bar(range(6), vals, width=0.65, color=COLORS, edgecolor="black", linewidth=1.3)
    left.set_xticks(range(6), [label for _, label in FEATURES])
    plt.setp(left.get_xticklabels(), rotation=30, ha="right", rotation_mode="anchor")
    left.set_ylim(0, 12)
    left.set_yticks(range(0, 13, 2))
    left.set_ylabel("Mean absolute prediction change\n(percentage points)", labelpad=18, fontsize=21)
    left.set_xlabel("Feature group", labelpad=17)
    axis_style(left)
    left.tick_params(axis="x", labelsize=15)
    matrix = np.full((6, 6), np.nan)
    indexes = {g: i for i, (g, _) in enumerate(FEATURES)}
    for r in pairs:
        i, j = sorted([indexes[r["group_a"]], indexes[r["group_b"]]])
        assert np.isnan(matrix[i, j])
        matrix[i, j] = float(r["interaction_percentage_points"])
        assert abs(matrix[i, j] - float(r["mean_absolute_synergy"]) * 100) < 1e-12
    cmap = LinearSegmentedColormap.from_list("effect_blue", ["#F5FAFE", "#BDD8ED", "#6F9FC0"])
    cmap.set_bad("white")
    im = heat.imshow(np.ma.masked_invalid(matrix), cmap=cmap, vmin=0, vmax=4.5, aspect="auto", interpolation="nearest")
    heat.set_xticks(range(6), [label for _, label in FEATURES])
    heat.set_yticks(range(6), [label for _, label in FEATURES])
    plt.setp(heat.get_xticklabels(), rotation=30, ha="right", rotation_mode="anchor")
    heat.tick_params(axis="both", length=0, pad=9, labelsize=15)
    heat.set_xlabel("Feature group", labelpad=17)
    for spine in heat.spines.values():
        spine.set_visible(False)
    for i in range(6):
        for j in range(i + 1, 6):
            heat.text(j, i, f"{matrix[i, j]:.2f}", ha="center", va="center", fontsize=15)
            heat.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, edgecolor="white", linewidth=1.5))
    cb = fig.colorbar(im, cax=cax, ticks=[0, 1, 2, 3, 4])
    cb.set_label("Mean absolute non-additive effect\n(percentage points)", fontsize=17, labelpad=24,
                 rotation=90, va="bottom")
    cb.ax.tick_params(labelsize=16, width=1)
    fig.text(0.515, 0.105, "PrimeTab feature perturbation · Frozen context · 1,536 queries across 4 cell conditions",
             ha="center", va="center", fontsize=15)
    fig.text(0.515, 0.058, "Non-additive effect: joint prediction change minus the sum of individual prediction changes (absolute magnitude).",
             ha="center", va="center", fontsize=13)
    # A tidy export distinguishes quantities without adding synthetic uncertainty.
    rows = [dict(kind="single_group", feature_a=g, feature_b="", value_pp=v) for (g, _), v in zip(FEATURES, vals)]
    rows += [dict(kind="pair", feature_a=r["group_a"], feature_b=r["group_b"],
                  value_pp=float(r["interaction_percentage_points"])) for r in pairs]
    finish(fig, "E05_特征扰动_预测变化幅度与特征组合交互", "E05_特征扰动与交互_预览",
           dict(experiment="E05", figure="G7", units="percentage points", queries=1536,
                conditions=4, context="frozen per query", colormap_range=[0, 4.5],
                missing_cells="diagonal and lower triangle intentionally masked; not zeros",
                error_bars=None, validation="All six effects and fifteen interactions checked for fraction-to-percentage-point conversion"),
           ["G7_feature_effects.csv", "G7_feature_interactions.csv"], rows)


def g8():
    efficiency = {r["group"]: r for r in read("G8_efficiency_alignment.csv")}
    rates = {(r["group"], r["rate"]): r for r in read("G8_process_alignment.csv")}
    fs = FEATURES[:3]
    processes = [
        ("pe_on", "Binding"), ("syn", "Synthesis"),
        ("rep_u", "Unedited strand\nrepair"), ("rep_e", "Edited strand\nrepair"),
        ("muts_off", "Mutation"), ("mmr", "Mismatch repair"),
    ]
    assert sum(int(efficiency[g]["n"]) for g, _ in fs) == 3027
    for g, _ in fs:
        for rate in ["pe_off", "u_fen1", "muts_on"]:
            assert rates[g, rate]["spearman"] == ""
    fig = plt.figure(figsize=(20, 9.6), dpi=120)
    left = fig.add_axes([0.07, 0.34, 0.31, 0.60])
    heat = fig.add_axes([0.57, 0.37, 0.33, 0.51])
    cax = fig.add_axes([0.915, 0.37, 0.014, 0.51])
    vals = [float(efficiency[g]["spearman"]) for g, _ in fs]
    errors = np.array([[v - float(efficiency[g]["spearman_ci_low"]) for (g, _), v in zip(fs, vals)],
                       [float(efficiency[g]["spearman_ci_high"]) - v for (g, _), v in zip(fs, vals)]])
    assert (errors >= 0).all()
    left.bar(range(3), vals, width=0.55, color=COLORS[:3], edgecolor="black", linewidth=1.3,
             yerr=errors, capsize=5, error_kw={"elinewidth": 1.3, "capthick": 1.3})
    left.set_xticks(range(3), [label for _, label in fs])
    left.tick_params(axis="x", labelsize=16)
    left.set_ylim(0, 0.6)
    left.set_yticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    left.yaxis.set_major_formatter(FuncFormatter(lambda x, _: "0" if x == 0 else f"{x:.1f}"))
    left.set_ylabel("Spearman correlation coefficient (ρ)", fontsize=21, labelpad=17)
    left.set_xlabel("Feature group", labelpad=17)
    axis_style(left)
    matrix = np.array([[float(rates[g, rate]["spearman"]) for rate, _ in processes] for g, _ in fs])
    cmap = LinearSegmentedColormap.from_list("correlation_diverging", ["#E7AF84", "#FFFDF9", "#8BB7DA"])
    im = heat.imshow(matrix, cmap=cmap, vmin=-0.5, vmax=0.5, interpolation="nearest", aspect="auto")
    heat.set_xticks(range(6), [label for _, label in processes])
    plt.setp(heat.get_xticklabels(), rotation=30, ha="right", rotation_mode="anchor")
    heat.set_yticks(range(3), [label for _, label in fs])
    heat.tick_params(axis="both", length=0, pad=10, labelsize=15)
    heat.set_xlabel("OptiPrime process signal", labelpad=17, fontsize=21)
    for spine in heat.spines.values():
        spine.set_visible(False)
    for i in range(3):
        for j in range(6):
            heat.text(j, i, f"{matrix[i, j]:.3f}", ha="center", va="center", fontsize=14)
            heat.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, edgecolor="white", linewidth=1.5))
    cb = fig.colorbar(im, cax=cax, ticks=[-0.5, -0.25, 0, 0.25, 0.5])
    cb.set_label("Spearman ρ", fontsize=18, labelpad=24, rotation=90, va="bottom")
    cb.ax.tick_params(labelsize=15, width=1)
    fig.text(0.515, 0.135, "Left: PrimeTab vs OptiPrime efficiency changes (95% CI). Right: PrimeTab response vs OptiPrime process signals.",
             ha="center", va="center", fontsize=13)
    fig.text(0.515, 0.085, "Matched conditions: A549, HeLa and K562. Pairs: edit geometry, 875; spacer / local sequence, 1,123; extension composition, 1,029.",
             ha="center", va="center", fontsize=12.5)
    fig.text(0.515, 0.040, "Process signals are model-derived. Invariant signals (pe_off, u_fen1, muts_on) are omitted.",
             ha="center", va="center", fontsize=13)
    rows = [dict(feature_group=g, comparison="efficiency", process="", n=efficiency[g]["n"],
                 spearman=efficiency[g]["spearman"], ci_low=efficiency[g]["spearman_ci_low"], ci_high=efficiency[g]["spearman_ci_high"]) for g, _ in fs]
    rows += [dict(feature_group=g, comparison="process", process=rate, n=rates[g, rate]["n"],
                  spearman=rates[g, rate]["spearman"], ci_low=rates[g, rate]["spearman_ci_low"], ci_high=rates[g, rate]["spearman_ci_high"])
             for g, _ in fs for rate, _ in processes]
    finish(fig, "E06_PrimeTab与OptiPrime_特征响应及过程信号对应", "E06_跨模型响应及过程对应_预览",
           dict(experiment="E06", figure="G8", units="dimensionless correlations", pair_count=3027,
                scope="released_group_exact", proxy_condition_pairs_excluded=1070,
                interval="Published 95% query-locus-cluster bootstrap intervals", bootstrap_iterations=1000,
                colormap_range=[-0.5, 0.5], omitted_invariant_signals=["pe_off", "u_fen1", "muts_on"],
                validation="All 21 displayed correlations taken from exact-condition tables; interval bounds and 3,027-pair total checked"),
           ["G8_efficiency_alignment.csv", "G8_process_alignment.csv"], rows)


if __name__ == "__main__":
    g6()
    g7()
    g8()
