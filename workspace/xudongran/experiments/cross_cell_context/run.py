"""Run the fixed-budget HEK293T+A549 -> HeLa context experiment."""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from experiments.cross_cell_context.data import (
    LABEL,
    arrays,
    load_prepared_tables,
    prepare_tables,
)
from experiments.cross_cell_context.models import (
    conventional_models,
    score_regression,
    tabpfn_factory,
    tabpfn_predict,
)
from modules.context_retrieval import (
    BalancedFloorQueryCoverConfig,
    select_balanced_floor_query_cover,
)
from pipelines.tl_andi import (
    prepare_tl_andi_retrieval,
    retarget_tl_andi_retrieval,
    retrieve_tl_andi_context,
)
from sklearn.model_selection import GroupShuffleSplit

STAGES = ("prepare", "direct", "policy", "tl-andi", "summarize", "all")
HERE = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--config", type=Path, default=HERE / "config.json")
    args = parser.parse_args()
    config = _load_config(args.config.resolve())
    artifacts = Path(config["artifact_dir"])
    artifacts.mkdir(parents=True, exist_ok=True)

    stages = (
        ("prepare", "direct", "policy", "tl-andi", "summarize")
        if args.stage == "all"
        else (args.stage,)
    )
    for stage in stages:
        started = time.perf_counter()
        if stage == "prepare":
            _prepare(config)
        elif stage == "direct":
            _direct(config)
        elif stage == "policy":
            _policy(config)
        elif stage == "tl-andi":
            _tl_andi(config)
        elif stage == "summarize":
            _summarize(config)
        print(f"{stage}: {time.perf_counter() - started:.2f}s", flush=True)
    return 0


def _prepare(config: dict[str, Any]) -> None:
    tables = prepare_tables(
        config["data_workbook"],
        config["artifact_dir"],
        expanded_source_cap=int(config["expanded_source_cap"]),
        random_state=int(config["random_state"]),
    )
    print(
        json.dumps(
            {
                "base_train": len(tables.base_train),
                "query_hela": len(tables.query_hela),
                "expanded_source": len(tables.expanded_source),
                "sealed_test_opened": False,
            },
            indent=2,
        ),
        flush=True,
    )


def _direct(config: dict[str, Any]) -> None:
    tables = load_prepared_tables(config["artifact_dir"])
    X_train, y_train = arrays(tables.base_train)
    X_query, y_query = arrays(tables.query_hela)
    budget = int(config["context_budget"])
    if budget != len(X_train):
        raise RuntimeError("direct reproduction requires the full 8,023-row base context")
    selected = np.arange(len(X_train), dtype=np.int64)
    factory = tabpfn_factory(
        config["tabpfn_backend"],
        device=config["devices"]["direct_and_policy"],
    )
    started = time.perf_counter()
    prediction = tabpfn_predict(factory, X_train[selected], y_train[selected], X_query)
    tabpfn_seconds = time.perf_counter() - started
    results: dict[str, Any] = {
        "tabpfn3_original_context": {
            **score_regression(y_query, prediction),
            "context_rows": len(selected),
            "fit_predict_seconds": tabpfn_seconds,
        }
    }
    for name, model in conventional_models().items():
        started = time.perf_counter()
        model.fit(X_train, y_train)
        tree_prediction = np.asarray(model.predict(X_query), dtype=float)
        results[name] = {
            **score_regression(y_query, tree_prediction),
            "context_rows": len(X_train),
            "fit_predict_seconds": time.perf_counter() - started,
        }
    np.savez_compressed(
        Path(config["artifact_dir"]) / "direct_predictions.npz",
        tabpfn3=prediction,
        selected_indices=selected,
    )
    _write_json(
        Path(config["artifact_dir"]) / "direct.json",
        {
            "status": "PASS",
            "method": "direct_TabPFN3_with_original_full_context",
            "context_budget": budget,
            "query_rows": len(X_query),
            "training_rows": len(X_train),
            "sealed_test_opened": False,
            "results": results,
        },
    )


