"""Paired official-checkpoint comparison, in the approved presentation style."""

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
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
REPO = REPOSITORY_ROOT
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures')
OUT.mkdir(exist_ok=True)
source = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/results/G3_official_paired.csv')
raw_source = (REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation/reports/formal_v1/official_weights/contamination_audit/pairwise_per_weight.csv')
with source.open() as f:
    data = {r["reference"]: r for r in csv.DictReader(f)}
with raw_source.open() as f:
    raw = list(csv.DictReader(f))
groups = [
    ("deepprime_base", "DeepPrime\nBase", "DeepPrime"),
    ("deepprime_matched", "DeepPrime\nMatched", "DeepPrime"),
    ("pridict2_model_a_library1_hek", "PRIDICT2 A\nHEK293T output", "PRIDICT2"),
    ("pridict2_model_a_library1_k562", "PRIDICT2 A\nK562 output", "PRIDICT2"),
    ("pridict2_model_b_library1_clinvar_hek", "PRIDICT2 B\nHEK293T output", "PRIDICT2"),
    ("pridict2_model_b_library1_clinvar_k562", "PRIDICT2 B\nK562 output", "PRIDICT2"),
    ("oped_official", "OPED", "OPED"),
]
colors = {"PrimeTab": "#C5DFF7", "DeepPrime": "#BEADCB", "PRIDICT2": "#FBC48F", "OPED": "#E8B3BF"}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 18,
    "axes.labelsize": 24, "xtick.labelsize": 16, "ytick.labelsize": 20,
    "text.color": "black", "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
    "svg.fonttype": "none", "pdf.fonttype": 42, "savefig.facecolor": "white",
})
fig, ax = plt.subplots(figsize=(16, 8.5), dpi=120)
fig.subplots_adjust(left=0.105, right=0.985, top=0.86, bottom=0.245)
width = 0.34
drawn = []
for i, (key, label, family) in enumerate(groups):
    rr = [r for r in raw if r["reference"] == key]
    official = statistics.mean(float(r["official_spearman_macro"]) for r in rr)
    primetab = statistics.mean(float(r["policy_spearman_macro"]) for r in rr)
    assert abs(official - float(data[key]["official_spearman"])) < 1e-12
    assert abs(primetab - float(data[key]["policy_spearman"])) < 1e-12
    assert len(rr) == int(data[key]["checkpoints"])
    for offset, value, model in [(-0.19, primetab, "PrimeTab"), (0.19, official, family)]:
        ax.bar(i + offset, value, width=width, color=colors[model], edgecolor="black", linewidth=1.2)
    drawn.append(dict(reference=key, model=family, checkpoint_count=len(rr),
                      primetab_spearman=primetab, official_spearman=official))
ax.set_xticks(range(len(groups)), [label for _, label, _ in groups])
ax.set_xlim(-0.6, len(groups) - 0.4)
ax.set_ylim(0, 0.85)
ax.set_yticks([i / 10 for i in range(9)])
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: "0" if x == 0 else f"{x:.1f}"))
ax.set_xlabel("Official model / checkpoint group", labelpad=20)
ax.set_ylabel("Spearman correlation coefficient (ρ)", labelpad=18)
ax.tick_params(axis="both", direction="out", length=6, width=1, pad=10)
ax.grid(False)
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)
for side in ["left", "bottom"]:
    ax.spines[side].set_color("black")
    ax.spines[side].set_linewidth(1)
legend = fig.legend(handles=[Patch(facecolor=colors[name], edgecolor="black", linewidth=1,
                                   label=name) for name in ["PrimeTab", "DeepPrime", "PRIDICT2", "OPED"]],
                    loc="upper center", bbox_to_anchor=(0.545, 0.97), ncol=4, frameon=False,
                    fontsize=19, handlelength=1.15, handletextpad=0.55, columnspacing=1.7)
fig.text(0.545, 0.049, "Within each pair, both models were evaluated on the same samples.",
         ha="center", va="center", fontsize=14)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
for t in [ax.xaxis.label, ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(),
          *fig.texts, *legend.get_texts()]:
    b = t.get_window_extent(renderer)
    assert b.x0 >= 0 and b.y0 >= 0 and b.x1 <= fig.bbox.width and b.y1 <= fig.bbox.height, t.get_text()
stem = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/E03_PrimeTab与官方发布权重_同样本预测相关性对比')
for ext in ["png", "svg", "pdf"]:
    fig.savefig(stem.with_suffix("." + ext), dpi=300)
fig.savefig(OUT / "E03_官方发布权重对比_预览.png", dpi=120)
with (OUT / "E03_官方发布权重对比_作图数据.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(drawn[0]))
    w.writeheader()
    w.writerows(drawn)
(OUT / "E03_官方发布权重对比_数据说明.json").write_text(json.dumps({
    "experiment": "E03 companion official comparison (E04 in the branch summary)",
    "figure": "G3", "metric": "Spearman correlation", "unit": "dimensionless",
    "aggregation": "Mean of published per-checkpoint cell/seed macro correlations within each reference group.",
    "pairing": "PrimeTab uses the same eligible sample rows for each official checkpoint comparison; populations differ between groups.",
    "error_bars": None, "title": None, "colors": colors, "png_pixels": [4800, 2550],
    "sources": [{"path": str(p.relative_to(REPO)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                for p in [source, raw_source]],
    "verified_checkpoint_rows": len(raw), "verified_groups": len(groups)
}, ensure_ascii=False, indent=2))
plt.close(fig)
print(stem)
