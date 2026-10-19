"""E03 repeated-run differences: reference-style boxplots with all seed points."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import csv
import hashlib
import json
import os

os.environ.setdefault("MPLCONFIGDIR", "/private/tmp/tfm-presentation-matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", "/private/tmp/tfm-presentation-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
REPO = REPOSITORY_ROOT
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures')
source = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/results/G4_repeat_comparisons.csv')
raw_source = (REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation/reports/formal_v1/main_experiment/per_run_metrics.csv')
with source.open() as f:
    rows = list(csv.DictReader(f))
with raw_source.open() as f:
    raw = list(csv.DictReader(f))
models = {"xgboost", "deepprime", "pridict2_74bp", "mlp", "oped"}
cells = [
    ("A549", "A549"), ("HCT116", "HCT116"), ("HeLa", "HeLa"),
    ("K562", "K562"), ("K562-MLH1dn", "K562-MLH1dn"),
    ("MDA-MB-231", "MDA-MB-231"), ("NIH3T3", "NIH3T3"),
    ("mouse_hepatocyte_in_vivo", "Mouse hepatocytes\n(in vivo)"),
    ("HepG2", "HepG2"),
]
values = []
for cell, _ in cells:
    rr = sorted([r for r in rows if r["cell"] == cell], key=lambda r: int(r["seed"]))
    assert len(rr) == 5
    diffs = []
    for r in rr:
        run = [x for x in raw if x["cell"] == cell and x["seed"] == r["seed"]]
        base = max((x for x in run if x["model"] in models), key=lambda x: float(x["spearman"]))
        prime = next(x for x in run if x["model"] == "tabpfn3_policy_per_query_ctx1000")
        delta = float(prime["spearman"]) - float(base["spearman"])
        assert abs(delta - float(r["improvement"])) < 1e-12
        assert base["model"] == r["strongest_baseline"]
        assert int(prime["n"]) == int(base["n"])
        diffs.append(delta)
    values.append(diffs)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 18,
    "axes.labelsize": 24, "xtick.labelsize": 18, "ytick.labelsize": 20,
    "text.color": "black", "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
    "svg.fonttype": "none", "pdf.fonttype": 42, "savefig.facecolor": "white",
})
fig, ax = plt.subplots(figsize=(17.5, 9.7), dpi=120)
fig.subplots_adjust(left=0.115, right=0.98, top=0.955, bottom=0.415)
positions = list(range(1, 10))
ax.axhline(0, color="#999999", linestyle=(0, (6, 4)), linewidth=1.3, zorder=0)
ax.boxplot(values, positions=positions, widths=0.55, patch_artist=True, whis=1.5,
           showfliers=False, manage_ticks=False,
           boxprops={"facecolor": "#FFFBF2", "edgecolor": "black", "linewidth": 1.5},
           whiskerprops={"color": "black", "linewidth": 1.3},
           capprops={"color": "black", "linewidth": 1.3},
           medianprops={"color": "#F28E2B", "linewidth": 1.8})
offsets = [-0.075, -0.0375, 0, 0.0375, 0.075]
for pos, vals in zip(positions, values):
    ax.scatter([pos + offset for offset in offsets], vals, color="#8E8E8E", s=27,
               linewidth=0.3, edgecolor="white", zorder=4)
ax.set_xticks(positions, [label for _, label in cells])
plt.setp(ax.get_xticklabels(), rotation=32, ha="right", rotation_mode="anchor")
ax.set_xlim(0.4, 9.6)
ax.set_ylim(-0.013, 0.125)
ax.set_yticks([0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12])
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: "0" if x == 0 else f"{x:.2f}"))
ax.set_ylabel("Spearman correlation difference (Δρ)", labelpad=20, fontsize=22)
ax.set_xlabel("Target cell / condition", labelpad=19)
ax.tick_params(axis="both", direction="out", length=6, width=1, pad=9)
ax.grid(False)
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)
for side in ["left", "bottom"]:
    ax.spines[side].set_color("black")
    ax.spines[side].set_linewidth(1)
notes = [
    "Δρ = PrimeTab − highest-scoring retrained baseline in the same cell and seed.",
    "Boxes: IQR; orange line: median; whiskers: 1.5 × IQR; dots: individual seeds (n = 5).",
    "Target samples per condition: 64, except HepG2 (12).",
]
for y, note in zip([0.115, 0.079, 0.043], notes):
    fig.text(0.55, y, note, ha="center", va="center", fontsize=14)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
assert not ax.xaxis.label.get_window_extent(renderer).overlaps(fig.texts[0].get_window_extent(renderer))
for t in [ax.xaxis.label, ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(), *fig.texts]:
    b = t.get_window_extent(renderer)
    assert b.x0 >= 0 and b.y0 >= 0 and b.x1 <= fig.bbox.width and b.y1 <= fig.bbox.height, t.get_text()
stem = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/E03_五次重复运行_PrimeTab与各次最高分对照模型的相关性差值')
for ext in ["png", "svg", "pdf"]:
    fig.savefig(stem.with_suffix("." + ext), dpi=300)
fig.savefig(OUT / "E03_重复运行相关性差值_预览.png", dpi=120)
(OUT / "E03_重复运行相关性差值_数据说明.json").write_text(json.dumps({
    "experiment": "E03", "figure": "G4", "title": None, "unit": "dimensionless",
    "difference": "PrimeTab Spearman minus maximum retrained-baseline Spearman, paired within cell and seed",
    "baseline_models": sorted(models), "seeds": [42, 43, 44, 45, 46],
    "boxes": "25th to 75th percentiles (linear interpolation)", "central_line": "median",
    "whiskers": "most extreme data values within 1.5 IQR of quartiles",
    "points": "All 45 observations, including any boxplot outliers; fixed seed-based horizontal offsets",
    "statistical_tests": None, "png_pixels": [5250, 2910],
    "verification": "Recomputed all 45 paired differences and best-baseline identities from per-run metrics.",
    "sources": [{"path": str(p.relative_to(REPO)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                for p in [source, raw_source]],
}, ensure_ascii=False, indent=2))
plt.close(fig)
print(stem)
