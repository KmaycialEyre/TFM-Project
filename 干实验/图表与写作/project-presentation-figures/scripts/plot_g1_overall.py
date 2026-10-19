"""Title-free English figure for the E03 overall comparison."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import csv
import json
import os
import statistics

os.environ.setdefault("MPLCONFIGDIR", "/private/tmp/tfm-presentation-matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", "/private/tmp/tfm-presentation-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
DATA = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/results')
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures')
OUT.mkdir(exist_ok=True)

with (DATA / "G1_retrained_overall.csv").open() as f:
    overall = {r["model"]: float(r["spearman"]) for r in csv.DictReader(f)}
with (DATA / "G1_macro_by_seed.csv").open() as f:
    runs = list(csv.DictReader(f))

# User-specified display names; source identifiers retain the exact model variants.
models = [
    ("tabpfn3_policy_per_query_ctx1000", "PrimeTab"),
    ("xgboost", "XGBoost"),
    ("deepprime", "DeepPrime"),
    ("pridict2_74bp", "PRIDICT2"),
    ("mlp", "MLP"),
    ("oped", "OPED"),
]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 20,
    "axes.labelsize": 24,
    "xtick.labelsize": 20,
    "ytick.labelsize": 20,
    "text.color": "black",
    "axes.labelcolor": "black",
    "xtick.color": "black",
    "ytick.color": "black",
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "savefig.facecolor": "white",
})
colors = ["#C5DFF7", "#85C684", "#BEADCB", "#FBC48F", "#FFF59A", "#E8B3BF"]
fig, ax = plt.subplots(figsize=(12.8, 7.6), dpi=120)
fig.subplots_adjust(left=0.145, right=0.975, top=0.965, bottom=0.19)
ax.grid(False)

for pos, (model, label) in enumerate(models):
    rr = sorted((r for r in runs if r["model"] == model), key=lambda r: int(r["seed"]))
    assert len(rr) == 5 and all(int(r["cell_count"]) == 8 for r in rr)
    vals = [float(r["spearman"]) for r in rr]
    assert abs(statistics.mean(vals) - overall[model]) < 1e-10
    ax.bar(pos, overall[model], width=0.64, color=colors[pos], edgecolor="black",
           linewidth=1.4, zorder=2)

ax.set_xticks(range(len(models)), [label for _, label in models])
ax.set_xlim(-0.65, len(models) - 0.35)
ax.set_ylim(0, 0.85)
ax.set_yticks([i / 10 for i in range(9)])
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: "0" if x == 0 else f"{x:.1f}"))
ax.set_xlabel("Model", labelpad=18)
ax.set_ylabel("Spearman correlation coefficient (ρ)", labelpad=18)
ax.tick_params(axis="y", length=6, width=1, pad=9, direction="out")
ax.tick_params(axis="x", length=6, width=1, pad=10, direction="out")
for name in ["top", "right"]:
    ax.spines[name].set_visible(False)
for name in ["left", "bottom"]:
    ax.spines[name].set_color("black")
    ax.spines[name].set_linewidth(1.0)

stem = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/E03_PrimeTab与重新训练模型_跨细胞预测相关性对比')
for ext in ["png", "svg", "pdf"]:
    fig.savefig(stem.with_suffix("." + ext), dpi=300)
fig.savefig(OUT / "E03_跨细胞模型对比_预览.png", dpi=120)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
for text in [ax.xaxis.label, ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(), *fig.texts]:
    if text.get_visible() and text.get_text():
        box = text.get_window_extent(renderer)
        assert box.x0 >= 0 and box.y0 >= 0 and box.x1 <= fig.bbox.width and box.y1 <= fig.bbox.height, text.get_text()
(OUT / "E03_跨细胞模型对比_数据说明.json").write_text(json.dumps({
    "experiment": "E03", "metric": "Spearman rank correlation", "unit": "dimensionless",
    "aggregation": "equal-weight average of 8 cell conditions within each seed, then mean of 5 seeds",
    "excluded_from_macro": "HepG2 (12 target samples)", "target_samples_per_condition": 64,
    "seed_ids": [42, 43, 44, 45, 46], "bar": "mean of seeds", "dots": None,
    "model_order": [label for _, label in models],
    "source_model_mapping": {label: model for model, label in models},
    "colors": colors, "title": None, "png_pixels": [3840, 2280],
    "sources": ["results/G1_retrained_overall.csv", "results/G1_macro_by_seed.csv"],
}, indent=2))
plt.close(fig)
print(stem)
