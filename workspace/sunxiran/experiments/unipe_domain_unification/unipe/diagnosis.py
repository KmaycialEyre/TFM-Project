from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from .gitmeta import write_run_record
from .metrics import mae_safe, spearman_safe
from .paths import CROSS_LIT_64, experiment_path


PRED_METHODS = ("in_context_policy", "target_only", "ridge_adapter", "mlp_finetune")
MIXED = "in_context_policy"
TARGET = "target_only"
SEEDS = (42, 43, 44, 45, 46)


def analysis_dir(root: Path | None = None) -> Path:
    base = Path(root) if root else CROSS_LIT_64
    return base / "analysis"


def load_prediction_seed(seed: int, root: Path | None = None) -> pd.DataFrame:
    path = analysis_dir(root) / f"predictions_seed_{int(seed)}.parquet"
    if not path.is_file():
        raise FileNotFoundError(path)
    frame = pd.read_parquet(path)
    required = {"observation_id", "target_locus_id", "y_true", "k", "seed", MIXED, TARGET}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"{path.name} missing columns: {missing}")
    return frame


def inventory(root: Path | None = None) -> dict[str, Any]:
    folder = analysis_dir(root)
    pred_files = sorted(folder.glob("predictions_seed_*.parquet"))
    sample = pd.read_parquet(pred_files[0]) if pred_files else pd.DataFrame()
    cal = folder / "calibration_pool.parquet"
    src = folder / "source_pool.parquet"
    ev = folder / "evaluation.parquet"
    src_cols = list(pd.read_parquet(src, columns=None).columns) if src.is_file() else []
    return {
        "analysis_dir": str(folder),
        "prediction_files": [p.name for p in pred_files],
        "prediction_columns": list(sample.columns),
        "has_source_only_column": "source_only" in sample.columns or "k0" in sample.columns,
        "k_values": sorted({int(x) for x in sample["k"].unique()}) if "k" in sample.columns else [],
        "n_rows_per_seed_file": int(len(sample)) if len(sample) else 0,
        "calibration_pool": str(cal) if cal.is_file() else None,
        "source_pool": str(src) if src.is_file() else None,
        "evaluation": str(ev) if ev.is_file() else None,
        "source_pool_columns": src_cols,
        "source_pool_has_features": bool(src_cols) and any(
            c not in {"observation_id", "target_locus_id", "y_true", "target_index"} for c in src_cols
        ),
        "missing_row_level_source_only": True,
        "note": (
            "This folder is k=64 only. There is no source-only / k=0 prediction column. "
            "Do not treat calibration_metrics summary rows from other protocols as row-level "
            "source-only predictions for this run."
        ),
    }


def _global_metrics(frame: pd.DataFrame) -> dict[str, Any]:
    y = frame["y_true"].to_numpy(dtype=float)
    out: dict[str, Any] = {"n": int(len(frame)), "n_loci": int(frame["target_locus_id"].nunique())}
    for name in PRED_METHODS:
        if name not in frame.columns:
            continue
        pred = frame[name].to_numpy(dtype=float)
        rank = spearman_safe(y, pred)
        out[f"{name}_spearman"] = rank.value
        out[f"{name}_spearman_status"] = rank.status
        out[f"{name}_mae"] = mae_safe(y, pred)
    if MIXED in frame.columns and TARGET in frame.columns:
        out["delta_mae_mixed_minus_target"] = out[f"{MIXED}_mae"] - out[f"{TARGET}_mae"]
        out["delta_spearman_mixed_minus_target"] = (
            out[f"{MIXED}_spearman"] - out[f"{TARGET}_spearman"]
            if np.isfinite(out[f"{MIXED}_spearman"]) and np.isfinite(out[f"{TARGET}_spearman"])
            else float("nan")
        )
        out["V_mae"] = out[f"{TARGET}_mae"] - out[f"{MIXED}_mae"]
        out["V_neg_spearman"] = (-out[f"{TARGET}_spearman"]) - (-out[f"{MIXED}_spearman"])
    return out


