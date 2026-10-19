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
from tfm_pe.experiments.cross_cell_context.data import (
    LABEL,
    arrays,
    load_prepared_tables,
    prepare_tables,
)
from tfm_pe.experiments.cross_cell_context.models import (
    conventional_models,
    release_accelerator_memory,
    score_regression,
    tabpfn_factory,
    tabpfn_predict,
)
from tfm_pe.modules.context_retrieval import (
    BalancedFloorQueryCoverConfig,
    select_balanced_floor_query_cover,
)
from tfm_pe.modules.transfer_learning.prediction import vanilla_transfer_predict
from tfm_pe.pipelines.tl_andi import (
    prepare_tl_andi_query_cost,
    prepare_tl_andi_retrieval,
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
        candidate_source_cap=int(config["candidate_source_cap"]),
        random_state=int(config["random_state"]),
    )
    print(
        json.dumps(
            {
                "base_train": len(tables.base_train),
                "query_hela": len(tables.query_hela),
                "candidate_source": len(tables.candidate_source),
                "sealed_test_opened": False,
            },
            indent=2,
        ),
        flush=True,
    )


def _direct(config: dict[str, Any]) -> None:
    tables = load_prepared_tables(config["artifact_dir"])
    X_base, y_base = arrays(tables.base_train)
    calibration, query = _split_hela(tables.query_hela, config)
    X_calibration, y_calibration = arrays(calibration)
    X_query, y_query = arrays(query)
    budget = int(config["context_budget"])
    if budget != len(X_base):
        raise RuntimeError("direct reproduction requires the full 8,023-row base context")
    factory = tabpfn_factory(
        config["tabpfn_backend"],
        device=config["devices"]["direct_and_policy"],
    )
    started = time.perf_counter()
    zero_shot_prediction = tabpfn_predict(factory, X_base, y_base, X_query)
    zero_shot_seconds = time.perf_counter() - started
    started = time.perf_counter()
    target_only_prediction = tabpfn_predict(
        factory,
        X_calibration,
        y_calibration,
        X_query,
    )
    target_only_seconds = time.perf_counter() - started
    mixed_X, mixed_y = _mixed_context(
        tables.candidate_source,
        calibration,
        budget=budget,
        random_state=int(config["random_state"]),
    )
    started = time.perf_counter()
    calibrated_prediction = tabpfn_predict(factory, mixed_X, mixed_y, X_query)
    calibrated_seconds = time.perf_counter() - started
    results: dict[str, Any] = {
        "tabpfn3_original_zero_shot": {
            **score_regression(y_query, zero_shot_prediction),
            "context_rows": len(X_base),
            "hela_calibration_rows": 0,
            "fit_predict_seconds": zero_shot_seconds,
        },
        "tabpfn3_hela_only": {
            **score_regression(y_query, target_only_prediction),
            "context_rows": len(X_calibration),
            "hela_calibration_rows": len(calibration),
            "candidate_source_rows": 0,
            "fit_predict_seconds": target_only_seconds,
        },
        "tabpfn3_unified_pool_calibrated": {
            **score_regression(y_query, calibrated_prediction),
            "context_rows": len(mixed_X),
            "hela_calibration_rows": len(calibration),
            "candidate_source_rows": len(tables.candidate_source),
            "fit_predict_seconds": calibrated_seconds,
        },
    }
    for name, model in conventional_models().items():
        started = time.perf_counter()
        model.fit(mixed_X, mixed_y)
        tree_prediction = np.asarray(model.predict(X_query), dtype=float)
        results[name] = {
            **score_regression(y_query, tree_prediction),
            "context_rows": len(mixed_X),
            "hela_calibration_rows": len(calibration),
            "candidate_source_rows": len(tables.candidate_source),
            "fit_predict_seconds": time.perf_counter() - started,
        }
    np.savez_compressed(
        Path(config["artifact_dir"]) / "direct_predictions.npz",
        tabpfn3_zero_shot=zero_shot_prediction,
        tabpfn3_hela_only=target_only_prediction,
        tabpfn3_unified_pool_calibrated=calibrated_prediction,
    )
    _write_json(
        Path(config["artifact_dir"]) / "direct.json",
        {
            "status": "PASS",
            "method": "unified_pool_baselines_and_original_reference",
            "context_budget": budget,
            "query_rows": len(X_query),
            "hela_calibration_rows": len(calibration),
            "hela_split_grouped_by": "target_locus_id",
            "base_training_rows": len(X_base),
            "candidate_source_rows": len(tables.candidate_source),
            "candidate_source_sheets": sorted(
                map(int, tables.candidate_source["source_sheet"].unique())
            ),
            "sealed_test_opened": False,
            "results": results,
        },
    )


