"""E03 per-cell comparison in the user's pastel, black-outline figure style."""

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
from matplotlib.ticker import FuncFormatter

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
REPO = REPOSITORY_ROOT
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures')
OUT.mkdir(exist_ok=True)
source = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/results/G2_cell_metrics.csv')
raw_source = (REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation/reports/formal_v1/main_experiment/per_run_metrics.csv')
with source.open() as f:
    means = {(r["cell"], r["model"]): r for r in csv.DictReader(f)}
with raw_source.open() as f:
    raw = list(csv.DictReader(f))

models = [
    ("tabpfn3_policy_per_query_ctx1000", "PrimeTab"),
    ("xgboost", "XGBoost"),
    ("deepprime", "DeepPrime"),
    ("pridict2_74bp", "PRIDICT2"),
    ("mlp", "MLP"),
    ("oped", "OPED"),
]
cells = [
    ("A549", "A549"),
    ("HCT116", "HCT116"),
    ("HeLa", "HeLa"),
    ("K562", "K562"),
    ("K562-MLH1dn", "K562-MLH1dn"),
    ("MDA-MB-231", "MDA-MB-231"),
    ("NIH3T3", "NIH3T3"),
    ("mouse_hepatocyte_in_vivo", "Mouse hepatocytes (in vivo)"),
    ("HepG2", "HepG2 (12 target samples)"),
]
colors = ["#C5DFF7", "#85C684", "#BEADCB", "#FBC48F", "#FFF59A", "#E8B3BF"]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 16,
    "axes.labelsize": 23, "xtick.labelsize": 15, "ytick.labelsize": 16,
    "text.color": "black", "axes.labelcolor": "black",
    "xtick.color": "black", "ytick.color": "black",
    "svg.fonttype": "none", "pdf.fonttype": 42, "savefig.facecolor": "white",
})
fig, axes = plt.subplots(3, 3, figsize=(18, 12.5), dpi=120, sharex=True, sharey=True)
fig.subplots_adjust(left=0.075, right=0.985, top=0.95, bottom=0.20, wspace=0.19, hspace=0.32)
drawn = []
for idx, (ax, (cell, cell_label)) in enumerate(zip(axes.flat, cells)):
    for pos, (model, label) in enumerate(models):
        entry = means[cell, model]
        vals = [float(r["spearman"]) for r in raw if r["cell"] == cell and r["model"] == model]
        assert len(vals) == 5
        avg, sd = statistics.mean(vals), statistics.stdev(vals)
        assert abs(avg - float(entry["spearman"])) < 1e-10
        assert abs(sd - float(entry["spearman_std"])) < 1e-10
        assert avg - sd >= 0 and avg + sd <= 1
        ax.bar(pos, avg, width=0.66, color=colors[pos], edgecolor="black", linewidth=1.15,
               yerr=sd, capsize=3.1, error_kw={"elinewidth": 1.05, "capthick": 1.05}, zorder=2)
        drawn.append({"cell": cell, "model": label, "mean": avg, "sd": sd, "seeds": 5})
    # These labels identify the panel's data, rather than making an interpretive claim.
    ax.text(0.5, 1.035, cell_label, transform=ax.transAxes, ha="center", va="bottom", fontsize=18)
    ax.set_xlim(-0.65, 5.65)
    ax.set_ylim(0, 1.0)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: "0" if x == 0 else f"{x:.1f}"))
    ax.set_xticks(range(6), [label for _, label in models])
    if idx >= 6:
        plt.setp(ax.get_xticklabels(), rotation=35, ha="right", rotation_mode="anchor")
    ax.tick_params(axis="both", direction="out", width=1, length=5, pad=7)
    ax.tick_params(axis="y", labelleft=True)
    ax.grid(False)
    for name in ["top", "right"]:
        ax.spines[name].set_visible(False)
    for name in ["left", "bottom"]:
        ax.spines[name].set_linewidth(1)
        ax.spines[name].set_color("black")

fig.text(0.015, 0.575, "Spearman correlation coefficient (ρ)", rotation=90,
         ha="center", va="center", fontsize=24)
fig.text(0.53, 0.078, "Model", ha="center", va="center", fontsize=24)
fig.text(0.53, 0.027,
         "Bars: mean ± SD across 5 seeds. Target samples per condition: 64, except HepG2 (12).",
         ha="center", va="center", fontsize=14)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
all_text = list(fig.texts)
for ax in axes.flat:
    all_text += list(ax.texts) + ax.get_xticklabels() + ax.get_yticklabels()
for t in all_text:
    if t.get_visible() and t.get_text():
        b = t.get_window_extent(renderer)
        assert b.x0 >= 0 and b.y0 >= 0 and b.x1 <= fig.bbox.width and b.y1 <= fig.bbox.height, t.get_text()

stem = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/E03_九种细胞条件_PrimeTab与重新训练模型的预测相关性对比')
for ext in ["png", "svg", "pdf"]:
    fig.savefig(stem.with_suffix("." + ext), dpi=300)
fig.savefig(OUT / "E03_九种细胞条件模型对比_预览.png", dpi=120)
with (OUT / "E03_九种细胞条件模型对比_作图数据.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(drawn[0]))
    w.writeheader()
    w.writerows(drawn)
(OUT / "E03_九种细胞条件模型对比_数据说明.json").write_text(json.dumps({
    "experiment": "E03", "figure": "G2", "unit": "dimensionless",
    "bar": "mean Spearman correlation across seeds 42–46", "error_bar": "sample standard deviation (ddof=1)",
    "title": None, "panel_labels": "cell/experimental condition", "shared_y_range": [0, 1],
    "model_mapping": {label: model for model, label in models},
    "sources": [{"path": str(p.relative_to(REPO)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                for p in [source, raw_source]],
    "validation": "All 54 means and sample standard deviations recomputed from 270 run metrics.",
    "png_pixels": [5400, 3750]
}, ensure_ascii=False, indent=2))
plt.close(fig)
print(stem)