def locus_table(frame: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for locus, part in frame.groupby("target_locus_id", sort=False):
        y = part["y_true"].to_numpy(dtype=float)
        row: dict[str, Any] = {
            "target_locus_id": str(locus),
            "n": int(len(part)),
            "n_unique_y": int(pd.Series(y).nunique(dropna=True)),
            "y_mean": float(np.nanmean(y)),
            "y_min": float(np.nanmin(y)),
            "y_max": float(np.nanmax(y)),
        }
        for name in (MIXED, TARGET):
            pred = part[name].to_numpy(dtype=float)
            rank = spearman_safe(y, pred)
            row[f"{name}_spearman"] = rank.value
            row[f"{name}_spearman_status"] = rank.status
            row[f"{name}_mae"] = mae_safe(y, pred)
            row[f"{name}_abs_err_mean"] = float(np.nanmean(np.abs(y - pred)))
        if row["n"] >= 2 and row["n_unique_y"] >= 2:
            row["within_locus_rankable"] = True
            row["delta_spearman"] = row[f"{MIXED}_spearman"] - row[f"{TARGET}_spearman"]
        else:
            row["within_locus_rankable"] = False
            row["delta_spearman"] = float("nan")
        row["delta_mae"] = row[f"{MIXED}_mae"] - row[f"{TARGET}_mae"]
        row["mixed_worse_mae"] = bool(row["delta_mae"] > 0)
        rows.append(row)
    return pd.DataFrame(rows)


def pairwise_inversion_rate(y: np.ndarray, pred_a: np.ndarray, pred_b: np.ndarray, *, n_pairs: int, seed: int) -> dict[str, float]:
    """Among random pairs, how often a method inverts the true order."""

    rng = np.random.default_rng(int(seed))
    n = len(y)
    if n < 2:
        return {"n_pairs": 0, "a_inversion": float("nan"), "b_inversion": float("nan")}
    i = rng.integers(0, n, size=n_pairs)
    j = rng.integers(0, n, size=n_pairs)
    keep = i != j
    i, j = i[keep], j[keep]
    dy = y[i] - y[j]
    valid = np.abs(dy) > 1e-12
    i, j, dy = i[valid], j[valid], dy[valid]
    if len(dy) == 0:
        return {"n_pairs": 0, "a_inversion": float("nan"), "b_inversion": float("nan")}
    inv_a = ((pred_a[i] - pred_a[j]) * dy) < 0
    inv_b = ((pred_b[i] - pred_b[j]) * dy) < 0
    mixed_new = inv_a & ~inv_b
    target_new = inv_b & ~inv_a
    return {
        "n_pairs": float(len(dy)),
        "a_inversion": float(np.mean(inv_a)),
        "b_inversion": float(np.mean(inv_b)),
        "a_introduces_inversion": float(np.mean(mixed_new)),
        "b_introduces_inversion": float(np.mean(target_new)),
    }


def y_bin_heterogeneity(frame: pd.DataFrame) -> pd.DataFrame:
    y = frame["y_true"].to_numpy(dtype=float)
    bins = [-0.01, 0.05, 0.20, 0.50, 1.01]
    labels = ["[0,0.05)", "[0.05,0.20)", "[0.20,0.50)", "[0.50,1]"]
    assigned = pd.cut(y, bins=bins, labels=labels, include_lowest=True)
    rows = []
    for label in labels:
        mask = assigned == label
        part = frame.loc[mask]
        if len(part) == 0:
            continue
        yy = part["y_true"].to_numpy(dtype=float)
        mixed = part[MIXED].to_numpy(dtype=float)
        target = part[TARGET].to_numpy(dtype=float)
        rows.append(
            {
                "y_bin": str(label),
                "n": int(len(part)),
                "mixed_mae": mae_safe(yy, mixed),
                "target_mae": mae_safe(yy, target),
                "mixed_spearman": spearman_safe(yy, mixed).value,
                "target_spearman": spearman_safe(yy, target).value,
                "delta_mae": mae_safe(yy, mixed) - mae_safe(yy, target),
                "mean_residual_mixed": float(np.nanmean(mixed - yy)),
                "mean_residual_target": float(np.nanmean(target - yy)),
            }
        )
    return pd.DataFrame(rows)


def concentration(loci: pd.DataFrame) -> dict[str, Any]:
    work = loci.dropna(subset=["delta_mae"]).copy()
    if work.empty:
        return {"n_loci": 0}
    work["excess"] = work["delta_mae"].clip(lower=0) * work["n"]
    total_excess = float(work["excess"].sum())
    work = work.sort_values("excess", ascending=False)
    work["cum_share"] = work["excess"].cumsum() / total_excess if total_excess > 0 else 0.0
    n = len(work)
    top10 = work.head(max(1, int(np.ceil(0.10 * n))))
    top1 = work.head(max(1, int(np.ceil(0.01 * n))))
    return {
        "n_loci": int(n),
        "n_loci_mixed_worse": int((work["delta_mae"] > 0).sum()),
        "n_loci_mixed_better": int((work["delta_mae"] < 0).sum()),
        "share_loci_mixed_worse": float((work["delta_mae"] > 0).mean()),
        "total_positive_excess_mae_mass": total_excess,
        "top_10pct_loci_share_of_excess": float(top10["excess"].sum() / total_excess) if total_excess else float("nan"),
        "top_1pct_loci_share_of_excess": float(top1["excess"].sum() / total_excess) if total_excess else float("nan"),
        "median_delta_mae": float(work["delta_mae"].median()),
        "mean_delta_mae": float(work["delta_mae"].mean()),
    }


def bootstrap_loci(frame: pd.DataFrame, *, n_boot: int = 400, seed: int) -> dict[str, Any]:
    labels = frame["target_locus_id"].astype(str)
    groups = {str(k): np.asarray(v, dtype=int) for k, v in labels.groupby(labels).groups.items()}
    unique = np.asarray(list(groups), dtype=object)
    y = frame["y_true"].to_numpy(dtype=float)
    mixed = frame[MIXED].to_numpy(dtype=float)
    target = frame[TARGET].to_numpy(dtype=float)
    rng = np.random.default_rng(int(seed))
    d_mae = []
    d_rho = []
    for _ in range(int(n_boot)):
        draw = rng.choice(unique, size=len(unique), replace=True)
        idx = np.concatenate([groups[loc] for loc in draw])
        yy, mm, tt = y[idx], mixed[idx], target[idx]
        mae_m = mae_safe(yy, mm)
        mae_t = mae_safe(yy, tt)
        rho_m = spearman_safe(yy, mm)
        rho_t = spearman_safe(yy, tt)
        d_mae.append(mae_m - mae_t)
        if rho_m.status == "ok" and rho_t.status == "ok":
            d_rho.append(rho_m.value - rho_t.value)
    d_mae_a = np.asarray(d_mae, dtype=float)
    d_rho_a = np.asarray(d_rho, dtype=float)
    return {
        "n_boot": int(n_boot),
        "n_loci": int(len(unique)),
        "delta_mae_mean": float(np.mean(d_mae_a)),
        "delta_mae_ci95": [float(np.quantile(d_mae_a, 0.025)), float(np.quantile(d_mae_a, 0.975))],
        "delta_spearman_mean": float(np.mean(d_rho_a)) if len(d_rho_a) else float("nan"),
        "delta_spearman_ci95": (
            [float(np.quantile(d_rho_a, 0.025)), float(np.quantile(d_rho_a, 0.975))]
            if len(d_rho_a)
            else [None, None]
        ),
        "share_boot_mixed_worse_mae": float(np.mean(d_mae_a > 0)),
        "share_boot_mixed_worse_spearman": float(np.mean(d_rho_a < 0)) if len(d_rho_a) else float("nan"),
        "unit": "resampled target_locus_id, not seeds or rows",
    }


def crossfit_affine(frame: pd.DataFrame, *, seed: int) -> dict[str, Any]:
    """Fit y ~ pred on develop loci; score on evaluate loci. 2-fold by locus."""

    loci = np.array(sorted(frame["target_locus_id"].astype(str).unique()), dtype=object)
    rng = np.random.default_rng(int(seed) + 3)
    rng.shuffle(loci)
    mid = len(loci) // 2
    folds = [set(loci[:mid].tolist()), set(loci[mid:].tolist())]
    rows = []
    for i, dev in enumerate(folds):
        ev = folds[1 - i]
        dev_mask = frame["target_locus_id"].astype(str).isin(dev)
        ev_mask = frame["target_locus_id"].astype(str).isin(ev)
        y_dev = frame.loc[dev_mask, "y_true"].to_numpy(dtype=float)
        y_ev = frame.loc[ev_mask, "y_true"].to_numpy(dtype=float)
        fold_row: dict[str, Any] = {"fold": i, "n_dev_loci": len(dev), "n_ev_loci": len(ev)}
        for name in (MIXED, TARGET):
            p_dev = frame.loc[dev_mask, name].to_numpy(dtype=float)
            p_ev = frame.loc[ev_mask, name].to_numpy(dtype=float)
            mask = np.isfinite(p_dev) & np.isfinite(y_dev)
            if mask.sum() < 3:
                fold_row[f"{name}_affine_skipped"] = True
                continue
            model = LinearRegression().fit(p_dev[mask].reshape(-1, 1), y_dev[mask])
            cal = model.predict(p_ev.reshape(-1, 1))
            raw = spearman_safe(y_ev, p_ev)
            fitted = spearman_safe(y_ev, cal)
            fold_row[f"{name}_slope"] = float(model.coef_[0])
            fold_row[f"{name}_intercept"] = float(model.intercept_)
            fold_row[f"{name}_raw_mae"] = mae_safe(y_ev, p_ev)
            fold_row[f"{name}_cal_mae"] = mae_safe(y_ev, cal)
            fold_row[f"{name}_raw_spearman"] = raw.value
            fold_row[f"{name}_cal_spearman"] = fitted.value
        rows.append(fold_row)
    return {
        "protocol": "locus_grouped_2fold_affine_on_predictions",
        "uses_eval_labels_for_scoring_only": True,
        "fit_on_same_rows_as_score": False,
        "discovery_set": True,
        "not_a_confirmatory_tfm_claim": True,
        "folds": rows,
    }


def diagnose_seed(seed: int, root: Path | None = None, *, n_boot: int = 400) -> dict[str, Any]:
    frame = load_prediction_seed(seed, root)
    loci = locus_table(frame)
    rankable = loci[loci["within_locus_rankable"]]
    y = frame["y_true"].to_numpy(dtype=float)
    inv = pairwise_inversion_rate(
        y,
        frame[MIXED].to_numpy(dtype=float),
        frame[TARGET].to_numpy(dtype=float),
        n_pairs=30000,
        seed=seed,
    )
    return {
        "seed": int(seed),
        "k_unique": sorted({int(x) for x in frame["k"].unique()}),
        "global": _global_metrics(frame),
        "locus_size": {
            "n_loci": int(len(loci)),
            "n_singleton": int((loci["n"] == 1).sum()),
            "n_ge2": int((loci["n"] >= 2).sum()),
            "n_within_locus_rankable": int(len(rankable)),
            "within_locus_macro_delta_spearman": float(rankable["delta_spearman"].mean())
            if len(rankable)
            else float("nan"),
            "within_locus_share_mixed_worse_rank": float((rankable["delta_spearman"] < 0).mean())
            if len(rankable)
            else float("nan"),
        },
        "concentration": concentration(loci),
        "bootstrap": bootstrap_loci(frame, n_boot=n_boot, seed=seed),
        "heterogeneity": y_bin_heterogeneity(frame).to_dict(orient="records"),
        "pairwise_inversion": inv,
        "crossfit_affine": crossfit_affine(frame, seed=seed),
        "loci": loci,
    }


def run_conflict_diagnosis(
    output_dir: str | Path | None = None,
    *,
    root: Path | None = None,
    seeds: tuple[int, ...] = SEEDS,
    n_boot: int = 400,
) -> dict[str, Any]:
    destination = Path(output_dir) if output_dir else experiment_path("runs", "conflict_diagnosis_64shot")
    destination.mkdir(parents=True, exist_ok=True)
    write_run_record(
        destination / "run_record.json",
        {"task": "round2_r1_conflict_diagnosis", "discovery_set": True},
    )
    inv = inventory(root)
    (destination / "inventory.json").write_text(json.dumps(inv, indent=2) + "\n", encoding="utf-8")
    seed_summaries = []
    all_loci = []
    for seed in seeds:
        result = diagnose_seed(int(seed), root, n_boot=n_boot)
        loci = result.pop("loci")
        loci.insert(0, "seed", int(seed))
        loci.to_csv(destination / f"locus_metrics_seed_{seed}.csv", index=False)
        all_loci.append(loci)
        pd.DataFrame(result["heterogeneity"]).to_csv(
            destination / f"y_bins_seed_{seed}.csv", index=False
        )
        seed_summaries.append(result)
        (destination / f"seed_{seed}.json").write_text(
            json.dumps(result, indent=2, default=_json_default) + "\n", encoding="utf-8"
        )
    concat = pd.concat(all_loci, ignore_index=True)
    concat.to_csv(destination / "locus_metrics_all_seeds.csv", index=False)
    global_rows = [{"seed": s["seed"], **s["global"]} for s in seed_summaries]
    pd.DataFrame(global_rows).to_csv(destination / "global_by_seed.csv", index=False)
    payload = {
        "evidence_class": "reanalysis_of_seen_discovery_predictions",
        "not_a_new_tabpfn3_run": True,
        "not_a_confirmatory_claim": True,
        "inventory": inv,
        "seeds": list(seeds),
        "n_boot_per_seed": n_boot,
        "global_by_seed": global_rows,
        "pooled_seed_mean": {
            "target_spearman": float(np.mean([r[f"{TARGET}_spearman"] for r in global_rows])),
            "mixed_spearman": float(np.mean([r[f"{MIXED}_spearman"] for r in global_rows])),
            "target_mae": float(np.mean([r[f"{TARGET}_mae"] for r in global_rows])),
            "mixed_mae": float(np.mean([r[f"{MIXED}_mae"] for r in global_rows])),
            "V_mae": float(np.mean([r["V_mae"] for r in global_rows])),
            "V_neg_spearman": float(np.mean([r["V_neg_spearman"] for r in global_rows])),
            "seeds_are_technical_repeats_not_biological_tasks": True,
        },
        "locus_bootstrap_per_seed": [s["bootstrap"] for s in seed_summaries],
        "concentration_per_seed": [s["concentration"] for s in seed_summaries],
        "within_locus": [s["locus_size"] for s in seed_summaries],
        "pairwise_inversion": [s["pairwise_inversion"] for s in seed_summaries],
        "crossfit_affine": [s["crossfit_affine"] for s in seed_summaries],
    }
    (destination / "summary.json").write_text(
        json.dumps(payload, indent=2, default=_json_default) + "\n", encoding="utf-8"
    )
    return {"output_dir": str(destination), **payload}


def _json_default(value: Any) -> Any:
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if isinstance(value, Path):
        return str(value)
    raise TypeError(type(value))
