from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from .backends import fit_backend
from .metrics import mae_safe
from .reliability import affine_calibration, apply_affine, label_scale_factor


CANDIDATES = ("source", "affine_source", "target", "fixed_blend")


@dataclass(frozen=True)
class SelectorDecision:
    name: str
    status: str
    risks: dict[str, float]
    chosen_risk: float
    margin: float
    n_folds: int
    notes: str
    mix_weight: float = 0.5
    min_gap: float = 0.0
    version: str = "shot_cv_v1"

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _fold_ids(n: int, n_folds: int) -> np.ndarray:
    if n <= 0:
        return np.empty(0, dtype=int)
    return np.arange(n, dtype=int) % int(n_folds)


def grouped_shot_risks(
    *,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    shot_pred_source: np.ndarray,
    shot_groups: np.ndarray | None = None,
    backend: str = "extratrees",
    seed: int = 0,
    mix_weight: float = 0.5,
    min_folds: int = 2,
) -> dict[str, Any]:
    """Compare candidates on held-out shots. Risk is MAE / label IQR."""

    y = np.asarray(shot_y, dtype=float)
    x = np.asarray(shot_x, dtype=float)
    src_pred = np.asarray(shot_pred_source, dtype=float)
    k = int(len(y))
    scale = label_scale_factor(y)
    groups = np.asarray(shot_groups) if shot_groups is not None else np.arange(k)
    unique_groups = np.unique(groups)
    n_groups = int(len(unique_groups))
    if k < 2 or n_groups < int(min_folds):
        return {
            "status": "uncertain",
            "reason": "too_few_shot_groups_for_cv",
            "n_folds": 0,
            "n_groups": n_groups,
            "k": k,
            "label_scale": scale,
            "risks": {name: float("nan") for name in CANDIDATES},
        }

    n_folds = min(4, n_groups)
    rng = np.random.default_rng(int(seed) + 91)
    assigned = unique_groups.copy()
    rng.shuffle(assigned)
    fold_of = {g: int(i % n_folds) for i, g in enumerate(assigned.tolist())}
    fold = np.array([fold_of[g] for g in groups.tolist()], dtype=int)

    acc: dict[str, list[float]] = {name: [] for name in CANDIDATES}
    used_folds = 0
    for f in range(n_folds):
        test = fold == f
        train = ~test
        if int(test.sum()) == 0 or int(train.sum()) == 0:
            continue
        y_te = y[test]
        src_te = src_pred[test]
        acc["source"].append(mae_safe(y_te, src_te))

        if int(train.sum()) >= 2 and np.isfinite(src_pred[train]).sum() >= 2:
            slope, intercept = affine_calibration(src_pred[train], y[train])
            aff_te = apply_affine(src_te, slope, intercept)
        else:
            aff_te = src_te
        acc["affine_source"].append(mae_safe(y_te, aff_te))

        target_te = np.full(int(test.sum()), np.nan)
        if int(train.sum()) >= 2:
            model = fit_backend(backend, x[train], y[train], seed=int(seed) + f, allow_tabpfn=False)
            target_te = model.predict(x[test])
            acc["target"].append(mae_safe(y_te, target_te))
        blend = mix_weight * aff_te + (1.0 - mix_weight) * np.where(
            np.isfinite(target_te), target_te, aff_te
        )
        acc["fixed_blend"].append(mae_safe(y_te, blend))
        used_folds += 1

    risks = {
        name: float(np.mean(vals) / scale) if vals else float("nan") for name, vals in acc.items()
    }
    status = "ok" if used_folds >= int(min_folds) else "uncertain"
    return {
        "status": status,
        "reason": "ok" if status == "ok" else "too_few_successful_folds",
        "n_folds": int(used_folds),
        "n_groups": n_groups,
        "k": k,
        "label_scale": scale,
        "risks": risks,
    }


def decide_from_risks(
    risks: dict[str, float],
    *,
    status: str,
    n_folds: int,
    min_gap: float,
    mix_weight: float,
    notes: str = "",
) -> SelectorDecision:
    finite = {k: v for k, v in risks.items() if np.isfinite(v)}
    if status != "ok" or len(finite) < 2:
        return SelectorDecision(
            name="uncertain",
            status="uncertain",
            risks={k: float(v) if np.isfinite(v) else float("nan") for k, v in risks.items()},
            chosen_risk=float("nan"),
            margin=float("nan"),
            n_folds=int(n_folds),
            notes=notes or "shot CV cannot stably compare candidates; no fake safety claim.",
            mix_weight=float(mix_weight),
            min_gap=float(min_gap),
        )
    ordered = sorted(finite.items(), key=lambda kv: kv[1])
    best_name, best_risk = ordered[0]
    second = ordered[1][1] if len(ordered) > 1 else float("nan")
    margin = float(second - best_risk) if np.isfinite(second) else float("nan")
    if np.isfinite(margin) and margin < float(min_gap):
        return SelectorDecision(
            name="uncertain",
            status="uncertain",
            risks=dict(finite),
            chosen_risk=float(best_risk),
            margin=margin,
            n_folds=int(n_folds),
            notes=f"best={best_name} but margin {margin:.4f} < min_gap {min_gap}; uncertain.",
            mix_weight=float(mix_weight),
            min_gap=float(min_gap),
        )
    return SelectorDecision(
        name=best_name,
        status="ok",
        risks=dict(finite),
        chosen_risk=float(best_risk),
        margin=margin,
        n_folds=int(n_folds),
        notes=notes or f"selected {best_name} by scale-normalized shot-CV MAE.",
        mix_weight=float(mix_weight),
        min_gap=float(min_gap),
    )


def select_by_shot_cv(
    *,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    shot_pred_source: np.ndarray,
    shot_groups: np.ndarray | None = None,
    backend: str = "extratrees",
    seed: int = 0,
    mix_weight: float = 0.5,
    min_gap: float = 0.0,
    min_folds: int = 2,
) -> SelectorDecision:
    raw = grouped_shot_risks(
        shot_x=shot_x,
        shot_y=shot_y,
        shot_pred_source=shot_pred_source,
        shot_groups=shot_groups,
        backend=backend,
        seed=seed,
        mix_weight=mix_weight,
        min_folds=min_folds,
    )
    return decide_from_risks(
        raw["risks"],
        status=str(raw["status"]),
        n_folds=int(raw["n_folds"]),
        min_gap=min_gap,
        mix_weight=mix_weight,
        notes=str(raw.get("reason", "")),
    )


def simulate_decision(risks: dict[str, float], min_gap: float, mix_weight: float = 0.5) -> SelectorDecision:
    finite = {k: v for k, v in risks.items() if v is not None and np.isfinite(v)}
    status = "ok" if len(finite) >= 2 else "uncertain"
    return decide_from_risks(
        {k: float(v) if v is not None and np.isfinite(v) else float("nan") for k, v in risks.items()},
        status=status,
        n_folds=4,
        min_gap=min_gap,
        mix_weight=mix_weight,
        notes="offline replay of stored shot-CV risks",
    )
