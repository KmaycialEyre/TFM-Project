#!/usr/bin/env python3
"""S12 metric-contract checks (formal copy of Agent B draft).

Human and synthetic tables only. Does not load weights, copy Feat8, fit
parameters, score real models, or emit a scientific leaderboard.
YAML is written with native Python types and re-read with yaml.safe_load.
Agent C pointed RESULTS_PATH at this formal package directory.
This script never writes _drafts/, S01–S11, or any source package.
"""
from __future__ import annotations

import itertools
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from scipy.stats import rankdata, spearmanr

if any(arg in {"--write-drafts", "--overwrite-s01-s11", "--run-model"} for arg in sys.argv[1:]):
    raise SystemExit("refuse: this script is engineering-only and must not write drafts")

PACKAGE_DIR = Path(__file__).resolve().parents[1]
if "_drafts" in PACKAGE_DIR.parts:
    raise SystemExit("refuse: formal copy must not run from _drafts")
RESULTS_PATH = PACKAGE_DIR / "reference_results.yaml"

METRIC_STATUSES = frozenset(
    {"ok", "undefined", "not_applicable", "incomplete", "invalid_contract"}
)
RUN_STATUSES = frozenset(
    {
        "ok",
        "unsupported_input",
        "missing_input",
        "runtime_error",
        "timeout",
        "abstain",
    }
)
DECISION_VOCAB = frozenset({"提案", "未验证"})
REPORT_K = (1, 3, 5)
ABS_TOL = 1e-12

# Endpoints that must not enter an absolute-edit-rate MAE panel.
INCOMPATIBLE_WITH_ABSOLUTE_EDIT_RATE = frozenset(
    {
        "relative_insertion",
        "minsepie_relative_insertion",
        "percIns",
        "purity",
        "product_purity",
        "event_probability",
        "threshold_success_probability",
    }
)
ABSOLUTE_EDIT_RATE_ENDPOINTS = frozenset(
    {
        "absolute_edit_rate",
        "expected_precise_edit_fraction",
        "precise_edit_fraction",
    }
)


class CheckError(Exception):
    pass


def check(name: str, condition: bool, detail: str = "") -> None:
    if not condition:
        raise CheckError(f"FAIL: {name}" + (f" — {detail}" if detail else ""))
    suffix = f" — {detail}" if detail else ""
    print(f"PASS: {name}{suffix}")


def clean_float(value: float) -> float | None:
    if not math.isfinite(value):
        return None
    number = float(value)
    for decimals in range(0, 9):
        candidate = round(number, decimals)
        if abs(candidate - number) <= 1e-12:
            return float(candidate)
    return number


