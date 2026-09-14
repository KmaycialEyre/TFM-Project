from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from .metrics import mae_safe, spearman_safe


@dataclass(frozen=True)
class ReliabilityReport:
    coverage: float
    ranking_agreement: float
    ranking_status: str
    residual_mae: float
    n_source: int
    n_target: int
    weight: float
    fallback: str
    identifiable: bool
    notes: str
    version: str = "v1"
    residual_normalized: float = float("nan")

    def as_dict(self) -> dict[str, float | int | str | bool]:
        return asdict(self)


def label_scale_factor(y: np.ndarray) -> float:
    """Robust label scale. Makes 0-1 and 0-100 residuals comparable."""

    values = np.asarray(y, dtype=float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        mag = float(np.max(np.abs(values))) if values.size else 1.0
        return mag if mag > 1e-8 else 1.0
    q75, q25 = np.quantile(values, [0.75, 0.25])
    iqr = float(q75 - q25)
    if iqr > 1e-8:
        return iqr
    std = float(np.std(values))
    if std > 1e-8:
        return std
    mag = float(np.max(np.abs(values)))
    return mag if mag > 1e-8 else 1.0


def coverage_score(query_x: np.ndarray, source_x: np.ndarray, *, neighbors: int = 8) -> float:
    if len(source_x) == 0 or len(query_x) == 0:
        return 0.0
    scaler = StandardScaler()
    src = scaler.fit_transform(np.asarray(source_x, dtype=float))
    qry = scaler.transform(np.asarray(query_x, dtype=float))
    k = min(int(neighbors), len(src))
    nn = NearestNeighbors(n_neighbors=k)
    nn.fit(src)
    distances, _ = nn.kneighbors(qry)
    median = float(np.median(distances))
    return float(1.0 / (1.0 + median))


def affine_calibration(y_hat: np.ndarray, y_true: np.ndarray) -> tuple[float, float]:
    pred = np.asarray(y_hat, dtype=float).reshape(-1, 1)
    truth = np.asarray(y_true, dtype=float)
    mask = np.isfinite(pred.reshape(-1)) & np.isfinite(truth)
    if mask.sum() < 2:
        return 1.0, 0.0
    model = LinearRegression()
    model.fit(pred[mask], truth[mask])
    return float(model.coef_[0]), float(model.intercept_)


def apply_affine(y_hat: np.ndarray, slope: float, intercept: float) -> np.ndarray:
    return slope * np.asarray(y_hat, dtype=float) + intercept


def leave_one_out_affine(y_hat: np.ndarray, y_true: np.ndarray) -> tuple[np.ndarray, float]:
    pred = np.asarray(y_hat, dtype=float)
    truth = np.asarray(y_true, dtype=float)
    out = np.full_like(pred, np.nan, dtype=float)
    if len(pred) < 3:
        return out, float("nan")
    for i in range(len(pred)):
        mask = np.ones(len(pred), dtype=bool)
        mask[i] = False
        slope, intercept = affine_calibration(pred[mask], truth[mask])
        out[i] = slope * pred[i] + intercept
    return out, mae_safe(truth, out)


def coverage_score_v2(query_x: np.ndarray, source_x: np.ndarray, *, neighbors: int = 8) -> float:
    """Coverage after standardizing X and dividing distance by sqrt(d).

    v1 Euclidean median grows when features are duplicated. Dividing by sqrt(d)
    is invariant to copying the entire feature block.
    """

    if len(source_x) == 0 or len(query_x) == 0:
        return 0.0
    scaler = StandardScaler()
    src = scaler.fit_transform(np.asarray(source_x, dtype=float))
    qry = scaler.transform(np.asarray(query_x, dtype=float))
    d = max(int(src.shape[1]), 1)
    k = min(int(neighbors), len(src))
    nn = NearestNeighbors(n_neighbors=k)
    nn.fit(src)
    distances, _ = nn.kneighbors(qry)
    median = float(np.median(distances / np.sqrt(d)))
    return float(1.0 / (1.0 + median))


def reliability_from_shots(
    *,
    source_x: np.ndarray,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    shot_pred_source: np.ndarray,
    query_x: np.ndarray,
    n_source: int,
) -> ReliabilityReport:
    k = int(len(shot_y))
    coverage = coverage_score(query_x if len(query_x) else shot_x, source_x)
    rank = spearman_safe(shot_y, shot_pred_source) if k else spearman_safe([], [])
    residual = mae_safe(shot_y, shot_pred_source) if k else float("nan")

    if k == 0:
        return ReliabilityReport(
            coverage=coverage,
            ranking_agreement=float("nan"),
            ranking_status="n_a",
            residual_mae=float("nan"),
            n_source=int(n_source),
            n_target=0,
            weight=1.0 if coverage >= 0.35 else 0.5,
            fallback="source_only_k0",
            identifiable=False,
            notes="k=0: target-only is N/A; source used with coverage-only caution.",
        )
    if k == 1:
        return ReliabilityReport(
            coverage=coverage,
            ranking_agreement=float("nan"),
            ranking_status="n_a",
            residual_mae=residual,
            n_source=int(n_source),
            n_target=1,
            weight=0.35 * coverage,
            fallback="k1_shrink",
            identifiable=False,
            notes="k=1 cannot identify ranking conflict; shrink toward the single shot.",
        )

    if rank.status != "ok":
        weight = 0.25 * coverage
        return ReliabilityReport(
            coverage=coverage,
            ranking_agreement=rank.value,
            ranking_status=rank.status,
            residual_mae=residual,
            n_source=int(n_source),
            n_target=k,
            weight=weight,
            fallback="target_only",
            identifiable=False,
            notes="shots are constant or source predictions unrankable; fall back.",
        )

    conflict = max(0.0, 1.0 - max(float(rank.value), 0.0))
    residual_term = 0.0 if not np.isfinite(residual) else float(np.tanh(residual))
    raw = coverage * (1.0 - 0.65 * conflict) * (1.0 - 0.35 * residual_term)
    # Shrink reliability toward unknown when k is small.
    shrink = k / (k + 8.0)
    weight = float(np.clip(raw * shrink, 0.0, 1.0))
    fallback = "blend" if weight >= 0.20 else "target_only"
    return ReliabilityReport(
        coverage=coverage,
        ranking_agreement=float(rank.value),
        ranking_status=rank.status,
        residual_mae=residual,
        n_source=int(n_source),
        n_target=k,
        weight=weight,
        fallback=fallback,
        identifiable=True,
        notes=(
            "v1: residual uses raw MAE. tanh(MAE) changes if labels are 0-1 vs 0-100. "
            "coverage uses standardized X but Euclidean distance still grows if features "
            "are duplicated. Historical method; not an oracle V."
        ),
        version="v1",
        residual_normalized=float("nan"),
    )


def reliability_from_shots_v2(
    *,
    source_x: np.ndarray,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    shot_pred_source: np.ndarray,
    query_x: np.ndarray,
    n_source: int,
) -> ReliabilityReport:
    """Scale-normalized residual and dimension-normalized coverage.

    Does not replace ``reliability_from_shots``. Thresholds stay comparable
    (weight>=0.20 blends) so v1/v2 can be contrasted on the same jobs.
    """

    k = int(len(shot_y))
    coverage = coverage_score_v2(query_x if len(query_x) else shot_x, source_x)
    rank = spearman_safe(shot_y, shot_pred_source) if k else spearman_safe([], [])
    residual = mae_safe(shot_y, shot_pred_source) if k else float("nan")
    scale = label_scale_factor(shot_y if k else np.asarray([0.0, 1.0]))
    residual_norm = float(residual / scale) if np.isfinite(residual) else float("nan")

    if k == 0:
        return ReliabilityReport(
            coverage=coverage,
            ranking_agreement=float("nan"),
            ranking_status="n_a",
            residual_mae=float("nan"),
            n_source=int(n_source),
            n_target=0,
            weight=1.0 if coverage >= 0.35 else 0.5,
            fallback="source_only_k0",
            identifiable=False,
            notes="v2 k=0: target-only is N/A; coverage uses distance/sqrt(d).",
            version="v2",
            residual_normalized=float("nan"),
        )
    if k == 1:
        return ReliabilityReport(
            coverage=coverage,
            ranking_agreement=float("nan"),
            ranking_status="n_a",
            residual_mae=residual,
            n_source=int(n_source),
            n_target=1,
            weight=0.35 * coverage,
            fallback="k1_shrink",
            identifiable=False,
            notes="v2 k=1 cannot identify ranking conflict; weight polarity matches k>=2 (source weight).",
            version="v2",
            residual_normalized=residual_norm,
        )

    if rank.status != "ok":
        weight = 0.25 * coverage
        return ReliabilityReport(
            coverage=coverage,
            ranking_agreement=rank.value,
            ranking_status=rank.status,
            residual_mae=residual,
            n_source=int(n_source),
            n_target=k,
            weight=weight,
            fallback="target_only",
            identifiable=False,
            notes="v2: shots constant or source predictions unrankable; fall back.",
            version="v2",
            residual_normalized=residual_norm,
        )

    conflict = max(0.0, 1.0 - max(float(rank.value), 0.0))
    residual_term = 0.0 if not np.isfinite(residual_norm) else float(np.tanh(residual_norm))
    raw = coverage * (1.0 - 0.65 * conflict) * (1.0 - 0.35 * residual_term)
    shrink = k / (k + 8.0)
    weight = float(np.clip(raw * shrink, 0.0, 1.0))
    fallback = "blend" if weight >= 0.20 else "target_only"
    return ReliabilityReport(
        coverage=coverage,
        ranking_agreement=float(rank.value),
        ranking_status=rank.status,
        residual_mae=residual,
        n_source=int(n_source),
        n_target=k,
        weight=weight,
        fallback=fallback,
        identifiable=True,
        notes="v2: residual = MAE / label IQR; coverage distance / sqrt(d). Not an oracle V.",
        version="v2",
        residual_normalized=residual_norm,
    )