def _policy(config: dict[str, Any]) -> None:
    tables = load_prepared_tables(config["artifact_dir"])
    X_source, y_source = arrays(tables.candidate_source)
    calibration, query = _split_hela(tables.query_hela, config)
    calibration_train, calibration_validation = _split_calibration(
        calibration,
        config,
    )
    X_calibration_train, y_calibration_train = arrays(calibration_train)
    X_calibration_validation, y_calibration_validation = arrays(calibration_validation)
    X_query, y_query = arrays(query)
    policy = config["policy_context"]
    budget = int(config["context_budget"])
    factory = tabpfn_factory(
        config["tabpfn_backend"],
        device=config["devices"]["direct_and_policy"],
    )
    candidates: list[dict[str, Any]] = []
    retrieval_budget = budget - len(calibration_train)
    for floor in map(float, policy["floor_fractions"]):
        ratios = (1.0,) if floor == 1.0 else tuple(map(float, policy["representative_ratios"]))
        for ratio in ratios:
            candidate_config = BalancedFloorQueryCoverConfig(
                budget=retrieval_budget,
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
                X_query,
                candidate_config,
            )
            context_X = np.vstack([X_calibration_train, X_source[selection.indices]])
            context_y = np.concatenate([y_calibration_train, y_source[selection.indices]])
            prediction = tabpfn_predict(
                factory,
                context_X,
                context_y,
                X_calibration_validation,
            )
            candidates.append(
                {
                    "candidate_id": candidate_config.candidate_id,
                    "floor_fraction": floor,
                    "representative_ratio": ratio,
                    "maximum_neighbor_rank": selection.maximum_neighbor_rank,
                    **score_regression(y_calibration_validation, prediction),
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
        budget=budget - len(calibration),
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
    X_calibration, y_calibration = arrays(calibration)
    context_X = np.vstack([X_calibration, X_source[selection.indices]])
    context_y = np.concatenate([y_calibration, y_source[selection.indices]])
    prediction = tabpfn_predict(
        factory,
        context_X,
        context_y,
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
            "candidate_source_rows": len(X_source),
            "candidate_source_sheets": sorted(
                map(int, tables.candidate_source["source_sheet"].unique())
            ),
            "query_rows": len(X_query),
            "hela_calibration_rows": len(calibration),
            "validation": {
                "split": "grouped split within the labeled HeLa calibration set",
                "calibration_train_rows": len(calibration_train),
                "calibration_validation_rows": len(calibration_validation),
                "candidates": candidates,
                "selected": best,
            },
            "final": {
                **score_regression(y_query, prediction),
                "context_rows": len(context_X),
                "hela_calibration_rows": len(calibration),
                "retrieved_source_rows": len(selection.indices),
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
    calibration, query = _split_hela(tables.query_hela, config)
    calibration_train, calibration_validation = _split_calibration(calibration, config)
    X_calibration_train, y_calibration_train = arrays(calibration_train)
    X_calibration_validation, y_calibration_validation = arrays(calibration_validation)
    X_calibration, y_calibration = arrays(calibration)
    X_query, y_query = arrays(query)
    X_source, y_source = arrays(tables.candidate_source)
    budget = int(config["context_budget"])
    anchor_budget = budget - len(calibration)
    tl_config = config["tl_andi"]
    factory = tabpfn_factory(
        config["tabpfn_backend"],
        device=config["devices"]["tl_andi"],
    )
    started = time.perf_counter()
    prepared = prepare_tl_andi_retrieval(
        X_source,
        y_source,
        X_calibration_train,
        y_calibration_train,
        model_factory=factory,
        bandwidth_quantiles=tuple(map(float, tl_config["bandwidth_quantiles"])),
        bandwidth_sample_size=int(tl_config["bandwidth_sample_size"]),
        kernel_batch_size=int(tl_config["kernel_batch_size"]),
        random_state=int(config["random_state"]),
    )
    spatial_cost = prepare_tl_andi_query_cost(
        prepared,
        X_query,
        query_representatives=tl_config["query_representatives"],
    )
    preparation_seconds = time.perf_counter() - started
    target_only_prediction = tabpfn_predict(
        factory,
        X_calibration_train,
        y_calibration_train,
        X_calibration_validation,
    )
    direct_context_X, direct_context_y = _mixed_context(
        tables.candidate_source,
        calibration_train,
        budget=budget,
        random_state=int(config["random_state"]),
    )
    direct_prediction = tabpfn_predict(
        factory,
        direct_context_X,
        direct_context_y,
        X_calibration_validation,
    )
    candidates: list[dict[str, Any]] = [
        {
            "method": "target_only_hela",
            **score_regression(y_calibration_validation, target_only_prediction),
            "source_anchor_rows": 0,
            "validation_context_rows": len(X_calibration_train),
        },
        {
            "method": "unified_pool_stratified_context",
            **score_regression(y_calibration_validation, direct_prediction),
            "source_anchor_rows": 0,
            "validation_context_rows": len(direct_context_X),
        },
    ]
    retrievals: dict[tuple[float, float], Any] = {}
    for bandwidth in prepared.bandwidths:
        for penalty in map(float, tl_config["penalties"]):
            started = time.perf_counter()
            retrieval = retrieve_tl_andi_context(
                prepared,
                X_query,
                bandwidth=float(bandwidth),
                penalty=penalty,
                budget=anchor_budget,
                query_representatives=tl_config["query_representatives"],
                spatial_cost=spatial_cost,
            )
            prediction = vanilla_transfer_predict(
                factory,
                "regression",
                X_source[retrieval.indices],
                retrieval.labels,
                X_calibration_train,
                y_calibration_train,
                X_calibration_validation,
            )
            release_accelerator_memory()
            record = {
                "method": "tl_andi",
                "bandwidth": retrieval.bandwidth,
                "penalty": penalty,
                **score_regression(y_calibration_validation, prediction),
                "source_anchor_rows": len(retrieval.indices),
                "validation_context_rows": len(retrieval.indices) + len(calibration_train),
                "seconds": time.perf_counter() - started,
            }
            candidates.append(record)
            retrievals[(retrieval.bandwidth, penalty)] = retrieval
            print(candidates[-1], flush=True)

    selection_metric = str(tl_config.get("selection_metric", "mse"))

    def selection_key(row: dict[str, Any]) -> tuple[float, float, str]:
        return _validation_selection_key(row, selection_metric)

    # The paper registers target-only fitting as its safe candidate. The
    # unified-pool baseline is useful for this experiment, but it is not part of the
    # TL-ANDI procedure and therefore must not replace the reported paper result.
    paper_candidates = [
        row for row in candidates if row["method"] != "unified_pool_stratified_context"
    ]
    paper_best = min(paper_candidates, key=selection_key)
    experiment_safe_best = min(candidates, key=selection_key)
    best_transfer = min(
        (row for row in candidates if row["method"] == "tl_andi"),
        key=selection_key,
    )

    def run_final(
        selected: dict[str, Any],
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, int, int, float]:
        started = time.perf_counter()
        if selected["method"] == "tl_andi":
            retrieval = retrievals[(float(selected["bandwidth"]), float(selected["penalty"]))]
            final_prediction = vanilla_transfer_predict(
                factory,
                "regression",
                X_source[retrieval.indices],
                retrieval.labels,
                X_calibration,
                y_calibration,
                X_query,
            )
            final_indices = retrieval.indices
            final_labels = retrieval.labels
            context_rows = len(retrieval.indices) + len(calibration)
            residual_rows = len(calibration)
        elif selected["method"] == "target_only_hela":
            final_prediction = tabpfn_predict(
                factory,
                X_calibration,
                y_calibration,
                X_query,
            )
            final_indices = np.empty(0, dtype=np.int64)
            final_labels = np.empty(0, dtype=float)
            context_rows = len(calibration)
            residual_rows = 0
        else:
            final_context_X, final_context_y = _mixed_context(
                tables.candidate_source,
                calibration,
                budget=budget,
                random_state=int(config["random_state"]),
            )
            final_prediction = tabpfn_predict(
                factory,
                final_context_X,
                final_context_y,
                X_query,
            )
            final_indices = np.empty(0, dtype=np.int64)
            final_labels = np.empty(0, dtype=float)
            context_rows = len(final_context_X)
            residual_rows = 0
        release_accelerator_memory()
        return (
            final_prediction,
            final_indices,
            final_labels,
            context_rows,
            residual_rows,
            time.perf_counter() - started,
        )

    def final_record(
        selected: dict[str, Any],
        output: tuple[np.ndarray, np.ndarray, np.ndarray, int, int, float],
    ) -> dict[str, Any]:
        final_prediction, final_indices, _, context_rows, residual_rows, elapsed = output
        record: dict[str, Any] = {
            **score_regression(y_query, final_prediction),
            "selected_method": selected["method"],
            "context_rows": context_rows,
            "context_budget": budget,
            "source_anchor_rows": len(final_indices),
            "hela_residual_rows": residual_rows,
            "hela_calibration_rows": len(calibration),
            "fit_predict_seconds": elapsed,
        }
        if selected["method"] == "tl_andi":
            record["bandwidth"] = float(selected["bandwidth"])
            record["penalty"] = float(selected["penalty"])
        return record

    paper_output = run_final(paper_best)
    safe_output = (
        paper_output if experiment_safe_best is paper_best else run_final(experiment_safe_best)
    )
    best_transfer_output = (
        paper_output
        if best_transfer is paper_best
        else safe_output
        if best_transfer is experiment_safe_best
        else run_final(best_transfer)
    )
    paper_prediction, paper_indices, paper_labels, _, _, _ = paper_output
    safe_prediction, safe_indices, safe_labels, _, _, _ = safe_output
    transfer_prediction, transfer_indices, transfer_labels, _, _, _ = best_transfer_output
    np.savez_compressed(
        Path(config["artifact_dir"]) / "tl_andi_predictions.npz",
        paper_prediction=paper_prediction,
        paper_selected_indices=paper_indices,
        paper_distilled_labels=paper_labels,
        experiment_safe_prediction=safe_prediction,
        experiment_safe_selected_indices=safe_indices,
        experiment_safe_distilled_labels=safe_labels,
        best_transfer_prediction=transfer_prediction,
        best_transfer_selected_indices=transfer_indices,
        best_transfer_distilled_labels=transfer_labels,
    )
    _write_json(
        Path(config["artifact_dir"]) / "tl_andi.json",
        {
            "status": "PASS",
            "method": "full_tl_andi_with_hela_calibration_TabPFN3",
            "context_budget": budget,
            "candidate_source_rows": len(X_source),
            "candidate_source_sheets": sorted(
                map(int, tables.candidate_source["source_sheet"].unique())
            ),
            "query_rows": len(X_query),
            "hela_calibration_rows": len(calibration),
            "target_and_query_domain": "HeLa",
            "validation": {
                "split": "grouped split within the labeled HeLa calibration set",
                "calibration_train_rows": len(calibration_train),
                "calibration_validation_rows": len(calibration_validation),
                "source_preparation_seconds": preparation_seconds,
                "selection_metric": selection_metric,
                "anchors_selected_for": "final held-out HeLa query features",
                "candidates": candidates,
                "paper_selected": paper_best,
                "experiment_safe_selected": experiment_safe_best,
                "best_transfer_candidate": best_transfer,
            },
            "final": final_record(paper_best, paper_output),
            "experiment_safe_final": final_record(
                experiment_safe_best,
                safe_output,
            ),
            "best_transfer_final": final_record(
                best_transfer,
                best_transfer_output,
            ),
            "query_representatives_for_selection": tl_config["query_representatives"],
            "zero_gain_anchor_filling": False,
            "query_labels_used_for_context_selection": False,
            "all_comparison_methods_share_candidate_pool": True,
            "sealed_test_opened": False,
        },
    )


def _summarize(config: dict[str, Any]) -> None:
    artifact_dir = Path(config["artifact_dir"])
    direct = _read_json(artifact_dir / "direct.json")
    policy = _read_json(artifact_dir / "policy.json")
    tl_andi = _read_json(artifact_dir / "tl_andi.json")
    comparison_rows = [
        {
            "method": "TabPFN3 + unified-pool stratified context",
            "scope": "unified_pool_comparison",
            **direct["results"]["tabpfn3_unified_pool_calibrated"],
        },
        {
            "method": "TabPFN3 + PolicyContext regression adaptation",
            "scope": "unified_pool_comparison",
            **policy["final"],
        },
        {
            "method": f"TabPFN3 + full TL-ANDI ({tl_andi['final']['selected_method']})",
            "scope": "unified_pool_comparison",
            **tl_andi["final"],
        },
        {
            "method": "TabPFN3 + HeLa labeled data only",
            "scope": "target_only_comparison",
            **direct["results"]["tabpfn3_hela_only"],
        },
    ]
    for name, values in direct["results"].items():
        if name in {
            "tabpfn3_unified_pool_calibrated",
            "tabpfn3_hela_only",
            "tabpfn3_original_zero_shot",
        }:
            continue
        comparison_rows.append(
            {
                "method": f"{name} + unified-pool stratified context",
                "scope": "unified_pool_comparison",
                **values,
            }
        )
    reference_rows = [
        {
            "method": "TabPFN3 + original 8,023-row context",
            "scope": "historical_reproduction_reference",
            **direct["results"]["tabpfn3_original_zero_shot"],
        }
    ]
    rows = [*comparison_rows, *reference_rows]
    direct_spearman = float(direct["results"]["tabpfn3_unified_pool_calibrated"]["spearman"])
    for row in rows:
        row["spearman_delta_vs_unified_tabpfn3"] = float(row["spearman"]) - direct_spearman
    report = {
        "status": "PASS",
        "experiment": "labeled HeLa calibration to grouped held-out HeLa query",
        "primary_metric": "spearman",
        "context_budget_for_tabpfn3_methods": int(config["context_budget"]),
        "candidate_pool_rows": int(policy["candidate_source_rows"]),
        "candidate_pool_sheets": policy["candidate_source_sheets"],
        "all_source_using_comparison_methods_share_candidate_pool": True,
        "hela_calibration_rows": int(direct["hela_calibration_rows"]),
        "query_rows_for_all_tabpfn3_methods": int(direct["query_rows"]),
        "tabpfn3_n_estimators": int(config["tabpfn_backend"]["kwargs"]["n_estimators"]),
        "gpu_policy": config["devices"],
        "comparison_methods": comparison_rows,
        "historical_references": reference_rows,
        "methods": rows,
        "policy_validation_selection": policy["validation"]["selected"],
        "tl_andi_paper_validation_selection": tl_andi["validation"]["paper_selected"],
        "tl_andi_experiment_safe_selection": tl_andi["validation"]["experiment_safe_selected"],
        "tl_andi_best_transfer_candidate_validation": tl_andi["validation"][
            "best_transfer_candidate"
        ],
        "tl_andi_experiment_safe_final": tl_andi["experiment_safe_final"],
        "sealed_test_opened": False,
    }
    report_dir = Path(config["report_dir"])
    report_dir.mkdir(parents=True, exist_ok=True)
    _write_json(report_dir / "result.json", report)
    lines = [
        "# Cross-cell context retrieval result",
        "",
        (
            "HeLa is split by target locus into a labeled 20% calibration partition and "
            "a held-out 80% query partition. Every method predicts the same held-out "
            "query with an 8,023-row maximum context budget. Every comparison method "
            "that uses source data draws only from the same balanced 20,000-row pool, "
            "which includes the original PE2max sheets and eleven additional allowed "
            "sheets. TL-ANDI counts source anchors plus HeLa residual-calibration rows "
            "against the budget. Held-out query labels are used only for final metrics. "
            "DLD1 was not opened."
        ),
        "",
        "| Scope | Method | Effective context | Spearman | Δ vs unified | MAE | MSE |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    scope_labels = {
        "unified_pool_comparison": "unified pool",
        "target_only_comparison": "target only",
        "historical_reproduction_reference": "historical reference",
    }
    for row in rows:
        lines.append(
            f"| {scope_labels[row['scope']]} | {row['method']} | "
            f"{int(row['context_rows']):,} | "
            f"{float(row['spearman']):.6f} | "
            f"{float(row['spearman_delta_vs_unified_tabpfn3']):+.6f} | "
            f"{float(row['mae']):.6f} | {float(row['mse']):.6f} |"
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
                "Full TL-ANDI selects hyperparameters by calibration-validation MSE, "
                "uses anchors chosen for the actual held-out HeLa query features, stops "
                "when anchor gain reaches zero, and compares against the paper's "
                "target-only safety candidate. The separately recorded experiment-level "
                "guard also allows the unified-pool stratified baseline, but cannot "
                "replace the reported TL-ANDI result."
            ),
            "",
            (
                "The experiment-level guard selected "
                f"`{tl_andi['experiment_safe_final']['selected_method']}` and reached "
                f"{float(tl_andi['experiment_safe_final']['spearman']):.6f} held-out "
                "Spearman. This is reported as a guard outcome rather than relabeled as "
                "TL-ANDI."
            ),
            "",
            (
                "Spearman rank correlation is the primary metric inherited from the "
                "original experiment. MAE and MSE are retained to expose absolute-scale "
                "errors. The original 8,023-row HEK293T+A549 result is retained only as "
                "a historical reproduction reference outside the unified-pool ranking."
            ),
        ]
    )
    (report_dir / "RESULT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


def _split_hela(
    frame: pd.DataFrame,
    config: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    calibration, query = _group_split(
        frame,
        train_fraction=float(config["hela_calibration_fraction"]),
        random_state=int(config["random_state"]),
    )
    if set(calibration["target_locus_id"]) & set(query["target_locus_id"]):
        raise RuntimeError("HeLa calibration and query target loci overlap")
    return calibration, query


def _split_calibration(
    calibration: pd.DataFrame,
    config: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    return _group_split(
        calibration,
        train_fraction=1.0 - float(config["calibration_validation_fraction"]),
        random_state=int(config["random_state"]) + 1,
    )


def _group_split(
    frame: pd.DataFrame,
    *,
    train_fraction: float,
    random_state: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    splitter = GroupShuffleSplit(
        n_splits=1,
        train_size=train_fraction,
        random_state=random_state,
    )
    train, held_out = next(splitter.split(frame, groups=frame["target_locus_id"].to_numpy()))
    return (
        frame.iloc[np.sort(train)].reset_index(drop=True),
        frame.iloc[np.sort(held_out)].reset_index(drop=True),
    )


def _mixed_context(
    base: pd.DataFrame,
    calibration: pd.DataFrame,
    *,
    budget: int,
    random_state: int,
) -> tuple[np.ndarray, np.ndarray]:
    base_budget = budget - len(calibration)
    if base_budget < 1:
        raise ValueError("HeLa calibration rows exhaust the context budget")
    selected = _stratified_indices(
        base,
        base_budget,
        random_state=random_state,
    )
    X_base, y_base = arrays(base.iloc[selected])
    X_calibration, y_calibration = arrays(calibration)
    return (
        np.vstack([X_calibration, X_base]),
        np.concatenate([y_calibration, y_base]),
    )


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
    selection_metric = str(config["tl_andi"].get("selection_metric", "mse"))
    if selection_metric not in {"mse", "spearman"}:
        raise ValueError("TL-ANDI selection_metric must be 'mse' or 'spearman'")
    config["tl_andi"]["selection_metric"] = selection_metric
    return config


def _finite_or_negative_infinity(value: float) -> float:
    return float(value) if math.isfinite(float(value)) else -math.inf


def _validation_selection_key(
    row: dict[str, Any],
    primary_metric: str,
) -> tuple[float, float, str]:
    """Return an ascending key while keeping the task a regression problem."""
    if primary_metric == "mse":
        return (
            float(row["mse"]),
            -_finite_or_negative_infinity(row["spearman"]),
            str(row["method"]),
        )
    if primary_metric == "spearman":
        return (
            -_finite_or_negative_infinity(row["spearman"]),
            float(row["mse"]),
            str(row["method"]),
        )
    raise ValueError(f"unsupported validation metric: {primary_metric}")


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
