#!/usr/bin/env python3
"""S09 Agent B synthetic handover firmware.

Engineering properties only. Not a real model, not official scoring,
not an accepted baseline, not TP53/MinsePIE materialization.

Run:
  /Users/kmaycial/Downloads/agent/TFM\\ Project/.venv/bin/python \\
    run_s09_handoff_checks.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd
import yaml

FIXTURES = Path(__file__).resolve().parent
DRAFT_B = FIXTURES.parent
ATTACKS = FIXTURES / "attacks"

EMPTY_SENTINELS = {"", "nan", "none", "null", "na", "<na>", "nat"}
FAILURE_STATUSES = {
    "runtime_error",
    "timeout",
    "unsupported_input",
    "missing_input",
    "abstain",
}
FORBIDDEN_INPUT_NAME_SUBSTR = (
    "efficiency",
    "averageedited",
    "percins",
    "corr_perc",
    "result_path",
    "truth_path",
    "sealed_truth",
)
FORBIDDEN_INPUT_VALUE_SUBSTR = (
    "feat8",
    ".fastq",
    ".pt",
    ".pkl",
    ".sav",
    "sealed_truth",
)
SEVEN = (
    "task_manifest",
    "model_inputs",
    "sealed_truth",
    "eligibility",
    "split_manifest",
    "support_manifest",
    "lineage",
)
YAML_FILES = (
    "seven_table_schema.yaml",
    "request_mapping_schema.yaml",
    "input_validation_schema.yaml",
    "label_usage_rules.yaml",
)
INFERENCE_FORBIDDEN_NAMES = {"sealed_truth.csv", "sealed_truth.parquet"}


class EmptyKeyJoinError(ValueError):
    pass


class ModelInputLeakError(ValueError):
    pass


class EligibilityScopeError(ValueError):
    pass


class FailedPredictionZeroError(ValueError):
    pass


class LabelUsageError(ValueError):
    pass


class MountPolicyError(ValueError):
    pass


def is_empty_key(value) -> bool:
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass
    text = str(value).strip().lower()
    return text in EMPTY_SENTINELS


def refuse_empty_keys(frame: pd.DataFrame, columns: list[str], frame_name: str) -> None:
    for col in columns:
        if col not in frame.columns:
            raise KeyError(f"{frame_name} missing join key {col}")
        bad = frame[col].map(is_empty_key)
        if bool(bad.any()):
            n_bad = int(bad.sum())
            raise EmptyKeyJoinError(
                f"refuse empty-key join on {col} ({frame_name}, n={n_bad}): "
                "empty keys must not match each other; "
                "pandas merge default is not a scientific identity"
            )


def scientific_join(
    left: pd.DataFrame,
    right: pd.DataFrame,
    on,
    how: str = "inner",
    validate: str | None = None,
) -> pd.DataFrame:
    keys = [on] if isinstance(on, str) else list(on)
    refuse_empty_keys(left, keys, "left")
    refuse_empty_keys(right, keys, "right")
    # validate may check declared cardinality but cannot replace identity.
    return pd.merge(left, right, on=keys, how=how, validate=validate)


def load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise TypeError(f"{path.name} did not parse to a mapping")
    return data


def read_csv(path: Path, as_str: bool = False) -> pd.DataFrame:
    if as_str:
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    return pd.read_csv(path)


def check_yaml_hard_defaults(docs: dict[str, dict]) -> None:
    seven = docs["seven_table_schema.yaml"]
    assert seven["task_eligible"] is False
    assert seven["panel_id"] == "unassigned"
    assert seven["batch_corrected"] is False
    assert seven["fit_executed"] is False
    assert seven["this_step_produces_scope_model_rows"] is False
    assert seven["this_step_generates_common_panel_members"] is False
    assert seven["this_step_scores_formal_models"] is False
    assert seven["k_report"] == [1, 3, 5]
    assert seven["delta"] is None
    assert seven["majority_numeric_threshold"] == "unset"
    assert seven["pandas_merge_validate_cannot_replace_scientific_identity"] is True
    assert seven["s09_scope_rules"]["scope_data"]["model_id_present"] is False
    assert seven["s09_scope_rules"]["scope_model"]["produced_in_s09"] is False
    mapping = docs["request_mapping_schema.yaml"]
    validation = docs["input_validation_schema.yaml"]
    usage = docs["label_usage_rules.yaml"]
    assert mapping["not_a_master_data_table"] is True
    assert mapping["this_step_fills_real_model_calls"] is False
    assert validation["not_a_master_data_table"] is True
    assert validation["this_step_fills_real_model_calls"] is False
    assert usage["acquisition_once_counts_once"] is True
    assert usage["final_query_never_enters_training"] is True
    assert usage["fit_executed"] is False
    for name, doc in docs.items():
        assert doc.get("decision") in {"提案", "未验证"}, name
        assert doc.get("task_eligible") is False, name


def check_empty_key_intercept() -> None:
    left = read_csv(ATTACKS / "empty_keys_left.csv", as_str=True)
    right = read_csv(ATTACKS / "empty_keys_right.csv", as_str=True)
    pandas_hit = pd.merge(left, right, on="request_id", how="inner")
    n_pandas = len(pandas_hit)
    print(f"pandas_default_empty_key_matches={n_pandas}")
    if n_pandas < 1:
        raise AssertionError(
            "expected pandas to match empty-string keys; fixture may have been read as NA"
        )
    try:
        scientific_join(left, right, on="request_id")
    except EmptyKeyJoinError as exc:
        print(f"interceptor_refused={exc}")
    else:
        raise AssertionError("empty-string keys were not refused")

    eligibility = read_csv(FIXTURES / "eligibility.csv")
    a = eligibility.copy()
    b = eligibility.copy()
    a["model_variant_id"] = a["model_variant_id"].fillna("")
    b["model_variant_id"] = b["model_variant_id"].fillna("")
    pandas_model_key = pd.merge(a, b, on="model_variant_id", how="inner")
    print(f"pandas_filled_empty_model_key_matches={len(pandas_model_key)}")
    if len(pandas_model_key) < 2:
        raise AssertionError("expected empty model keys to cartesian-match after fillna('')")
    validate_ok = True
    try:
        pd.merge(a, b, on="model_variant_id", how="inner", validate="m:m")
    except Exception:
        validate_ok = False
    if not validate_ok:
        raise AssertionError("merge(validate=) should not be the line of defense here")
    try:
        scientific_join(a, b, on="model_variant_id", validate="m:m")
    except EmptyKeyJoinError:
        print("empty_model_keys_refused_despite_pandas_validate=m:m")
    else:
        raise AssertionError("empty model keys were not refused")


def find_model_input_leaks(frame: pd.DataFrame) -> list[str]:
    hits: list[str] = []
    for col in frame.columns:
        lowered = col.lower()
        if any(part in lowered for part in FORBIDDEN_INPUT_NAME_SUBSTR):
            hits.append(f"column:{col}")
        if lowered in {"fold", "test", "y", "y_native", "split_role"}:
            hits.append(f"column:{col}")
    for col in frame.columns:
        series = frame[col]
        if series.dtype == object or str(series.dtype).startswith("string"):
            for value in series.astype(str):
                lowered = value.lower()
                if any(part in lowered for part in FORBIDDEN_INPUT_VALUE_SUBSTR):
                    hits.append(f"value:{col}={value}")
    return hits


def check_model_inputs_legal_and_attacks() -> None:
    legal = read_csv(FIXTURES / "model_inputs.csv")
    leaks = find_model_input_leaks(legal)
    if leaks:
        raise ModelInputLeakError(f"legal model_inputs leaked {leaks}")
    pbs_lens = set(legal["pbs"].astype(str).map(len))
    if pbs_lens != {13}:
        raise AssertionError(f"synthetic PBS length must be 13, got {pbs_lens}")

    for attack_name in (
        "model_inputs_efficiency.csv",
        "model_inputs_result_path.csv",
    ):
        attack = read_csv(ATTACKS / attack_name)
        hits = find_model_input_leaks(attack)
        if not hits:
            raise AssertionError(f"{attack_name} should have been rejected")
        print(f"model_inputs_attack_refused={attack_name} hits={hits}")


def check_eligibility_scope() -> None:
    legal = read_csv(FIXTURES / "eligibility.csv")
    if (legal["scope"] == "model").any():
        raise EligibilityScopeError("S09 fixtures must not contain scope=model rows")
    if not (legal["scope"] == "data").all():
        raise EligibilityScopeError("S09 legal eligibility must be scope=data")
    if legal["model_variant_id"].map(lambda v: not is_empty_key(v)).any():
        raise EligibilityScopeError("scope=data rows must not carry a model id")
    eligible = legal["task_eligible"].astype(str).str.lower()
    if not (eligible == "false").all():
        raise EligibilityScopeError("task_eligible must be false")

    attack = read_csv(ATTACKS / "eligibility_scope_model_missing_id.csv")
    model_rows = attack[attack["scope"] == "model"]
    if model_rows.empty:
        raise AssertionError("attack fixture missing scope=model")
    if not bool(model_rows["model_variant_id"].map(is_empty_key).any()):
        raise AssertionError("attack should have empty model_variant_id")
    raise_missing = False
    try:
        if bool(model_rows["model_variant_id"].map(is_empty_key).any()):
            raise EligibilityScopeError(
                "scope=model requires nonempty model_variant_id"
            )
    except EligibilityScopeError:
        raise_missing = True
    if not raise_missing:
        raise AssertionError("missing model_variant_id was not refused")
    print("scope=model_missing_model_variant_id_refused")

    try:
        if (attack["scope"] == "model").any():
            raise EligibilityScopeError("S09 must not produce scope=model rows")
    except EligibilityScopeError:
        print("s09_forbids_scope_model_rows")
    else:
        raise AssertionError("S09 did not refuse scope=model")


def check_failed_predictions_not_zero() -> None:
    legal = read_csv(FIXTURES / "predictions_firmware.csv")
    failed = legal[legal["status"].isin(FAILURE_STATUSES)]
    if failed.empty:
        raise AssertionError("firmware predictions should include a failure row")
    for _, row in failed.iterrows():
        if not is_empty_key(row["score"]):
            raise FailedPredictionZeroError(
                f"failure row has score={row['score']}; must be empty, not zero"
            )
    print("legal_failure_score_empty=true")

    attack = read_csv(ATTACKS / "predictions_failed_as_zero.csv")
    refused = False
    for _, row in attack.iterrows():
        if row["status"] in FAILURE_STATUSES and not is_empty_key(row["score"]):
            if float(row["score"]) == 0.0:
                refused = True
                print("failed_prediction_filled_as_zero_refused")
                break
    if not refused:
        raise AssertionError("zero-filled failure was not caught")


def check_label_usage() -> None:
    legal = read_csv(FIXTURES / "label_usage_manifest.csv")
    if legal["used_final_query"].astype(str).str.lower().eq("true").any():
        raise LabelUsageError("final query entered usage ledger as used")
    if legal["hidden_as_deterministic_cleaning"].astype(str).str.lower().eq("true").any():
        raise LabelUsageError("target-fitted transform hidden as cleaning")
    if legal["fit_executed"].astype(str).str.lower().eq("true").any():
        raise LabelUsageError("fit_executed must be false this step")
    if legal["split_role_of_source"].eq("query").any():
        raise LabelUsageError("query labels used as support/train")
    purposes = set(legal["purpose"])
    allowed = {
        "bridge",
        "imputation",
        "feature_selection",
        "hyperparameter_tuning",
        "early_stopping",
        "calibration",
        "context",
        "none",
    }
    if not purposes <= allowed:
        raise LabelUsageError(f"unexpected purpose {purposes - allowed}")

    attack = read_csv(ATTACKS / "label_usage_final_q.csv")
    bad = (
        attack["used_final_query"].astype(str).str.lower().eq("true")
        | attack["hidden_as_deterministic_cleaning"].astype(str).str.lower().eq("true")
        | attack["split_role_of_source"].eq("query")
    )
    if not bool(bad.any()):
        raise AssertionError("final-Q attack fixture was not flagged")
    print("label_usage_final_q_or_hidden_cleaning_refused")


def check_metric_worked_example() -> None:
    y = [2, 5, 20, 40]
    k = 2
    selected = [5, 20]
    best_measured_at_k = max(selected)
    observed_regret_at_k = max(y) - best_measured_at_k
    sorted_y = sorted(y)
    n = len(y)
    denom = math.comb(n, k)
    expectation = 0.0
    for j in range(k, n + 1):
        expectation += sorted_y[j - 1] * math.comb(j - 1, k - 1) / denom
    gain = best_measured_at_k - expectation
    pairs = []
    for i, a in enumerate(y):
        for b in y[i + 1 :]:
            pairs.append((a, b, max(a, b)))
    pair_mean = sum(item[2] for item in pairs) / len(pairs)

    print("METRIC_WORKED_EXAMPLE (validates the metric only)")
    print("not_a_real_model=true")
    print("not_s09_official_scoring=true")
    print(f"candidates_percent={y}")
    print(f"k={k}")
    print(f"selected_percent={selected}")
    print(f"best_measured_at_k={best_measured_at_k}")
    print(f"observed_regret_percentage_points={observed_regret_at_k}")
    print(f"random_pair_bests={[item[2] for item in pairs]}")
    print(f"E_random_best={expectation}")
    print(f"pair_enumeration_mean={pair_mean}")
    print(f"gain_over_random_percentage_points={gain}")

    assert best_measured_at_k == 20
    assert observed_regret_at_k == 20
    assert len(pairs) == 6
    assert abs(expectation - 27.5) < 1e-12
    assert abs(pair_mean - 27.5) < 1e-12
    assert abs(gain - (-7.5)) < 1e-12
    print("metric_assertions=PASS")


def check_ng_lt_k() -> None:
    def status(n_g: int, k: int) -> str:
        if n_g < k:
            return "not_applicable"
        return "ok"

    n_g, k = 2, 3
    got = status(n_g, k)
    min_k = min(k, n_g)
    print(f"N_g={n_g} k={k} status={got} forbid_min_k_N_g={min_k}")
    assert got == "not_applicable"
    assert min_k == 2
    assert got != "ok"
    # Using min(k, N_g) would silently score a 2-candidate pool at k=3.
    if got == "not_applicable" and min_k == n_g:
        print("N_g_lt_k_not_applicable_forbid_min_k_N_g=PASS")
    else:
        raise AssertionError("N_g<k policy failed")


def check_legal_package_invariants() -> None:
    tables = {name: read_csv(FIXTURES / f"{name}.csv") for name in SEVEN}
    task = tables["task_manifest"]
    if not (task["panel_id"] == "unassigned").all():
        raise AssertionError("panel_id must remain unassigned")
    if task["request_id"].map(is_empty_key).any():
        raise EmptyKeyJoinError("legal task_manifest has empty request_id")
    joined = scientific_join(
        task,
        tables["model_inputs"],
        on="request_id",
        how="left",
        validate="m:1",
    )
    if joined["spacer"].map(is_empty_key).any():
        raise AssertionError("every request must have model_inputs")

    obs_per_req = task.groupby("request_id")["observation_id"].nunique()
    if int(obs_per_req.max()) < 2:
        raise AssertionError("fixture should demonstrate 1:n request:observation")
    cand_per_req_obs = task.groupby("request_id")["candidate_id"].nunique()
    # REQ.001 has two observations of the same candidate (technical replicate).
    if int(cand_per_req_obs.loc["SYN.S09B.REQ.001"]) != 1:
        raise AssertionError("technical replicates must not increase candidate count")

    query = set(
        tables["split_manifest"]
        .loc[tables["split_manifest"]["role"] == "query", "object_id"]
    )
    support_members = set(tables["support_manifest"]["member_object_id"])
    if query & support_members:
        raise LabelUsageError("query objects appeared in support members")

    truth_labels = tables["lineage"]["used_for"].eq("label")
    if tables["lineage"].loc[truth_labels, "visible_to_inference"].astype(str).str.lower().eq("true").any():
        raise MountPolicyError("label lineage visible to inference")

    for name, frame in tables.items():
        frame.to_parquet(FIXTURES / f"{name}.parquet", index=False)
    print("wrote_parquet_copies=true")


def check_inference_mount_policy() -> None:
    def may_open(filename: str) -> None:
        if filename in INFERENCE_FORBIDDEN_NAMES:
            raise MountPolicyError(
                f"inference worker must not mount {filename}; "
                "do not mount a directory that contains sealed_truth"
            )

    may_open("model_inputs.csv")
    may_open("task_manifest.csv")
    refused = False
    try:
        may_open("sealed_truth.csv")
    except MountPolicyError:
        refused = True
        print("inference_mount_sealed_truth_refused")
    if not refused:
        raise AssertionError("sealed_truth mount was not refused")


def main() -> int:
    print("S09 Agent B firmware: engineering checks only")
    print("not_a_real_model=true")
    print("not_accepted_baseline=true")
    print("not_official_scoring=true")
    docs = {name: load_yaml(DRAFT_B / name) for name in YAML_FILES}
    checks = [
        ("yaml_hard_defaults", lambda: check_yaml_hard_defaults(docs)),
        ("empty_key_intercept", check_empty_key_intercept),
        ("model_inputs_leaks", check_model_inputs_legal_and_attacks),
        ("eligibility_scope", check_eligibility_scope),
        ("failed_predictions_not_zero", check_failed_predictions_not_zero),
        ("label_usage", check_label_usage),
        ("metric_worked_example", check_metric_worked_example),
        ("N_g_lt_k", check_ng_lt_k),
        ("legal_package_invariants", check_legal_package_invariants),
        ("inference_mount_policy", check_inference_mount_policy),
    ]
    failed: list[str] = []
    for name, fn in checks:
        try:
            fn()
            print(f"PASS {name}")
        except Exception as exc:
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
            failed.append(name)
    if failed:
        print(f"FIRMWARE_PASSED=false failed={failed}")
        return 1
    print("FIRMWARE_PASSED=true")
    return 0


if __name__ == "__main__":
    sys.exit(main())
