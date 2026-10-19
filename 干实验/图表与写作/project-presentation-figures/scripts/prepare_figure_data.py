"""Prepare source-backed tables for the presentation figure plan; no model runs."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import csv
import hashlib
import json
import statistics as st
from collections import defaultdict

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
ROOT = REPOSITORY_ROOT
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/results')
OUT.mkdir(exist_ok=True)
sources = []


def read(path):
    data = path.read_bytes()
    sources.append({"path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(data).hexdigest()})
    return list(csv.DictReader(data.decode().splitlines()))


def write(name, rows):
    with (OUT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


main = (REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation/reports/formal_v1')
policy = "tabpfn3_policy_per_query_ctx1000"
trained = ["xgboost", "mlp", "oped", "deepprime", "pridict2_74bp"]
ranking = read(main / "main_experiment/ranking.csv")
cells = read(main / "main_experiment/per_cell_metrics.csv")
runs = read(main / "main_experiment/per_run_metrics.csv")
write("G1_retrained_overall.csv", [r for r in ranking if r["model"] in trained + [policy]])
write("G2_cell_metrics.csv", [r for r in cells if r["model"] in trained + [policy]])
by_run = defaultdict(list)
for r in runs:
    by_run[r["cell"], r["seed"]].append(r)
paired = []
for (cell, seed), rr in sorted(by_run.items()):
    p = next(r for r in rr if r["model"] == policy)
    best = max((r for r in rr if r["model"] in trained), key=lambda r: float(r["spearman"]))
    paired.append(dict(cell=cell, seed=seed, n=int(p["n"]), policy_spearman=float(p["spearman"]),
                       strongest_baseline=best["model"], baseline_spearman=float(best["spearman"]),
                       improvement=float(p["spearman"]) - float(best["spearman"])))
write("G4_repeat_comparisons.csv", paired)
macro_seed = defaultdict(list)
for r in runs:
    if r["cell"] != "HepG2" and r["model"] in trained + [policy]:
        macro_seed[r["model"], r["seed"]].append(float(r["spearman"]))
write("G1_macro_by_seed.csv", [dict(model=m, seed=s, cell_count=len(v), spearman=st.mean(v))
                              for (m, s), v in sorted(macro_seed.items())])
official = read(main / "official_weights/contamination_audit/pairwise_per_weight.csv")
og = defaultdict(list)
for r in official:
    og[r["reference"]].append(r)
write("G3_official_paired.csv", [dict(reference=k, checkpoints=len(v),
      official_spearman=st.mean(float(r["official_spearman_macro"]) for r in v),
      policy_spearman=st.mean(float(r["policy_spearman_macro"]) for r in v),
      policy_wins=sum(float(r["official_minus_policy"]) < 0 for r in v)) for k, v in og.items()])

update = read(HERE / "inputs/E09/calibration_metrics.csv") + read(HERE / "inputs/E10/calibration_metrics.csv")
ug = defaultdict(list)
for r in update:
    ug[r["method"], int(r["k"])].append(r)
summary = []
for (m, k), rr in sorted(ug.items()):
    row = dict(method=m, k=k, runs=len(rr), n_eval=int(rr[0]["n_eval"]))
    for metric in ["spearman", "mae"]:
        vals = [float(r[metric]) for r in rr]
        row[metric + "_mean"] = st.mean(vals)
        row[metric + "_sd"] = st.stdev(vals) if len(vals) > 1 else ""
    row["mae_percentage_points"] = row["mae_mean"] * 100
    summary.append(row)
write("G5_update_curve.csv", summary)
up = []
for method in ["target_only", "in_context_policy"]:
    a = {r["seed"]: r for r in ug[method, 32]}
    b = {r["seed"]: r for r in ug[method, 64]}
    for seed in sorted(a):
        up.append(dict(method=method, seed=seed, spearman_32=float(a[seed]["spearman"]),
                       spearman_64=float(b[seed]["spearman"]),
                       mae_32_pp=float(a[seed]["mae"]) * 100, mae_64_pp=float(b[seed]["mae"]) * 100))
write("G6_update_pairs.csv", up)

e5 = (REPOSITORY_ROOT / '干实验/可解释性/tabpfn_feature_mechanism/reports/exploration_v1')
effects = read(e5 / "global_group_effects.csv")
for r in effects:
    r["effect_percentage_points"] = float(r["mean_absolute_effect"]) * 100
write("G7_feature_effects.csv", effects)
pairs = read(e5 / "global_pair_interactions.csv")
for r in pairs:
    r["interaction_percentage_points"] = float(r["mean_absolute_synergy"]) * 100
write("G7_feature_interactions.csv", pairs)
e6 = (REPOSITORY_ROOT / '干实验/可解释性/tfm_next_step_validation/01_tfm_optiprime_pseudorate_alignment/reports/alignment_v1')
for src, dst in [("group_efficiency_alignment.csv", "G8_efficiency_alignment.csv"),
                 ("group_rate_alignment.csv", "G8_process_alignment.csv"),
                 ("model_group_alignment.csv", "G8_by_weight_alignment.csv")]:
    write(dst, read(e6 / src))

m9 = json.loads((HERE / "inputs/E09/manifest.json").read_text())
m10 = json.loads((HERE / "inputs/E10/manifest.json").read_text())
config_keys = ["context_size", "source_pool_size", "source_seed", "split_seed", "source_domain",
               "target_domain", "model_path", "n_estimators", "model_seed", "inference_precision"]
assert all(m9["config"][k] == m10["config"][k] for k in config_keys)
assert len(runs) == 315 and len(paired) == 45
assert sum(r["improvement"] > 0 for r in paired) == 45
assert all(len(v) == 8 for v in macro_seed.values())
lookup = {r["model"]: float(r["spearman"]) for r in ranking}
for model in trained + [policy]:
    mean = st.mean(st.mean(v) for (m, s), v in macro_seed.items() if m == model)
    assert abs(mean - lookup[model]) < 1e-10
assert all(int(r["n_eval"]) == 18199 for r in update)
audit = dict(main_runs=len(runs), paired_run_wins=sum(r["improvement"] > 0 for r in paired),
             paired_runs=len(paired), official_checkpoints=len(official),
             update_metric_rows=len(update), update_config_equal_on=config_keys,
             source_zero_shot_repeats=len(ug["zero_shot_source", 0]),
             local_recomputation="Published metric tables only; no new model inference or raw-prediction recomputation.")
(OUT / "verification.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2))
(OUT / "source_manifest.json").write_text(json.dumps(sources, ensure_ascii=False, indent=2))
print(json.dumps(audit, ensure_ascii=False, indent=2))
