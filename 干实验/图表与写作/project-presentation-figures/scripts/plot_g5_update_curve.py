"""E09/E10 target-context size versus prediction metrics, without a title."""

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
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures')
source = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/results/G5_update_curve.csv')
with source.open() as f:
    summary = sorted([r for r in csv.DictReader(f) if r["method"] == "target_only"], key=lambda r: int(r["k"]))
raw = []
raw_sources = [HERE / f"inputs/{e}/calibration_metrics.csv" for e in ["E09", "E10"]]
for p in raw_sources:
    with p.open() as f:
        raw.extend(csv.DictReader(f))
ks = [int(r["k"]) for r in summary]
assert ks == [2, 4, 8, 16, 32, 64]
drawn = []
for r in summary:
    rr = [x for x in raw if x["method"] == "target_only" and int(x["k"]) == int(r["k"])]
    assert len(rr) == 5 and all(int(x["n_eval"]) == 18199 for x in rr)
    for metric in ["spearman", "mae"]:
        v = [float(x[metric]) for x in rr]
        assert abs(statistics.mean(v) - float(r[metric + "_mean"])) < 1e-12
        assert abs(statistics.stdev(v) - float(r[metric + "_sd"])) < 1e-12
    drawn.append(dict(target_samples=int(r["k"]), spearman_mean=float(r["spearman_mean"]),
                       spearman_sd=float(r["spearman_sd"]),
                       mae_mean_percentage_points=100 * float(r["mae_mean"]),
                       mae_sd_percentage_points=100 * float(r["mae_sd"])))

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 18,
    "axes.labelsize": 22, "xtick.labelsize": 20, "ytick.labelsize": 20,
    "text.color": "black", "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
    "svg.fonttype": "none", "pdf.fonttype": 42, "savefig.facecolor": "white",
})
fig, axes = plt.subplots(1, 2, figsize=(16.5, 7.8), dpi=120)
fig.subplots_adjust(left=0.095, right=0.98, top=0.94, bottom=0.30, wspace=0.35)
specs = [
    ("spearman_mean", "spearman_sd", "Spearman correlation coefficient (ρ)", (-0.4, 1.0), [-0.4, -0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0]),
    ("mae_mean_percentage_points", "mae_sd_percentage_points", "Mean absolute error (percentage points)", (0, 35), list(range(0, 36, 5))),
]
for ax, (mean_key, sd_key, ylabel, ylim, yticks) in zip(axes, specs):
    means = [r[mean_key] for r in drawn]
    sd = [r[sd_key] for r in drawn]
    ax.errorbar(ks, means, yerr=sd, fmt="-o", color="#6E6E6E", linewidth=3.0,
                markersize=9, markerfacecolor="#C5DFF7", markeredgecolor="black", markeredgewidth=1.0,
                ecolor="#8C8C8C", elinewidth=1.2, capsize=4, capthick=1.2, zorder=3)
    ax.set_xscale("log", base=2)
    ax.set_xlim(1.7, 75)
    ax.xaxis.set_major_locator(FixedLocator(ks))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x)}"))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    if mean_key == "spearman_mean":
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: "0" if abs(x) < 1e-12 else f"{x:.1f}"))
        ax.axhline(0, linestyle=(0, (6, 4)), color="#999999", linewidth=1.2, zorder=0)
    ax.set_xlabel("Target samples in context (n)", labelpad=18)
    ax.set_ylabel(ylabel, labelpad=18, fontsize=21)
    ax.tick_params(axis="both", direction="out", length=6, width=1, pad=9)
    ax.grid(False)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        ax.spines[side].set_color("black")
        ax.spines[side].set_linewidth(1)

fig.text(0.535, 0.105, "PrimeTab · Target-only context · Fixed model weights",
         ha="center", va="center", fontsize=16)
fig.text(0.535, 0.054, "Points: mean; error bars: SD across 5 seeds. Test samples: 18,199. Sample-count axis: log₂ scale.",
         ha="center", va="center", fontsize=13)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
texts = list(fig.texts)
for ax in axes:
    texts += [ax.xaxis.label, ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels()]
for t in texts:
    b = t.get_window_extent(renderer)
    assert b.x0 >= 0 and b.y0 >= 0 and b.x1 <= fig.bbox.width and b.y1 <= fig.bbox.height, t.get_text()
for ax in axes:
    assert not ax.xaxis.label.get_window_extent(renderer).overlaps(fig.texts[0].get_window_extent(renderer))
stem = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/E09-E10_上下文样本数量与预测表现_Spearman及平均绝对误差')
for ext in ["png", "svg", "pdf"]:
    fig.savefig(stem.with_suffix("." + ext), dpi=300)
fig.savefig(OUT / "E09-E10_上下文样本数量与预测表现_预览.png", dpi=120)
with (OUT / "E09-E10_上下文样本数量与预测表现_作图数据.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(drawn[0]))
    w.writeheader()
    w.writerows(drawn)
(OUT / "E09-E10_上下文样本数量与预测表现_数据说明.json").write_text(json.dumps({
    "experiments": ["E09", "E10"], "figure": "G5", "title": None,
    "method": "target_only", "display_name": "PrimeTab", "target_domain": "PRIDICT2 HEK293T PE2",
    "x": "target-labeled examples in context", "x_scale": "log2",
    "y_left": "Spearman correlation, dimensionless", "y_right": "MAE in percentage points (fraction × 100)",
    "point": "mean of five seeds", "error_bar": "sample standard deviation (ddof=1)",
    "seed_ids": [42, 43, 44, 45, 46], "fixed_test_count": 18199,
    "validation": "All 24 plotted summary values independently recomputed from 30 method/k/seed rows.",
    "zero_shot": "Not connected: source-only zero-shot uses a different context setup.",
    "statistical_significance_annotations": None, "png_pixels": [4950, 2340],
    "sources": [{"path": str(p.relative_to(HERE)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                for p in [source, *raw_sources]],
}, ensure_ascii=False, indent=2))
plt.close(fig)
print(stem)