def _policy(config: dict[str, Any]) -> None:
    tables = load_prepared_tables(config["artifact_dir"])
    X_train, y_train = arrays(tables.base_train)
    X_source, y_source = arrays(tables.expanded_source)
    X_query, y_query = arrays(tables.query_hela)
    tune_train, tune_validation = _group_validation_split(
        tables.base_train,
        random_state=int(config["random_state"]),
    )
    policy = config["policy_context"]
    budget = int(config["context_budget"])
    factory = tabpfn_factory(
        config["tabpfn_backend"],
        device=config["devices"]["direct_and_policy"],
    )
    candidates: list[dict[str, Any]] = []
    for floor in map(float, policy["floor_fractions"]):
        ratios = (1.0,) if floor == 1.0 else tuple(map(float, policy["representative_ratios"]))
        for ratio in ratios:
            candidate_config = BalancedFloorQueryCoverConfig(
                budget=budget,
                floor_fraction=floor,
                representative_ratio=ratio,
                label_bins=int(policy["label_bins"]),
                neighbor_depth=int(policy["neighbor_depth"]),
                random_state=int(config["random_state"]),
            )
            started = time.perf_counter()
            selection = select_balanced_floor_query_cover(
                X_source,
                y_source,
                X_train[tune_validation],
                candidate_config,
                query_row_ids=tune_validation,
            )
            prediction = tabpfn_predict(
                factory,
                X_source[selection.indices],
                y_source[selection.indices],
                X_train[tune_validation],
            )
            candidates.append(
                {
                    "candidate_id": candidate_config.candidate_id,
                    "floor_fraction": floor,
                    "representative_ratio": ratio,
                    "maximum_neighbor_rank": selection.maximum_neighbor_rank,
                    **score_regression(y_train[tune_validation], prediction),
                    "seconds": time.perf_counter() - started,
                }
            )
            print(candidates[-1], flush=True)
    best = max(
        candidates,
        key=lambda row: (
            _finite_or_negative_infinity(row["spearman"]),
            -float(row["mae"]),
            row["candidate_id"],
        ),
    )
    final_config = BalancedFloorQueryCoverConfig(
        budget=budget,
        floor_fraction=float(best["floor_fraction"]),
        representative_ratio=float(best["representative_ratio"]),
        label_bins=int(policy["label_bins"]),
        neighbor_depth=int(policy["neighbor_depth"]),
        random_state=int(config["random_state"]),
    )
    started = time.perf_counter()
    selection = select_balanced_floor_query_cover(
        X_source,
        y_source,
        X_query,
        final_config,
    )
    prediction = tabpfn_predict(
        factory,
        X_source[selection.indices],
        y_source[selection.indices],
        X_query,
    )
    final_seconds = time.perf_counter() - started
    np.savez_compressed(
        Path(config["artifact_dir"]) / "policy_predictions.npz",
        prediction=prediction,
        selected_indices=selection.indices,
    )
    _write_json(
        Path(config["artifact_dir"]) / "policy.json",
        {
            "status": "PASS",
            "method": "balanced_floor_query_cover_regression",
            "origin": "PolicyContext balanced_floor_qct_ls_uncorrected (Ours no LS)",
            "regression_adaptation": (
                "continuous training labels are quantile-binned for the balanced floor; "
                "original continuous labels are used by TabPFN3; no label-shift correction"
            ),
            "context_budget": budget,
            "expanded_candidate_rows": len(X_source),
            "expanded_source_sheets": sorted(
                map(int, tables.expanded_source["source_sheet"].unique())
            ),
            "query_rows": len(X_query),
            "validation": {
                "split": "one fixed GroupShuffleSplit by target_locus_id",
                "train_rows": len(tune_train),
                "validation_rows": len(tune_validation),
                "candidates": candidates,
                "selected": best,
            },
            "final": {
                **score_regression(y_query, prediction),
                "context_rows": len(selection.indices),
                "floor_rows": len(selection.floor_indices),
                "query_conditioned_rows": len(selection.query_indices),
                "maximum_neighbor_rank": selection.maximum_neighbor_rank,
                "fit_select_predict_seconds": final_seconds,
            },
            "query_labels_used_for_context_selection": False,
            "sealed_test_opened": False,
        },
    )