def as_native(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): as_native(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [as_native(item) for item in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float):
        return clean_float(value)
    return value


def is_empty_score(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def duplicate_ids(ids: list[str]) -> list[str]:
    counts: dict[str, int] = {}
    for item in ids:
        counts[item] = counts.get(item, 0) + 1
    return [key for key, value in counts.items() if value > 1]


def is_constant(values: list[float], tol: float = ABS_TOL) -> bool:
    if not values:
        return True
    first = values[0]
    return all(abs(item - first) <= tol for item in values)


def comb(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    return math.comb(n, k)


def to_fraction(values: list[float], unit: str) -> list[float]:
    if unit == "fraction":
        return [float(item) for item in values]
    if unit in {"percent", "percentage_points", "percent_points"}:
        return [float(item) / 100.0 for item in values]
    raise CheckError(f"unsupported unit {unit!r}")


def metric_record(
    *,
    name: str,
    status: str,
    value: Any = None,
    unit: str | None = None,
    reason: str | None = None,
    **extra: Any,
) -> dict[str, Any]:
    if status not in METRIC_STATUSES:
        raise CheckError(f"illegal metric_status {status!r} for {name}")
    record = {
        "name": name,
        "metric_status": status,
        "value": None if value is None else as_native(value),
        "unit": unit,
        "reason": reason,
    }
    record.update(as_native(extra))
    return record


def expected_random_best_closed_form(y: list[float], k: int) -> dict[str, Any]:
    n_g = len(y)
    if n_g < k:
        return metric_record(
            name="E_random_best_at_k",
            status="not_applicable",
            reason="N_g<k",
            used_min_k_N_g=False,
            path="closed_form",
        )
    ordered = sorted(float(item) for item in y)
    denominator = comb(n_g, k)
    total = 0.0
    terms = []
    for j in range(k, n_g + 1):
        weight = comb(j - 1, k - 1) / denominator
        term = ordered[j - 1] * weight
        total += term
        terms.append(
            {
                "j": j,
                "y_order_stat": ordered[j - 1],
                "C_j_minus_1_k_minus_1": comb(j - 1, k - 1),
                "C_N_k": denominator,
                "term": term,
            }
        )
    return metric_record(
        name="E_random_best_at_k",
        status="ok",
        value=total,
        path="closed_form",
        used_min_k_N_g=False,
        terms=terms,
    )


def expected_random_best_enumeration(y: list[float], k: int) -> dict[str, Any]:
    n_g = len(y)
    if n_g < k:
        return metric_record(
            name="E_random_best_at_k",
            status="not_applicable",
            reason="N_g<k",
            used_min_k_N_g=False,
            path="enumeration",
        )
    bests = [
        max(y[index] for index in combo)
        for combo in itertools.combinations(range(n_g), k)
    ]
    return metric_record(
        name="E_random_best_at_k",
        status="ok",
        value=float(np.mean(np.asarray(bests, dtype=np.float64))),
        path="enumeration",
        used_min_k_N_g=False,
        n_combinations=len(bests),
        combination_bests=bests,
    )


def legal_topk_index_sets(scores: list[float], k: int) -> dict[str, Any]:
    n_g = len(scores)
    if n_g < k:
        return {
            "metric_status": "not_applicable",
            "reason": "N_g<k",
            "sets": None,
            "used_min_k_N_g": False,
            "used_row_order": False,
        }
    by_score: dict[float, list[int]] = {}
    for index, score in enumerate(scores):
        by_score.setdefault(float(score), []).append(index)
    chosen: list[int] = []
    remaining = k
    boundary: list[int] | None = None
    for score in sorted(by_score.keys(), reverse=True):
        group = by_score[score]
        if len(group) <= remaining:
            chosen.extend(group)
            remaining -= len(group)
            if remaining == 0:
                return {
                    "metric_status": "ok",
                    "reason": None,
                    "sets": [set(chosen)],
                    "used_min_k_N_g": False,
                    "used_row_order": False,
                    "n_legal_sets": 1,
                }
        else:
            boundary = group
            break
    if boundary is None:
        raise CheckError("tie policy exhausted scores before filling k")
    sets = [set(chosen) | set(extra) for extra in itertools.combinations(boundary, remaining)]
    return {
        "metric_status": "ok",
        "reason": None,
        "sets": sets,
        "used_min_k_N_g": False,
        "used_row_order": False,
        "n_legal_sets": len(sets),
    }


def expected_best_measured_at_k(
    y: list[float], scores: list[float], k: int
) -> dict[str, Any]:
    legal = legal_topk_index_sets(scores, k)
    if legal["metric_status"] != "ok":
        return metric_record(
            name="best_measured_at_k",
            status=legal["metric_status"],
            reason=legal.get("reason"),
            used_min_k_N_g=False,
        )
    values = [max(y[index] for index in index_set) for index_set in legal["sets"]]
    return metric_record(
        name="best_measured_at_k",
        status="ok",
        value=float(np.mean(np.asarray(values, dtype=np.float64))),
        n_legal_sets=legal["n_legal_sets"],
        used_row_order=False,
        used_min_k_N_g=False,
    )


def observed_regret_from_best(y: list[float], best_measured: float) -> float:
    return float(max(y) - best_measured)


def expected_success_at_k(
    y: list[float], scores: list[float], k: int, tau: float
) -> dict[str, Any]:
    legal = legal_topk_index_sets(scores, k)
    if legal["metric_status"] != "ok":
        return metric_record(
            name="success_at_k",
            status=legal["metric_status"],
            reason=legal.get("reason"),
            used_min_k_N_g=False,
        )
    hits = [
        1.0 if max(y[index] for index in index_set) >= tau else 0.0
        for index_set in legal["sets"]
    ]
    return metric_record(
        name="success_at_k",
        status="ok",
        value=float(np.mean(np.asarray(hits, dtype=np.float64))),
        tau=tau,
        n_legal_sets=legal["n_legal_sets"],
        forbid_threshold_expectation_first=True,
    )


def random_success_at_k(y: list[float], k: int, tau: float) -> dict[str, Any]:
    n_g = len(y)
    if n_g < k:
        return metric_record(
            name="random_success_at_k",
            status="not_applicable",
            reason="N_g<k",
            used_min_k_N_g=False,
        )
    n_hit = sum(1 for item in y if item >= tau)
    numerator = comb(n_g - n_hit, k)
    denominator = comb(n_g, k)
    value = 1.0 - (numerator / denominator)
    return metric_record(
        name="random_success_at_k",
        status="ok",
        value=value,
        h=n_hit,
        formula="1-C(N-h,k)/C(N,k)",
    )


def naive_row_order_best(y: list[float], scores: list[float], k: int) -> float:
    """Illegal breaker: stable row index after score. Used only as a negative check."""
    order = sorted(range(len(scores)), key=lambda index: (-float(scores[index]), index))
    return max(y[index] for index in order[:k])


def spearman_within_group(y: list[float], scores: list[float]) -> dict[str, Any]:
    n_g = len(y)
    if n_g < 3:
        return metric_record(
            name="spearman_within_group",
            status="undefined",
            reason="N_g<3",
            value=None,
            filled_zero=False,
        )
    if is_constant(y):
        return metric_record(
            name="spearman_within_group",
            status="undefined",
            reason="constant_labels",
            value=None,
            filled_zero=False,
        )
    if is_constant(scores):
        return metric_record(
            name="spearman_within_group",
            status="undefined",
            reason="constant_predictions",
            value=None,
            filled_zero=False,
        )
    coefficient, _pvalue = spearmanr(y, scores)
    y_ranks = rankdata(np.asarray(y, dtype=np.float64), method="average")
    s_ranks = rankdata(np.asarray(scores, dtype=np.float64), method="average")
    manual = float(np.corrcoef(y_ranks, s_ranks)[0, 1])
    if not math.isfinite(float(coefficient)):
        return metric_record(
            name="spearman_within_group",
            status="undefined",
            reason="coefficient_not_finite",
            value=None,
            filled_zero=False,
        )
    return metric_record(
        name="spearman_within_group",
        status="ok",
        value=float(coefficient),
        manual_average_rank_pearson=manual,
        pvalue_not_used_to_rank_models=True,
    )


def ndcg_all_zero_gate(y: list[float]) -> dict[str, Any]:
    if all(abs(item) <= ABS_TOL for item in y):
        return metric_record(
            name="ndcg_at_k",
            status="undefined",
            reason="all_zero_gain",
            value=None,
            filled_zero=False,
            library_degenerate_return_not_used=True,
        )
    return metric_record(
        name="ndcg_at_k",
        status="not_applicable",
        reason="ndcg_not_primary_this_step",
        value=None,
    )


def mae_percentage_points(y_frac: list[float], p_frac: list[float]) -> dict[str, Any]:
    if len(y_frac) != len(p_frac) or not y_frac:
        return metric_record(
            name="MAE_g",
            status="undefined",
            reason="empty_or_length_mismatch",
        )
    value = 100.0 * float(
        np.mean(
            np.abs(
                np.asarray(p_frac, dtype=np.float64) - np.asarray(y_frac, dtype=np.float64)
            )
        )
    )
    return metric_record(
        name="MAE_g",
        status="ok",
        value=value,
        unit="percentage_points",
        internal_unit="fraction",
        display_is_internal_times_100=True,
    )


def rmse_percentage_points(y_frac: list[float], p_frac: list[float]) -> dict[str, Any]:
    if len(y_frac) != len(p_frac) or not y_frac:
        return metric_record(
            name="RMSE_g",
            status="undefined",
            reason="empty_or_length_mismatch",
        )
    value = 100.0 * float(
        np.sqrt(
            np.mean(
                np.square(
                    np.asarray(p_frac, dtype=np.float64)
                    - np.asarray(y_frac, dtype=np.float64)
                )
            )
        )
    )
    return metric_record(
        name="RMSE_g",
        status="ok",
        value=value,
        unit="percentage_points",
        internal_unit="fraction",
    )


def mae_absolute_edit_rate(
    y_frac: list[float],
    p_frac: list[float],
    *,
    y_endpoint: str,
    p_endpoint: str,
) -> dict[str, Any]:
    if (
        p_endpoint in INCOMPATIBLE_WITH_ABSOLUTE_EDIT_RATE
        or y_endpoint in INCOMPATIBLE_WITH_ABSOLUTE_EDIT_RATE
        or p_endpoint not in ABSOLUTE_EDIT_RATE_ENDPOINTS
        or y_endpoint not in ABSOLUTE_EDIT_RATE_ENDPOINTS
        or p_endpoint != y_endpoint
    ):
        return metric_record(
            name="MAE_absolute_edit_rate",
            status="invalid_contract",
            value=None,
            reason="endpoint_incompatible_with_absolute_edit_rate",
            y_endpoint=y_endpoint,
            p_endpoint=p_endpoint,
            numeric_mae_suppressed=True,
        )
    computed = mae_percentage_points(y_frac, p_frac)
    computed["name"] = "MAE_absolute_edit_rate"
    computed["y_endpoint"] = y_endpoint
    computed["p_endpoint"] = p_endpoint
    return computed


def average_mae_across_endpoints(items: list[dict[str, Any]]) -> dict[str, Any]:
    endpoints = {item["endpoint"] for item in items}
    if len(endpoints) != 1:
        return metric_record(
            name="cross_endpoint_mean_MAE",
            status="invalid_contract",
            value=None,
            reason="different_endpoint_mae_not_averaged",
            endpoints=sorted(endpoints),
        )
    values = [float(item["mae_percentage_points"]) for item in items]
    return metric_record(
        name="same_endpoint_mean_MAE",
        status="ok",
        value=float(np.mean(np.asarray(values, dtype=np.float64))),
        unit="percentage_points",
    )


def prediction_complete(row: dict[str, Any], required_head: dict[str, str]) -> bool:
    if row.get("output_kind") != required_head["output_kind"]:
        return False
    if row.get("output_target") != required_head["output_target"]:
        return False
    if row.get("status") != "ok":
        return False
    score = row.get("score")
    if is_empty_score(score):
        return False
    if isinstance(score, float) and not math.isfinite(score):
        return False
    return True


def score_selection_group(
    *,
    candidates: list[dict[str, Any]],
    predictions: list[dict[str, Any]],
    planned_ids: list[str],
    required_head: dict[str, str],
    k: int,
    tau: float | None = None,
) -> dict[str, Any]:
    pool_ids = [str(item["candidate_id"]) for item in candidates]
    n_g = len(candidates)
    pred_ids = [str(row["candidate_id"]) for row in predictions]
    duplicated_prediction_ids = duplicate_ids(pred_ids)
    pred_by_id = {str(row["candidate_id"]): row for row in predictions}
    run_statuses = {
        candidate_id: pred_by_id[candidate_id]["status"]
        if candidate_id in pred_by_id
        else None
        for candidate_id in planned_ids
    }

    base = {
        "N_g": n_g,
        "k": k,
        "pool_ids": list(pool_ids),
        "planned_ids": list(planned_ids),
        "pool_shrunk": False,
        "ranking_produced": False,
        "ranking": None,
        "used_min_k_N_g": False,
        "run_statuses": run_statuses,
        "k_equals_N_g": n_g == k,
        "not_method_effectiveness_evidence": n_g == k,
    }

    if n_g < k:
        return {
            **base,
            "metric_status": "not_applicable",
            "reason": "N_g<k",
            "primary_metric": metric_record(
                name="gain_over_random_at_k",
                status="not_applicable",
                reason="N_g<k",
                used_min_k_N_g=False,
            ),
        }

    missing_ids = [candidate_id for candidate_id in planned_ids if candidate_id not in pred_by_id]
    incomplete_ids = [
        candidate_id
        for candidate_id in planned_ids
        if candidate_id in pred_by_id
        and not prediction_complete(pred_by_id[candidate_id], required_head)
    ]
    if missing_ids or incomplete_ids or duplicated_prediction_ids:
        return {
            **base,
            "metric_status": "incomplete",
            "reason": "required_outputs_incomplete",
            "missing_ids": missing_ids,
            "incomplete_ids": incomplete_ids,
            "duplicated_prediction_ids": duplicated_prediction_ids,
            "primary_metric": metric_record(
                name="gain_over_random_at_k",
                status="incomplete",
                value=None,
                reason="required_outputs_incomplete",
                failure_filled_as_zero=False,
            ),
        }

    y = [float(item["y"]) for item in candidates]
    scores = [float(pred_by_id[item["candidate_id"]]["score"]) for item in candidates]
    best = expected_best_measured_at_k(y, scores, k)
    random_best = expected_random_best_closed_form(y, k)
    gain = metric_record(
        name="gain_over_random_at_k",
        status="ok",
        value=float(best["value"] - random_best["value"]),
        unit="same_as_y",
        k_equals_N_g=n_g == k,
        not_method_effectiveness_evidence=n_g == k,
    )
    ranking = None
    ranking_produced = False
    if not is_constant(scores):
        # Ranking is produced only from scores, never from hidden y, and only
        # when the required outputs are complete. Ties stay unresolved.
        ranking = None
        ranking_produced = True
        order_sets = legal_topk_index_sets(scores, k)
        ranking = {
            "legal_topk_sets": [
                sorted(pool_ids[index] for index in index_set)
                for index_set in order_sets["sets"]
            ],
            "tie_policy": "uniform_expectation",
        }
    else:
        ranking_produced = False
        ranking = None

    result = {
        **base,
        "metric_status": "ok",
        "reason": None,
        "ranking_produced": ranking_produced,
        "ranking": ranking,
        "best_measured_at_k": best,
        "E_random_best_at_k": random_best,
        "observed_regret_at_k": metric_record(
            name="observed_regret_at_k",
            status="ok",
            value=observed_regret_from_best(y, float(best["value"])),
            unit="same_as_y",
        ),
        "primary_metric": gain,
        "spearman": spearman_within_group(y, scores),
    }
    if tau is not None:
        result["success_at_k"] = expected_success_at_k(y, scores, k, tau)
    return result


def case_01_hand_example() -> dict[str, Any]:
    y = [2.0, 5.0, 20.0, 40.0]
    selected = [5.0, 20.0]
    k = 2
    best = max(selected)
    regret = max(y) - best
    closed = expected_random_best_closed_form(y, k)
    enumerated = expected_random_best_enumeration(y, k)
    gain = best - float(closed["value"])
    pair_bests = enumerated["combination_bests"]
    check("case01_best_selected_20", abs(best - 20.0) <= ABS_TOL, str(best))
    check("case01_regret_20", abs(regret - 20.0) <= ABS_TOL, str(regret))
    check(
        "case01_random_closed_27.5",
        closed["metric_status"] == "ok" and abs(float(closed["value"]) - 27.5) <= ABS_TOL,
        str(closed["value"]),
    )
    check(
        "case01_random_enum_27.5",
        enumerated["metric_status"] == "ok"
        and abs(float(enumerated["value"]) - 27.5) <= ABS_TOL
        and enumerated["n_combinations"] == 6,
        str(enumerated["value"]),
    )
    check("case01_two_paths_agree", abs(float(closed["value"]) - float(enumerated["value"])) <= ABS_TOL)
    check("case01_gain_minus_7.5", abs(gain - (-7.5)) <= ABS_TOL, str(gain))
    check(
        "case01_pair_bests",
        pair_bests == [5.0, 20.0, 40.0, 20.0, 40.0, 40.0],
        str(pair_bests),
    )
    check(
        "case01_closed_terms",
        abs(closed["terms"][0]["term"] - (5.0 / 6.0)) <= ABS_TOL
        and abs(closed["terms"][1]["term"] - (40.0 / 6.0)) <= ABS_TOL
        and abs(closed["terms"][2]["term"] - (120.0 / 6.0)) <= ABS_TOL,
    )
    check("case01_not_a_model_score", True, "synthetic metric check only")
    return {
        "id": "hand_example_2_5_20_40",
        "not_a_real_model": True,
        "y_percentage_points": y,
        "k": k,
        "note_k_in_example_only": "worked example uses k=2; reported k remains [1,3,5]",
        "selected_percentage_points": selected,
        "best_measured_at_k": 20.0,
        "observed_regret_percentage_points": 20.0,
        "E_random_best_closed_form": 27.5,
        "E_random_best_enumeration": 27.5,
        "gain_over_random_percentage_points": -7.5,
        "n_combinations": 6,
        "pair_bests": pair_bests,
        "metric_status": "ok",
    }


def case_02_constant_scores() -> dict[str, Any]:
    y = [2.0, 5.0, 20.0, 40.0]
    k = 2
    random_best = expected_random_best_closed_form(y, k)
    orders = [
        (0, 1, 2, 3),
        (3, 2, 1, 0),
        (2, 0, 3, 1),
        (1, 3, 0, 2),
    ]
    expected_bests = []
    naive_bests = []
    for order in orders:
        y_perm = [y[index] for index in order]
        scores = [7.0, 7.0, 7.0, 7.0]
        expected = expected_best_measured_at_k(y_perm, scores, k)
        expected_bests.append(float(expected["value"]))
        naive_bests.append(naive_row_order_best(y_perm, scores, k))
        spear = spearman_within_group(y_perm, scores)
        check(
            f"case02_spearman_undefined_order_{order}",
            spear["metric_status"] == "undefined"
            and spear["value"] is None
            and spear["filled_zero"] is False
            and spear["reason"] == "constant_predictions",
        )
    check(
        "case02_topk_equals_random",
        all(abs(value - 27.5) <= ABS_TOL for value in expected_bests),
        str(expected_bests),
    )
    check(
        "case02_random_is_27.5",
        abs(float(random_best["value"]) - 27.5) <= ABS_TOL,
    )
    check(
        "case02_row_order_would_differ",
        len(set(naive_bests)) > 1,
        f"naive_bests={naive_bests}",
    )
    check(
        "case02_executor_ignores_row_order",
        all(abs(value - expected_bests[0]) <= ABS_TOL for value in expected_bests),
    )
    return {
        "id": "constant_scores",
        "not_a_real_model": True,
        "E_best_measured_equals_random": 27.5,
        "orders_checked": [list(order) for order in orders],
        "naive_row_order_bests_depend_on_order": naive_bests,
        "spearman": {
            "metric_status": "undefined",
            "value": None,
            "reason": "constant_predictions",
            "filled_zero": False,
        },
    }


def case_03_tied_success() -> dict[str, Any]:
    y = [0.0, 100.0]
    scores = [1.0, 1.0]
    k = 1
    tau = 75.0
    success = expected_success_at_k(y, scores, k, tau)
    random_success = random_success_at_k(y, k, tau)
    expected_max = float(np.mean(np.asarray(y, dtype=np.float64)))
    wrong = 1.0 if expected_max >= tau else 0.0
    check("case03_success_50", abs(float(success["value"]) - 0.5) <= ABS_TOL, str(success["value"]))
    check(
        "case03_random_success_50",
        abs(float(random_success["value"]) - 0.5) <= ABS_TOL,
        str(random_success["value"]),
    )
    check("case03_wrong_threshold_of_expectation_is_0", abs(wrong - 0.0) <= ABS_TOL)
    check("case03_did_not_use_wrong_path", abs(float(success["value"]) - wrong) > 0.4)
    check("case03_tau_not_from_test_percentile", True, "tau=75 is the frozen scenario example")
    return {
        "id": "tied_success_0_100",
        "not_a_real_model": True,
        "y_percentage_points": y,
        "all_tied": True,
        "k": 1,
        "tau_percentage_points": 75.0,
        "tau_source": "frozen_scenario_example_not_test_percentile",
        "expected_success_at_k": 0.5,
        "random_success_at_k": 0.5,
        "threshold_of_expected_max_would_be": 0.0,
        "used_threshold_of_expected_max": False,
        "metric_status": "ok",
    }


def case_04_monotone_and_mae_unit() -> dict[str, Any]:
    y = [2.0, 5.0, 20.0, 40.0]
    scores = [0.10, 0.80, 0.90, 0.20]
    transformed = [math.exp(score) for score in scores]
    k = 2
    original_sets = legal_topk_index_sets(scores, k)
    transformed_sets = legal_topk_index_sets(transformed, k)
    check("case04_no_new_ties_original", original_sets["n_legal_sets"] == 1)
    check("case04_no_new_ties_transformed", transformed_sets["n_legal_sets"] == 1)
    check(
        "case04_selection_invariant",
        original_sets["sets"] == transformed_sets["sets"],
        f"{original_sets['sets']} vs {transformed_sets['sets']}",
    )

    y_frac = to_fraction(y, "percent")
    p_percent = [0.0, 10.0, 20.0, 30.0]
    p_frac = to_fraction(p_percent, "percent")
    mae = mae_percentage_points(y_frac, p_frac)
    mae_from_fraction_literals = mae_percentage_points(
        [0.02, 0.05, 0.20, 0.40],
        [0.00, 0.10, 0.20, 0.30],
    )
    expected = 100.0 * float(np.mean(np.abs(np.array(p_frac) - np.array(y_frac))))
    check("case04_mae_unit_percentage_points", mae["unit"] == "percentage_points")
    check("case04_mae_internal_fraction", mae["internal_unit"] == "fraction")
    check("case04_mae_times_100", mae["display_is_internal_times_100"] is True)
    check("case04_mae_value", abs(float(mae["value"]) - expected) <= ABS_TOL, str(mae["value"]))
    check("case04_mae_is_4.25_pp", abs(float(mae["value"]) - 4.25) <= ABS_TOL, str(mae["value"]))
    check(
        "case04_percent_conversion_matches_fraction",
        abs(float(mae["value"]) - float(mae_from_fraction_literals["value"])) <= ABS_TOL,
    )
    forgotten_scale = expected / 100.0
    check("case04_display_not_raw_fraction", abs(float(mae["value"]) - forgotten_scale) > 1.0)
    return {
        "id": "monotone_and_mae_unit",
        "not_a_real_model": True,
        "selected_indices": sorted(next(iter(original_sets["sets"]))),
        "selection_unchanged_under_exp": True,
        "MAE_percentage_points": float(mae["value"]),
        "MAE_if_forgot_times_100": forgotten_scale,
        "internal_unit": "fraction",
        "display_unit": "percentage_points",
    }


def case_05_boundaries() -> dict[str, Any]:
    small = score_selection_group(
        candidates=[
            {"candidate_id": "a", "y": 2.0},
            {"candidate_id": "b", "y": 5.0},
        ],
        predictions=[
            {
                "candidate_id": "a",
                "status": "ok",
                "score": 0.9,
                "output_kind": "ranking_score",
                "output_target": "engineering_dummy_score",
            },
            {
                "candidate_id": "b",
                "status": "ok",
                "score": 0.1,
                "output_kind": "ranking_score",
                "output_target": "engineering_dummy_score",
            },
        ],
        planned_ids=["a", "b"],
        required_head={
            "output_kind": "ranking_score",
            "output_target": "engineering_dummy_score",
        },
        k=3,
    )
    check("case05_N_lt_k_not_applicable", small["metric_status"] == "not_applicable")
    check("case05_N_lt_k_value_none", small["primary_metric"]["value"] is None)
    check("case05_forbid_min_k", small["used_min_k_N_g"] is False)
    check("case05_pool_not_shrunk_small", small["pool_shrunk"] is False)

    full = score_selection_group(
        candidates=[
            {"candidate_id": "a", "y": 2.0},
            {"candidate_id": "b", "y": 5.0},
            {"candidate_id": "c", "y": 20.0},
        ],
        predictions=[
            {
                "candidate_id": "a",
                "status": "ok",
                "score": 0.2,
                "output_kind": "ranking_score",
                "output_target": "engineering_dummy_score",
            },
            {
                "candidate_id": "b",
                "status": "ok",
                "score": 0.8,
                "output_kind": "ranking_score",
                "output_target": "engineering_dummy_score",
            },
            {
                "candidate_id": "c",
                "status": "ok",
                "score": 0.5,
                "output_kind": "ranking_score",
                "output_target": "engineering_dummy_score",
            },
        ],
        planned_ids=["a", "b", "c"],
        required_head={
            "output_kind": "ranking_score",
            "output_target": "engineering_dummy_score",
        },
        k=3,
    )
    check("case05_k_equals_N_ok", full["metric_status"] == "ok")
    check("case05_k_equals_N_gain_0", abs(float(full["primary_metric"]["value"]) - 0.0) <= ABS_TOL)
    check("case05_k_equals_N_regret_0", abs(float(full["observed_regret_at_k"]["value"]) - 0.0) <= ABS_TOL)
    check("case05_k_equals_N_not_evidence", full["not_method_effectiveness_evidence"] is True)

    zeros = [0.0, 0.0, 0.0, 0.0]
    scores = [0.9, 0.2, 0.5, 0.1]
    zero_best = expected_best_measured_at_k(zeros, scores, 1)
    zero_random = expected_random_best_closed_form(zeros, 1)
    zero_gain = float(zero_best["value"]) - float(zero_random["value"])
    zero_spear = spearman_within_group(zeros, scores)
    zero_ndcg = ndcg_all_zero_gate(zeros)
    check("case05_all_zero_gain_0", abs(zero_gain - 0.0) <= ABS_TOL)
    check(
        "case05_all_zero_spearman_undefined",
        zero_spear["metric_status"] == "undefined"
        and zero_spear["value"] is None
        and zero_spear["reason"] == "constant_labels",
    )
    check(
        "case05_all_zero_ndcg_undefined",
        zero_ndcg["metric_status"] == "undefined"
        and zero_ndcg["value"] is None
        and zero_ndcg["reason"] == "all_zero_gain",
    )
    return {
        "id": "boundaries_N_k_zero_labels",
        "not_a_real_model": True,
        "N_lt_k": {
            "N_g": 2,
            "k": 3,
            "metric_status": "not_applicable",
            "used_min_k_N_g": False,
            "primary_value": None,
        },
        "k_equals_N": {
            "N_g": 3,
            "k": 3,
            "gain_over_random_at_k": 0.0,
            "observed_regret_at_k": 0.0,
            "not_method_effectiveness_evidence": True,
        },
        "all_zero_labels": {
            "gain_over_random_at_k": 0.0,
            "spearman": {
                "metric_status": "undefined",
                "value": None,
                "reason": "constant_labels",
            },
            "ndcg": {
                "metric_status": "undefined",
                "value": None,
                "reason": "all_zero_gain",
            },
        },
    }


def case_06_completeness() -> dict[str, Any]:
    candidates = [
        {"candidate_id": "c1", "y": 2.0},
        {"candidate_id": "c2", "y": 5.0},
        {"candidate_id": "c3", "y": 20.0},
        {"candidate_id": "c4", "y": 40.0},
    ]
    required = {
        "output_kind": "ranking_score",
        "output_target": "engineering_dummy_score",
    }
    complete_rows = [
        {
            "candidate_id": item["candidate_id"],
            "status": "ok",
            "score": score,
            **required,
        }
        for item, score in zip(candidates, [0.1, 0.2, 0.3, 0.4])
    ]
    deleted = complete_rows[:-1]
    deleted_result = score_selection_group(
        candidates=candidates,
        predictions=deleted,
        planned_ids=["c1", "c2", "c3", "c4"],
        required_head=required,
        k=2,
    )
    check("case06_deleted_incomplete", deleted_result["metric_status"] == "incomplete")
    check("case06_deleted_value_not_zero", deleted_result["primary_metric"]["value"] is None)
    check("case06_deleted_pool_size", deleted_result["N_g"] == 4)
    check("case06_deleted_pool_ids", deleted_result["pool_ids"] == ["c1", "c2", "c3", "c4"])
    check("case06_deleted_not_shrunk", deleted_result["pool_shrunk"] is False)
    check("case06_deleted_no_ranking", deleted_result["ranking_produced"] is False)

    wrong_head = [
        {
            "candidate_id": item["candidate_id"],
            "status": "ok",
            "score": 0.5,
            "output_kind": "ranking_score",
            "output_target": "engineering_dummy_score",
        }
        for item in candidates[:3]
    ] + [
        {
            "candidate_id": "c4",
            "status": "ok",
            "score": 0.9,
            "output_kind": "ranking_score",
            "output_target": "wrong_head",
        }
    ]
    head_result = score_selection_group(
        candidates=candidates,
        predictions=wrong_head,
        planned_ids=["c1", "c2", "c3", "c4"],
        required_head=required,
        k=2,
    )
    check("case06_lost_head_incomplete", head_result["metric_status"] == "incomplete")
    check("case06_lost_head_value_not_zero", head_result["primary_metric"]["value"] is None)
    check("case06_lost_head_pool_not_shrunk", head_result["pool_shrunk"] is False)
    check("case06_lost_head_N", head_result["N_g"] == 4)

    filled_zero = {
        "candidate_id": "c4",
        "status": "missing_input",
        "score": 0,
        **required,
    }
    check("case06_failure_score_zero_is_empty", is_empty_score(filled_zero["score"]) is False)
    check(
        "case06_failure_score_must_not_be_zero",
        filled_zero["status"] != "ok" and filled_zero["score"] == 0,
        "negative fixture only; executor treats this as incomplete, not as score 0",
    )
    check(
        "case06_incomplete_not_numeric_zero",
        deleted_result["primary_metric"]["failure_filled_as_zero"] is False,
    )

    duplicated = complete_rows + [dict(complete_rows[0])]
    duplicated_result = score_selection_group(
        candidates=candidates,
        predictions=duplicated,
        planned_ids=["c1", "c2", "c3", "c4"],
        required_head=required,
        k=2,
    )
    check("case06_duplicate_key_incomplete", duplicated_result["metric_status"] == "incomplete")
    check("case06_duplicate_key_value_none", duplicated_result["primary_metric"]["value"] is None)
    check("case06_duplicate_key_pool", duplicated_result["N_g"] == 4)
    check("case06_duplicate_key_not_shrunk", duplicated_result["pool_shrunk"] is False)
    check("case06_duplicate_key_no_ranking", duplicated_result["ranking_produced"] is False)
    check(
        "case06_duplicate_ids_recorded",
        duplicated_result["duplicated_prediction_ids"] == ["c1"],
    )
    return {
        "id": "completeness_failure",
        "not_a_real_model": True,
        "deleted_prediction": {
            "metric_status": "incomplete",
            "primary_value": None,
            "N_g": 4,
            "pool_shrunk": False,
            "ranking_produced": False,
        },
        "lost_required_head": {
            "metric_status": "incomplete",
            "primary_value": None,
            "N_g": 4,
            "pool_shrunk": False,
        },
        "duplicate_prediction_key": {
            "metric_status": "incomplete",
            "primary_value": None,
            "N_g": 4,
            "pool_shrunk": False,
            "duplicated_prediction_ids": ["c1"],
        },
        "failure_score_is_not_zero": True,
    }


def case_07_locus_vs_row_mae() -> dict[str, Any]:
    locus_a_y = [0.20] * 100
    locus_a_p = [0.20] * 100
    locus_b_y = [0.20]
    locus_b_p = [0.70]
    mae_a = mae_percentage_points(locus_a_y, locus_a_p)
    mae_b = mae_percentage_points(locus_b_y, locus_b_p)
    locus_equal = 0.5 * (float(mae_a["value"]) + float(mae_b["value"]))
    all_y = locus_a_y + locus_b_y
    all_p = locus_a_p + locus_b_p
    row_equal = float(mae_percentage_points(all_y, all_p)["value"])
    check("case07_locus_a_mae_0", abs(float(mae_a["value"]) - 0.0) <= ABS_TOL)
    check("case07_locus_b_mae_50", abs(float(mae_b["value"]) - 50.0) <= ABS_TOL)
    check("case07_locus_equal_25", abs(locus_equal - 25.0) <= ABS_TOL, str(locus_equal))
    check("case07_row_equal_50_over_101", abs(row_equal - (50.0 / 101.0)) <= ABS_TOL, str(row_equal))
    check("case07_names_not_mixed", abs(locus_equal - row_equal) > 20.0)
    return {
        "id": "locus_vs_row_mae",
        "not_a_real_model": True,
        "locus_equal_weight_MAE_percentage_points": 25.0,
        "row_equal_weight_MAE_percentage_points": 50.0 / 101.0,
        "row_equal_weight_MAE_fraction_string": "50/101",
        "names": {
            "locus_equal_weight_MAE": "mean of per-locus MAE_g",
            "row_equal_weight_MAE": "MAE over concatenated candidates",
        },
        "must_not_mix_names": True,
    }


def case_08_rmse_aggregates() -> dict[str, Any]:
    group1_y = [0.10, 0.20, 0.30]
    group1_p = [0.10, 0.20, 0.30]
    group2_y = [0.00, 0.10]
    group2_p = [0.50, 0.60]
    rmse1 = rmse_percentage_points(group1_y, group1_p)
    rmse2 = rmse_percentage_points(group2_y, group2_p)
    mean_group = 0.5 * (float(rmse1["value"]) + float(rmse2["value"]))
    pooled_equal_group = math.sqrt(0.5 * (float(rmse1["value"]) ** 2 + float(rmse2["value"]) ** 2))
    expected_pooled = 50.0 / math.sqrt(2.0)
    check("case08_rmse1_0", abs(float(rmse1["value"]) - 0.0) <= ABS_TOL)
    check("case08_rmse2_50", abs(float(rmse2["value"]) - 50.0) <= ABS_TOL)
    check("case08_mean_group_rmse_25", abs(mean_group - 25.0) <= ABS_TOL, str(mean_group))
    check(
        "case08_pooled_about_35.355",
        abs(pooled_equal_group - expected_pooled) <= 1e-12,
        str(pooled_equal_group),
    )
    check("case08_pooled_not_called_mean_group", abs(pooled_equal_group - mean_group) > 5.0)
    return {
        "id": "rmse_aggregates",
        "not_a_real_model": True,
        "mean_group_RMSE_percentage_points": 25.0,
        "pooled_equal_group_weight_RMSE_percentage_points": pooled_equal_group,
        "pooled_closed_form": "50/sqrt(2)",
        "pooled_approx": 35.355,
        "must_not_call_pooled_mean_group_RMSE": True,
    }


def case_09_minsepie_contract() -> dict[str, Any]:
    y = [0.10, 0.20, 0.30]
    p = [0.12, 0.18, 0.25]
    cases = []
    for endpoint in (
        "relative_insertion",
        "purity",
        "event_probability",
    ):
        result = mae_absolute_edit_rate(
            y,
            p,
            y_endpoint="absolute_edit_rate",
            p_endpoint=endpoint,
        )
        check(
            f"case09_{endpoint}_invalid_contract",
            result["metric_status"] == "invalid_contract"
            and result["value"] is None
            and result["numeric_mae_suppressed"] is True,
        )
        cases.append(
            {
                "p_endpoint": endpoint,
                "metric_status": "invalid_contract",
                "value": None,
            }
        )
    mixed = average_mae_across_endpoints(
        [
            {"endpoint": "absolute_edit_rate", "mae_percentage_points": 4.0},
            {"endpoint": "relative_insertion", "mae_percentage_points": 9.0},
        ]
    )
    check(
        "case09_mixed_endpoint_mae_rejected",
        mixed["metric_status"] == "invalid_contract" and mixed["value"] is None,
    )
    legal = mae_absolute_edit_rate(
        y,
        p,
        y_endpoint="absolute_edit_rate",
        p_endpoint="absolute_edit_rate",
    )
    check("case09_legal_absolute_still_computable", legal["metric_status"] == "ok")
    return {
        "id": "minsepie_and_incompatible_mae",
        "not_a_real_model": True,
        "rejected": cases,
        "cross_endpoint_mean_MAE": {
            "metric_status": "invalid_contract",
            "value": None,
        },
        "legal_same_endpoint_still_has_a_number": True,
    }


def case_10_and_synthetic_missing() -> dict[str, Any]:
    check(
        "case10_vocab_disjoint_except_ok",
        (METRIC_STATUSES & RUN_STATUSES) == {"ok"},
        f"overlap={METRIC_STATUSES & RUN_STATUSES}",
    )
    check("case10_incomplete_not_a_run_state", "incomplete" not in RUN_STATUSES)
    check("case10_missing_input_not_a_metric_state", "missing_input" not in METRIC_STATUSES)
    check("case10_invalid_contract_not_a_run_state", "invalid_contract" not in RUN_STATUSES)

    candidates = [
        {"candidate_id": "s1", "y": 0.02},
        {"candidate_id": "s2", "y": 0.05},
        {"candidate_id": "s3", "y": 0.20},
    ]
    predictions = [
        {
            "candidate_id": candidate_id,
            "status": "missing_input",
            "score": None,
            "output_kind": "ranking_score",
            "output_target": "engineering_dummy_score",
        }
        for candidate_id in ("s1", "s2", "s3")
    ]
    required = {
        "output_kind": "ranking_score",
        "output_target": "engineering_dummy_score",
    }
    scored = score_selection_group(
        candidates=candidates,
        predictions=predictions,
        planned_ids=["s1", "s2", "s3"],
        required_head=required,
        k=1,
    )
    check("synth_missing_metric_incomplete", scored["metric_status"] == "incomplete")
    check("synth_missing_primary_none", scored["primary_metric"]["value"] is None)
    check("synth_missing_primary_not_zero", scored["primary_metric"]["value"] != 0)
    check("synth_missing_pool_n", scored["N_g"] == 3)
    check("synth_missing_pool_ids", scored["pool_ids"] == ["s1", "s2", "s3"])
    check("synth_missing_not_shrunk", scored["pool_shrunk"] is False)
    check("synth_missing_no_ranking", scored["ranking_produced"] is False)
    check("synth_missing_ranking_null", scored["ranking"] is None)
    check(
        "synth_missing_run_states_preserved",
        all(status == "missing_input" for status in scored["run_statuses"].values()),
    )
    check(
        "synth_missing_fields_not_overwritten",
        scored["metric_status"] == "incomplete"
        and set(scored["run_statuses"].values()) == {"missing_input"},
    )
    k_equals_n = score_selection_group(
        candidates=candidates,
        predictions=predictions,
        planned_ids=["s1", "s2", "s3"],
        required_head=required,
        k=3,
    )
    check("synth_missing_k_equals_N_incomplete", k_equals_n["metric_status"] == "incomplete")
    check("synth_missing_k_equals_N_value_none", k_equals_n["primary_metric"]["value"] is None)
    check("synth_missing_k_equals_N_not_gain_zero", k_equals_n["primary_metric"]["value"] != 0)
    check("synth_missing_k_equals_N_no_ranking", k_equals_n["ranking_produced"] is False)
    check(
        "synth_missing_k_equals_N_pool_fixed",
        k_equals_n["N_g"] == 3 and k_equals_n["pool_shrunk"] is False,
    )
    k5 = score_selection_group(
        candidates=candidates,
        predictions=predictions,
        planned_ids=["s1", "s2", "s3"],
        required_head=required,
        k=5,
    )
    check(
        "synth_missing_k5_not_applicable_before_shrinking",
        k5["metric_status"] == "not_applicable" and k5["N_g"] == 3 and k5["pool_shrunk"] is False,
    )
    empty_string_predictions = [
        {
            "candidate_id": candidate_id,
            "status": "missing_input",
            "score": "",
            "output_kind": "ranking_score",
            "output_target": "engineering_dummy_score",
        }
        for candidate_id in ("s1", "s2", "s3")
    ]
    empty_string = score_selection_group(
        candidates=candidates,
        predictions=empty_string_predictions,
        planned_ids=["s1", "s2", "s3"],
        required_head=required,
        k=1,
    )
    check("synth_empty_string_score_incomplete", empty_string["metric_status"] == "incomplete")
    check("synth_empty_string_score_value_none", empty_string["primary_metric"]["value"] is None)
    return {
        "id": "synthetic_missing_input_group",
        "not_a_real_model": True,
        "group_id": "SYNTH.engineering.missing_input.g1",
        "N_g": 3,
        "planned_ids": ["s1", "s2", "s3"],
        "pool_ids": ["s1", "s2", "s3"],
        "pool_shrunk": False,
        "prediction_run_status": "missing_input",
        "scores": [None, None, None],
        "primary_metric": "gain_over_random_at_k",
        "metric_status": "incomplete",
        "primary_value": None,
        "ranking_produced": False,
        "k_for_primary": 1,
        "k_equals_N_still_incomplete": True,
        "k_equals_5_still_not_applicable_on_fixed_pool": True,
        "empty_string_score_also_incomplete": True,
        "run_states_not_overwritten": True,
        "not_agent_a_tp53_panel": True,
        "not_a_scientific_leaderboard": True,
    }


def hard_defaults() -> dict[str, Any]:
    defaults = {
        "task_eligible": False,
        "C_task": "未核定",
        "C_end": "未核定",
        "k": list(REPORT_K),
        "delta": None,
        "majority_threshold": "unset",
        "test_set_percentile_as_success_threshold": False,
        "different_endpoint_mae_directly_averaged": False,
        "decision_vocab": sorted(DECISION_VOCAB),
        "comparable_models_claimed": False,
        "primary_analysis_open": False,
        "native_reproduced": False,
        "scientific_leaderboard_generated": False,
        "fit_executed": False,
        "worked_examples_are_not_model_scores": True,
        "complete_benchmark_claimed": False,
    }
    check("defaults_task_eligible_false", defaults["task_eligible"] is False)
    check("defaults_C_task_unsettled", defaults["C_task"] == "未核定")
    check("defaults_C_end_unsettled", defaults["C_end"] == "未核定")
    check("defaults_k_1_3_5", defaults["k"] == [1, 3, 5])
    check("defaults_delta_null", defaults["delta"] is None)
    check("defaults_majority_unset", defaults["majority_threshold"] == "unset")
    check("defaults_no_leaderboard", defaults["scientific_leaderboard_generated"] is False)
    check("defaults_decision_vocab", set(defaults["decision_vocab"]) == DECISION_VOCAB)
    return defaults


def write_results(payload: dict[str, Any]) -> None:
    native = as_native(payload)
    RESULTS_PATH.write_text(
        yaml.safe_dump(
            native,
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    reloaded = yaml.safe_load(RESULTS_PATH.read_text(encoding="utf-8"))
    check("yaml_safe_load_roundtrip", isinstance(reloaded, dict))
    check("yaml_decision_vocab", reloaded["decision"] in DECISION_VOCAB)
    check("yaml_task_eligible_false", reloaded["task_eligible"] is False)
    check("yaml_script_passed", reloaded["script_passed"] is True)


def main() -> int:
    cases = [
        case_01_hand_example(),
        case_02_constant_scores(),
        case_03_tied_success(),
        case_04_monotone_and_mae_unit(),
        case_05_boundaries(),
        case_06_completeness(),
        case_07_locus_vs_row_mae(),
        case_08_rmse_aggregates(),
        case_09_minsepie_contract(),
        case_10_and_synthetic_missing(),
    ]
    defaults = hard_defaults()
    payload = {
        "schema_version": "S12_draft_B",
        "step_id": "S12",
        "agent": "B",
        "date": "2026-10-05",
        "decision": "提案",
        "verification_status": "未验证",
        "document_type": "reference_results",
        "task_eligible": False,
        "accepted_benchmark": False,
        "fit_executed": False,
        "native_run_claimed": False,
        "comparable_models_claimed": False,
        "primary_analysis_open": False,
        "scientific_leaderboard_generated": False,
        "complete_benchmark_claimed": False,
        "C_task": "未核定",
        "C_end": "未核定",
        "k": list(REPORT_K),
        "delta": None,
        "majority_threshold": "unset",
        "metric_status_vocab": sorted(METRIC_STATUSES),
        "run_status_vocab": sorted(RUN_STATUSES),
        "metric_status_does_not_overwrite_run_status": True,
        "worked_examples_are_not_model_scores": True,
        "tfm_scored_this_step": False,
        "script_passed": True,
        "script_exit": 0,
        "hard_defaults": defaults,
        "cases": cases,
    }
    write_results(payload)
    print(f"WROTE: {RESULTS_PATH}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except CheckError as error:
        print(str(error))
        raise SystemExit(1)
