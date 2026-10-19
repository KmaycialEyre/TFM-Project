#!/usr/bin/env python3
"""S11 prediction-contract validator (formal copy of Agent B draft).

Synthetic tables only. Does not load weights, download assets, fit b,
or emit real model scores. YAML is read with yaml.safe_load.
Agent C pointed PE_ARENA at the arena root so this formal copy can load S02.
YAML is loaded from the S11 package directory (sibling of scripts/).
This script never writes _drafts/, S01–S10, or any source package.
"""
from __future__ import annotations

import copy
import math
import random
import sys
from pathlib import Path
from typing import Any

import yaml

if any(arg in {"--write-drafts", "--overwrite-s01-s10", "--run-model"} for arg in sys.argv[1:]):
    raise SystemExit("refuse: this script is read-only")

DRAFT_DIR = Path(__file__).resolve().parents[1]
PE_ARENA = Path("/Users/kmaycial/Downloads/agent/TFM Project/PE arena")
S02_REGISTRY = PE_ARENA / 'S02_数据来源与模型注册/model_registry.yaml'

OUTPUT_KINDS = frozenset(
    {"ranking_score", "expected_fraction", "class_probability", "interval"}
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
FAILURE_STATUSES = RUN_STATUSES - {"ok"}
KEY_FIELDS = (
    "run_id",
    "request_id",
    "model_variant_id",
    "output_kind",
    "output_target",
)
FORBIDDEN_INPUT_FIELDS = frozenset(
    {
        "efficiency",
        "measured_efficiency",
        "editing_efficiency",
        "precise_editing_rate",
        "y",
        "truth",
        "label",
        "intended_edit_percentage",
        "corr_perc",
        "Validly_Edited",
        "Unedited",
        "Erroneously_Edited",
        "percIns",
        "observed_rate",
    }
)
DECISION_VOCAB = frozenset({"提案", "未验证"})


class CheckError(Exception):
    pass


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def is_empty_score(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def is_finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def key_parts_joinable(row: dict[str, Any]) -> bool:
    for field in ("request_id", "model_variant_id"):
        value = row.get(field)
        if value is None or (isinstance(value, str) and value.strip() == ""):
            return False
    return True


def prediction_key(row: dict[str, Any]) -> tuple[Any, ...]:
    if not key_parts_joinable(row):
        raise CheckError("empty model or request identity is not joinable")
    parts = [row.get(field) for field in KEY_FIELDS]
    spec = row.get("output_spec_id")
    if spec not in (None, ""):
        parts.append(spec)
    return tuple(parts)


def validate_input(legal_view: dict[str, Any]) -> dict[str, Any]:
    present = sorted(FORBIDDEN_INPUT_FIELDS.intersection(legal_view))
    if present:
        return {
            "accepted": False,
            "status": "runtime_error",
            "reason_code": "adapter_input_bug",
            "rejected_fields": present,
        }
    return {"accepted": True}


def status_ok_score_rules(row: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    status = row.get("status")
    score = row.get("score")
    kind = row.get("output_kind")
    if status not in RUN_STATUSES:
        errors.append(f"illegal status {status!r}")
    if kind not in OUTPUT_KINDS:
        errors.append(f"illegal output_kind {kind!r}")
    if status in FAILURE_STATUSES:
        if not is_empty_score(score):
            errors.append(
                f"failure row {row.get('request_id')!r} must have empty score, not {score!r}"
            )
        if isinstance(score, (int, float)) and score == 0:
            errors.append("failure score 0 is forbidden; use empty")
    if status == "ok":
        if kind == "interval":
            if score is not None and not is_finite_number(score):
                errors.append("interval ok row score must be empty or finite")
        elif not is_finite_number(score):
            errors.append("ok non-interval point score must be finite")
    if isinstance(score, float) and not math.isfinite(score):
        if status == "ok":
            errors.append("NaN/Inf is failure, not ok")
    return errors


def left_join_planned(
    planned: list[dict[str, Any]], predictions: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    pred_by_key: dict[tuple[Any, ...], dict[str, Any]] = {}
    for row in predictions:
        pred_by_key[prediction_key(row)] = row
    out: list[dict[str, Any]] = []
    for plan in planned:
        key = prediction_key(plan)
        if key in pred_by_key:
            merged = dict(plan)
            merged.update(pred_by_key[key])
            out.append(merged)
        else:
            failure = dict(plan)
            failure["status"] = "runtime_error"
            failure["reason_code"] = "executor_error"
            failure["score"] = None
            out.append(failure)
    return out


def inner_join_success(
    planned: list[dict[str, Any]], predictions: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Illegal universe construction; used only to prove the contract rejects it."""
    pred_keys = {prediction_key(row) for row in predictions}
    return [row for row in planned if prediction_key(row) in pred_keys]


def comb(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    return math.comb(n, k)


def expected_random_best_at_k(y: list[float], k: int) -> dict[str, Any]:
    n_g = len(y)
    if n_g < k:
        return {
            "status": "not_applicable",
            "reason": "N_g<k",
            "value": None,
            "used_min_k_N_g": False,
        }
    ordered = sorted(y)
    denominator = comb(n_g, k)
    total = 0.0
    for j in range(k, n_g + 1):
        total += ordered[j - 1] * comb(j - 1, k - 1) / denominator
    return {"status": "ok", "reason": None, "value": total, "used_min_k_N_g": False}


def forbid_min_k(n_g: int, k: int) -> str:
    if n_g < k:
        return "not_applicable"
    raise CheckError("min(k, N_g) is forbidden; N_g < k is not_applicable")


def best_measured_at_k(selected_y: list[float]) -> float:
    return max(selected_y)


def observed_regret_at_k(all_y: list[float], selected_y: list[float]) -> float:
    return max(all_y) - max(selected_y)


def gain_over_random_at_k(best_selected: float, random_expected: float) -> float:
    return best_selected - random_expected


def check(name: str, condition: bool, detail: str = "") -> None:
    if not condition:
        raise CheckError(f"FAIL: {name}" + (f" — {detail}" if detail else ""))
    suffix = f" — {detail}" if detail else ""
    print(f"PASS: {name}{suffix}")


def synthetic_planned() -> list[dict[str, Any]]:
    base = {
        "run_id": "SYNTH.run.contract",
        "model_variant_id": "SYNTH.engineering_only",
        "output_kind": "ranking_score",
        "output_target": "engineering_dummy_score",
    }
    rows = []
    for request_id in ("req.A", "req.B", "req.C"):
        row = dict(base)
        row["request_id"] = request_id
        rows.append(row)
    return rows


def synthetic_predictions_success_subset() -> list[dict[str, Any]]:
    return [
        {
            "run_id": "SYNTH.run.contract",
            "request_id": "req.A",
            "model_variant_id": "SYNTH.engineering_only",
            "output_kind": "ranking_score",
            "output_target": "engineering_dummy_score",
            "status": "ok",
            "score": 0.31,
        }
    ]


def synthetic_mixed_status_table() -> list[dict[str, Any]]:
    return [
        {
            "run_id": "SYNTH.run.contract",
            "request_id": "req.A",
            "model_variant_id": "SYNTH.engineering_only",
            "output_kind": "ranking_score",
            "output_target": "engineering_dummy_score",
            "status": "ok",
            "score": 0.31,
        },
        {
            "run_id": "SYNTH.run.contract",
            "request_id": "req.B",
            "model_variant_id": "SYNTH.engineering_only",
            "output_kind": "ranking_score",
            "output_target": "engineering_dummy_score",
            "status": "runtime_error",
            "reason_code": "asset_unavailable",
            "score": None,
        },
        {
            "run_id": "SYNTH.run.contract",
            "request_id": "req.C",
            "model_variant_id": "SYNTH.engineering_only",
            "output_kind": "ranking_score",
            "output_target": "engineering_dummy_score",
            "status": "missing_input",
            "reason_code": "required_missing_wt74",
            "score": None,
        },
    ]


def run_checks() -> None:
    contract = load_yaml(DRAFT_DIR / "prediction_contract.yaml")
    policy = load_yaml(DRAFT_DIR / "run_status_policy.yaml")
    attempts = load_yaml(DRAFT_DIR / "attempted_runs.yaml")
    registry = load_yaml(S02_REGISTRY)

    check(
        "yaml_safe_load",
        isinstance(contract, dict) and isinstance(policy, dict) and isinstance(attempts, dict),
    )
    check("task_eligible_false", contract.get("task_eligible") is False)
    check("fit_executed_false", contract.get("fit_executed") is False)
    check("batch_corrected_false", contract.get("batch_corrected") is False)
    check("native_run_not_claimed", contract.get("native_run_claimed") is False)
    check("C_task_unsettled", contract.get("C_task") == "未核定")
    check("C_end_unsettled", contract.get("C_end") == "未核定")
    check(
        "decision_vocab",
        contract.get("decision") in DECISION_VOCAB
        and policy.get("decision") in DECISION_VOCAB
        and attempts.get("decision") in DECISION_VOCAB,
        "提案 or 未验证 only",
    )
    check(
        "output_kind_vocab",
        set(contract["output_kind_allowed"]) == set(OUTPUT_KINDS),
    )
    check("status_vocab", set(contract["status_allowed"]) == set(RUN_STATUSES))
    check(
        "policy_missing_weights_not_capability_out",
        policy.get("missing_weights_are_not_capability_out") is True,
    )
    check(
        "policy_wt74",
        policy["tp53_deepprime_wt74"]["status"] == "missing_input"
        and policy["tp53_deepprime_wt74"]["reason_code"] == "required_missing_wt74"
        and policy["tp53_deepprime_wt74"]["not_data_missing"] is True
        and policy["tp53_deepprime_wt74"]["family_remains_in_U"] is True,
    )

    planned = synthetic_planned()
    mixed = synthetic_mixed_status_table()
    for row in mixed:
        errors = status_ok_score_rules(row)
        check(f"row_contract_{row['request_id']}", errors == [], "; ".join(errors))

    zero_failure = dict(mixed[1])
    zero_failure["score"] = 0
    check(
        "failed_score_empty_not_zero",
        any("empty score" in err or "score 0" in err for err in status_ok_score_rules(zero_failure)),
        "score=0 on runtime_error is rejected",
    )

    nan_ok = dict(mixed[0])
    nan_ok["score"] = float("nan")
    inf_ok = dict(mixed[0])
    inf_ok["score"] = float("inf")
    check("nan_is_failure", any("NaN/Inf" in err or "finite" in err for err in status_ok_score_rules(nan_ok)))
    check("inf_is_failure", any("NaN/Inf" in err or "finite" in err for err in status_ok_score_rules(inf_ok)))

    subset = synthetic_predictions_success_subset()
    illegal_universe = inner_join_success(planned, subset)
    legal_universe = left_join_planned(planned, subset)
    check(
        "missing_keys_not_collapsed_to_success",
        len(illegal_universe) == 1 and len(legal_universe) == 3,
        "inner join would keep 1 success row; left join keeps all 3 planned keys",
    )
    check(
        "missing_key_score_empty",
        all(
            (row["request_id"] == "req.A")
            or (row["status"] != "ok" and is_empty_score(row.get("score")))
            for row in legal_universe
        ),
    )

    shuffled = copy.deepcopy(mixed)
    random.Random(11).shuffle(shuffled)
    by_request_before = {row["request_id"]: row["score"] for row in mixed}
    by_request_after = {row["request_id"]: row["score"] for row in shuffled}
    check(
        "shuffle_preserves_request_id",
        by_request_before == by_request_after
        and [row["request_id"] for row in shuffled] != [row["request_id"] for row in mixed],
    )

    empty_a = {
        "run_id": "SYNTH.run.contract",
        "request_id": "req.A",
        "model_variant_id": None,
        "output_kind": "ranking_score",
        "output_target": "engineering_dummy_score",
    }
    empty_b = dict(empty_a)
    empty_match_raised = False
    try:
        prediction_key(empty_a) == prediction_key(empty_b)
    except CheckError:
        empty_match_raised = True
    check(
        "empty_model_keys_do_not_match",
        empty_match_raised and not key_parts_joinable(empty_a),
    )

    rejected = validate_input(
        {"request_id": "req.A", "spacer": "GNNNN", "efficiency": 0.2, "y": 0.2}
    )
    accepted = validate_input({"request_id": "req.A", "spacer": "GNNNN", "pbs": "AAA"})
    check(
        "efficiency_column_in_input_rejected",
        rejected["accepted"] is False
        and "efficiency" in rejected["rejected_fields"]
        and "y" in rejected["rejected_fields"]
        and accepted["accepted"] is True,
    )

    y = [2.0, 5.0, 20.0, 40.0]
    selected = [5.0, 20.0]
    k = 2
    best = best_measured_at_k(selected)
    regret = observed_regret_at_k(y, selected)
    random_expected = expected_random_best_at_k(y, k)
    gain = gain_over_random_at_k(best, random_expected["value"])
    check("hand_example_best_selected_20", best == 20.0)
    check("hand_example_regret_20", regret == 20.0)
    check(
        "hand_example_random_expected_27.5",
        random_expected["status"] == "ok" and abs(random_expected["value"] - 27.5) < 1e-12,
        f"value={random_expected['value']}",
    )
    check("hand_example_gain_minus_7.5", abs(gain - (-7.5)) < 1e-12, f"value={gain}")
    check(
        "hand_example_is_not_model_score",
        True,
        "synthetic metric check only; not a model score; not formal S11 scoring",
    )

    small = expected_random_best_at_k([2.0], 2)
    check(
        "N_g_lt_k_not_applicable",
        small["status"] == "not_applicable"
        and small["value"] is None
        and small["used_min_k_N_g"] is False,
    )
    check("forbid_min_k_N_g", forbid_min_k(1, 2) == "not_applicable")

    s02_families = {model["model_family_id"] for model in registry["models"]}
    s02_variants = {model["model_variant_id"] for model in registry["models"]}
    family_rows = [
        row
        for row in attempts["runs"]
        if row["attempt_id"].endswith(".family")
    ]
    extra_rows = [
        row
        for row in attempts["runs"]
        if not row["attempt_id"].endswith(".family")
    ]
    attempt_families = {row["model_family_id"] for row in family_rows}
    check(
        "attempt_families_reuse_s02",
        attempt_families == s02_families,
        f"n_families={len(attempt_families)}",
    )
    check("n_s02_variants_33", len(s02_variants) == 33)
    check("one_row_per_family", len(family_rows) == len(s02_families) == 18)
    check("tp53_extra_row_present", len(extra_rows) == 1)

    ok_nonempty = []
    for row in attempts["runs"]:
        status = row.get("status")
        score = row.get("score")
        check(
            f"attempt_status_legal_{row['attempt_id']}",
            status in RUN_STATUSES,
        )
        if status == "ok" and not is_empty_score(score):
            ok_nonempty.append(row["attempt_id"])
        if status != "ok":
            check(
                f"attempt_failure_score_empty_{row['attempt_id']}",
                is_empty_score(score),
            )
        for variant_id in row.get("model_variant_ids", []):
            check(
                f"variant_from_s02_{variant_id}",
                variant_id in s02_variants,
            )
    check(
        "no_real_ok_nonempty_score",
        ok_nonempty == [] and attempts.get("this_step_real_ok_nonempty_score_count") == 0,
        "attempted_runs has zero ok+nonempty score rows",
    )
    check("prediction_rows_empty", attempts.get("prediction_rows") == [])

    tp53 = extra_rows[0]
    check(
        "deepprime_tp53_missing_input_wt74",
        tp53["model_family_id"] == "DeepPrime"
        and tp53["status"] == "missing_input"
        and tp53["reason_code"] == "required_missing_wt74"
        and tp53["score"] is None
        and "required_missing_wt74" in tp53["reason"]
        and tp53.get("not_data_missing") is True
        and tp53.get("family_remains_in_U") is True
        and tp53.get("not_unsupported_input") is True,
    )

    weightless_needles = ("asset_unavailable", "missing")
    for row in family_rows:
        blob = f"{row.get('reason_code', '')} {row.get('reason', '')}"
        check(
            f"family_reason_asset_or_missing_{row['model_family_id']}",
            any(needle in blob for needle in weightless_needles),
        )
        check(
            f"family_status_not_ok_{row['model_family_id']}",
            row["status"] != "ok",
        )

    deepprime_family = next(
        row for row in family_rows if row["model_family_id"] == "DeepPrime"
    )
    check(
        "deepprime_weights_not_capability_out",
        deepprime_family["status"] == "runtime_error"
        and deepprime_family["reason_code"] == "asset_unavailable"
        and deepprime_family.get("not_capability_out") is True,
    )

    minsepie = next(row for row in family_rows if row["model_family_id"] == "MinsePIE")
    check(
        "minsepie_not_absolute_efficiency",
        minsepie.get("this_step_emitted_absolute_efficiency") is False
        and minsepie.get("not_b2_absolute_rate") is True
        and "绝对效率" in minsepie["reason"]
        and minsepie["status"] != "ok"
        and is_empty_score(minsepie["score"]),
    )

    tfm = next(row for row in family_rows if row["model_family_id"] == "TFM")
    check(
        "tfm_no_dedicated_channel_u_unknown",
        tfm.get("dedicated_channel") is False
        and tfm.get("U01_to_U12") == "unknown"
        and tfm.get("does_not_exit_denominator_due_to_absence") is True
        and tfm["reason_code"] == "asset_unavailable",
    )

    check(
        "single_rejection_not_batch_coverage",
        policy["single_request_rejection_is_not_batch_coverage"][
            "mark_whole_family_unsupported_because_one_source_missing_field"
        ]
        == "forbidden"
        and deepprime_family["status"] != "unsupported_input"
        and tp53["status"] == "missing_input",
        "TP53 wt74 is missing_input; DeepPrime family is asset_unavailable, not unsupported_input",
    )

    print("ALL CHECKS PASSED")
    print("ok_nonempty_score_in_attempted_runs: 0")
    print("synthetic_ok_rows_are_SYNTH.engineering_only_not_s02_models")


def main() -> int:
    try:
        run_checks()
    except CheckError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