def _tl_andi(config: dict[str, Any]) -> None:
    tables = load_prepared_tables(config["artifact_dir"])
    X_target, y_target = arrays(tables.base_train)
    X_query, y_query = arrays(tables.query_hela)
    X_source, y_source = arrays(tables.expanded_source)
    tune_train, tune_validation = _group_validation_split(
        tables.base_train,
        random_state=int(config["random_state"]),
    )
    budget = int(config["context_budget"])
    tl_config = config["tl_andi"]
    factory = tabpfn_factory(
        config["tabpfn_backend"],
        device=config["devices"]["tl_andi"],
    )
    pilot_local = _stratified_indices(
        tables.base_train.iloc[tune_train].reset_index(drop=True),
        min(budget, len(tune_train)),
        random_state=int(config["random_state"]),
    )
    pilot_indices = tune_train[pilot_local]
    started = time.perf_counter()
    prepared = prepare_tl_andi_retrieval(
        X_source,
        y_source,
        X_target[pilot_indices],
        y_target[pilot_indices],
        model_factory=factory,
        bandwidth_quantiles=tuple(map(float, tl_config["bandwidth_quantiles"])),
        bandwidth_sample_size=int(tl_config["bandwidth_sample_size"]),
        kernel_batch_size=int(tl_config["kernel_batch_size"]),
        random_state=int(config["random_state"]),
    )
    preparation_seconds = time.perf_counter() - started
    candidates: list[dict[str, Any]] = []
    validation_scaled = prepared.query_scaler.transform(X_target[tune_validation]).astype(
        np.float32, copy=False
    )
    for bandwidth in prepared.bandwidths:
        for penalty in map(float, tl_config["penalties"]):
            started = time.perf_counter()
            retrieval = retrieve_tl_andi_context(
                prepared,
                X_target[tune_validation],
                bandwidth=float(bandwidth),
                penalty=penalty,
                budget=budget,
                query_representatives=int(tl_config["query_representatives"]),
            )
            prediction = tabpfn_predict(
                factory,
                prepared.source_scaled[retrieval.indices],
                retrieval.labels,
                validation_scaled,
            )
            candidates.append(
                {
                    "bandwidth": retrieval.bandwidth,
                    "penalty": penalty,
                    **score_regression(y_target[tune_validation], prediction),
                    "seconds": time.perf_counter() - started,
                }
            )
            print(candidates[-1], flush=True)
    best = max(
        candidates,
        key=lambda row: (
            _finite_or_negative_infinity(row["spearman"]),
            -float(row["mae"]),
            -float(row["bandwidth"]),
            -float(row["penalty"]),
        ),
    )

    final_pilot = _stratified_indices(
        tables.base_train,
        budget,
        random_state=int(config["random_state"]),
    )
    started = time.perf_counter()
    prepared = retarget_tl_andi_retrieval(
        prepared,
        X_target[final_pilot],
        y_target[final_pilot],
        model_factory=factory,
    )
    retrieval = retrieve_tl_andi_context(
        prepared,
        X_query,
        bandwidth=float(best["bandwidth"]),
        penalty=float(best["penalty"]),
        budget=budget,
        query_representatives=int(tl_config["query_representatives"]),
    )
    query_scaled = prepared.query_scaler.transform(X_query).astype(np.float32, copy=False)
    prediction = tabpfn_predict(
        factory,
        prepared.source_scaled[retrieval.indices],
        retrieval.labels,
        query_scaled,
    )
    final_seconds = time.perf_counter() - started
    np.savez_compressed(
        Path(config["artifact_dir"]) / "tl_andi_predictions.npz",
        prediction=prediction,
        selected_indices=retrieval.indices,
        distilled_labels=retrieval.labels,
    )
    _write_json(
        Path(config["artifact_dir"]) / "tl_andi.json",
        {
            "status": "PASS",
            "method": "tl_andi_retrieval_TabPFN3",
            "context_budget": budget,
            "expanded_source_rows": len(X_source),
            "expanded_source_sheets": sorted(
                map(int, tables.expanded_source["source_sheet"].unique())
            ),
            "query_rows": len(X_query),
            "validation": {
                "split": "same fixed GroupShuffleSplit by target_locus_id",
                "train_rows": len(tune_train),
                "validation_rows": len(tune_validation),
                "source_preparation_seconds": preparation_seconds,
                "candidates": candidates,
                "selected": best,
            },
            "final": {
                **score_regression(y_query, prediction),
                "context_rows": len(retrieval.indices),
                "fit_select_predict_seconds": final_seconds,
            },
            "query_representatives_for_selection": int(tl_config["query_representatives"]),
            "query_labels_used_for_context_selection": False,
            "original_base_train_sheets_excluded_from_source_pool": True,
            "sealed_test_opened": False,
        },
    )


def _summarize(config: dict[str, Any]) -> None:
    artifact_dir = Path(config["artifact_dir"])
    direct = _read_json(artifact_dir / "direct.json")
    policy = _read_json(artifact_dir / "policy.json")
    tl_andi = _read_json(artifact_dir / "tl_andi.json")
    rows = [
        {
            "method": "TabPFN3 + original HEK293T/A549 context",
            **direct["results"]["tabpfn3_original_context"],
        },
        {
            "method": "TabPFN3 + PolicyContext regression adaptation",
            **policy["final"],
        },
        {"method": "TabPFN3 + TL-ANDI retrieval", **tl_andi["final"]},
    ]
    for name, values in direct["results"].items():
        if name == "tabpfn3_original_context":
            continue
        rows.append({"method": f"{name} (full 8,023 reference)", **values})
    direct_spearman = float(direct["results"]["tabpfn3_original_context"]["spearman"])
    for row in rows:
        row["spearman_delta_vs_direct_tabpfn3"] = float(row["spearman"]) - direct_spearman
    report = {
        "status": "PASS",
        "experiment": "HEK293T+A549 context to full HeLa query",
        "primary_metric": "spearman",
        "context_budget_for_tabpfn3_methods": int(config["context_budget"]),
        "retrieval_candidate_rows": int(policy["expanded_candidate_rows"]),
        "query_rows_for_all_tabpfn3_methods": int(direct["query_rows"]),
        "tabpfn3_n_estimators": int(config["tabpfn_backend"]["kwargs"]["n_estimators"]),
        "gpu_policy": config["devices"],
        "methods": rows,
        "policy_validation_selection": policy["validation"]["selected"],
        "tl_andi_validation_selection": tl_andi["validation"]["selected"],
        "sealed_test_opened": False,
    }
    report_dir = Path(config["report_dir"])
    report_dir.mkdir(parents=True, exist_ok=True)
    _write_json(report_dir / "result.json", report)
    lines = [
        "# Cross-cell context retrieval result",
        "",
        (
            "All three TabPFN3 rows use the same 8,023-row context budget and the same "
            "full 4,050-row HeLa query. Direct TabPFN3 uses the original HEK293T+A549 "
            "context; the two query-aware methods retrieve 8,023 rows from a larger "
            "20,000-row candidate pool. Parameters were selected on a fixed internal "
            "split grouped by target locus. HeLa labels were used only for the final "
            "reported metrics. DLD1 was not opened."
        ),
        "",
        "| Method | Context | Spearman | Δ vs direct | MAE |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            f"| {row['method']} | {int(row['context_rows']):,} | "
            f"{float(row['spearman']):.6f} | "
            f"{float(row['spearman_delta_vs_direct_tabpfn3']):+.6f} | "
            f"{float(row['mae']):.6f} |"
        )
    lines.extend(
        [
            "",
            (
                "The PolicyContext row is the regression adaptation of `Ours no LS`: the "
                "balanced floor uses quantile bins of training outcomes, while TabPFN3 "
                "keeps the original continuous outcomes. Classification-only probability "
                "correction is intentionally omitted."
            ),
            "",
            (
                "The conventional models reproduce Wangheyi's fixed full-training "
                "references using the same 8,023 original rows."
            ),
            "",
            (
                "Spearman rank correlation is the primary metric inherited from the "
                "original experiment. MAE is retained because the mixed editor/cell "
                "candidate pool can improve ranking while shifting the absolute outcome "
                "scale."
            ),
        ]
    )
    (report_dir / "RESULT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


def _group_validation_split(
    frame: pd.DataFrame,
    *,
    random_state: int,
) -> tuple[np.ndarray, np.ndarray]:
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=random_state)
    train, validation = next(splitter.split(frame, groups=frame["target_locus_id"].to_numpy()))
    return np.sort(train), np.sort(validation)


def _stratified_indices(
    frame: pd.DataFrame,
    budget: int,
    *,
    random_state: int,
) -> np.ndarray:
    if budget > len(frame):
        raise ValueError("context budget exceeds table length")
    labels = frame[LABEL].to_numpy(dtype=float)
    edges = np.unique(np.quantile(labels, np.linspace(0.0, 1.0, 9)))
    bins = np.digitize(labels, edges[1:-1], right=True)
    strata = np.asarray(
        [f"{cell}:{label_bin}" for cell, label_bin in zip(frame["cell_line"], bins)]
    )
    rng = np.random.default_rng(random_state)
    pools = [rng.permutation(np.flatnonzero(strata == key)) for key in np.unique(strata)]
    cursor = np.zeros(len(pools), dtype=np.int64)
    chosen: list[int] = []
    while len(chosen) < budget:
        progressed = False
        for position, pool in enumerate(pools):
            if cursor[position] >= len(pool):
                continue
            chosen.append(int(pool[cursor[position]]))
            cursor[position] += 1
            progressed = True
            if len(chosen) == budget:
                break
        if not progressed:
            raise RuntimeError("strata exhausted before reaching context budget")
    return np.sort(np.asarray(chosen, dtype=np.int64))


def _load_config(path: Path) -> dict[str, Any]:
    config = json.loads(path.read_text(encoding="utf-8"))
    for key in ("data_workbook", "artifact_dir", "report_dir"):
        config[key] = str((path.parent / config[key]).resolve())
    backend = config["tabpfn_backend"]
    backend["kwargs"]["config_path"] = str(
        (path.parent / backend["kwargs"]["config_path"]).resolve()
    )
    allowed = {"cuda:4", "cuda:5"}
    if set(config["devices"].values()) - allowed:
        raise RuntimeError("experiment config may use only cuda:4 and cuda:5")
    return config


def _finite_or_negative_infinity(value: float) -> float:
    return float(value) if math.isfinite(float(value)) else -math.inf


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    raise SystemExit(main())
