"""PRIDICT2 five-fold inference using both published model families and heads."""

from __future__ import annotations

import argparse
import ast
import contextlib
import io
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from official_reference.common import (
    ROW_ID,
    SOURCE_ID,
    OfficialReferenceConfig,
    checkpoint_digest,
    join_raw,
    raw_mirror_path,
    run_recoverable_unit,
    unique_test_observations,
)
from pipeline.io import atomic_json, sha256_file

DIRECT_COLUMNS = (
    "wide_initial_target",
    "wide_mutated_target",
    "deepeditposition",
    "Correction_Type",
    "Correction_Length",
    "protospacerlocation_only_initial",
    "PBSlocation",
    "RT_initial_location",
    "RT_mutated_location",
    "RToverhangmatches",
    "RTToverhanglength",
    "RTTlength",
    "PBSlength",
    "RTmt",
    "RToverhangmt",
    "PBSmt",
    "protospacermt",
    "extensionmt",
    "original_base_mt",
    "edited_base_mt",
    "original_base_mt_nan",
    "edited_base_mt_nan",
)
NUMERIC_COLUMNS = (
    "deepeditposition",
    "Correction_Length",
    "RToverhangmatches",
    "RToverhanglength",
    "RTlength",
    "PBSlength",
    "RTmt",
    "RToverhangmt",
    "PBSmt",
    "protospacermt",
    "extensionmt",
    "original_base_mt",
    "edited_base_mt",
    "original_base_mt_nan",
    "edited_base_mt_nan",
)
HEADS = ("HEK", "K562")


def prepare_official_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Recreate the exact dataframe consumed by the public PRIEML predictor."""

    frame = raw.loc[:, DIRECT_COLUMNS].copy().rename(
        columns={"RTToverhanglength": "RToverhanglength", "RTTlength": "RTlength"}
    )
    frame.insert(0, "seq_id", np.arange(len(frame), dtype=np.int64))
    intermediate = raw["deepeditposition_intermediate_individual"]
    positions = []
    for value, position in zip(intermediate, raw["deepeditposition"]):
        if value is None:
            parsed = [int(position)]
        else:
            parsed_value = ast.literal_eval(str(value))
            parsed = [int(item) for item in parsed_value]
        positions.append(str(parsed))
    frame["deepeditposition_lst"] = positions
    for column in NUMERIC_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="raise")
    if frame.isna().any().any():
        missing = frame.columns[frame.isna().any()].tolist()
        raise ValueError(f"PRIDICT2 native inputs contain missing values: {missing}")
    return frame


def _load_prieml(repo: Path, device: torch.device) -> tuple[Any, Any]:
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    from pridict.pridictv2.predict_outcomedistrib import PRIEML_Model

    template = PRIEML_Model(device, wsize=20, normalize="max", fdtype=torch.float32)
    return PRIEML_Model, template


def _prediction_column(frame: pd.DataFrame) -> str:
    matches = [column for column in frame if column == "pred_averageedited"]
    if matches != ["pred_averageedited"]:
        raise ValueError(f"unexpected PRIDICT2 output columns: {frame.columns.tolist()}")
    return matches[0]


def predict_folds(
    config: OfficialReferenceConfig,
    raw: pd.DataFrame,
    *,
    output_root: Path,
    limit: int | None,
) -> list[Path]:
    spec = config.sources["pridict2"]
    repo = config.path(spec["repo"])
    paths = [output_root / "cache" / "pridict2" / f"fold_{fold}.parquet" for fold in spec["folds"]]
    if limit is None and all(path.is_file() for path in paths):
        expected_ids = raw["__source_record_id"].astype(str).tolist()
        reusable = True
        for path in paths:
            cached = pd.read_parquet(path)
            reusable &= cached["__source_record_id"].astype(str).tolist() == expected_ids
            reusable &= np.isfinite(cached[["prediction_HEK", "prediction_K562"]]).all().all()
        if reusable:
            return paths
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    _, template = _load_prieml(repo, device)
    prepared = prepare_official_frame(raw)
    with contextlib.redirect_stdout(io.StringIO()):
        dloader = template.prepare_data(
            prepared,
            None,
            cell_types=list(HEADS),
            y_ref=[],
            batch_size=int(config.runtime["pridict2_batch_size"]),
        )
    paths = []
    for fold in map(int, spec["folds"]):
        model_dirs = [repo / family / f"run_{fold}" for family in spec["model_families"]]
        checkpoints = [path for directory in model_dirs for path in directory.rglob("*.pkl")]
        output = output_root / "cache" / "pridict2" / f"fold_{fold}.parquet"
        signature = {
            "runner_sha256": sha256_file(__file__),
            "config_sha256": sha256_file(config.config_path),
            "fold": fold,
            "checkpoint_digest": checkpoint_digest(checkpoints),
            "source_ids": list(raw["__source_record_id"]),
        }

        def compute(fold: int = fold, model_dirs: list[Path] = model_dirs) -> pd.DataFrame:
            family_predictions: list[pd.DataFrame] = []
            for family_index, model_dir in enumerate(model_dirs):
                with contextlib.redirect_stdout(io.StringIO()):
                    models = template.build_retrieve_models(str(model_dir))
                    result = template.predict_from_dloader_using_loaded_models(
                        dloader,
                        models,
                        y_ref=["averageedited", "averageunedited", "averageindel"],
                    )
                column = _prediction_column(result)
                selected = result[["seq_id", "dataset_name", column]].rename(
                    columns={column: f"family_{family_index}"}
                )
                family_predictions.append(selected)
                del models, result
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            merged = family_predictions[0].merge(
                family_predictions[1],
                on=["seq_id", "dataset_name"],
                validate="one_to_one",
            )
            merged["prediction"] = merged[["family_0", "family_1"]].mean(axis=1)
            pivot = merged.pivot(index="seq_id", columns="dataset_name", values="prediction")
            pivot = pivot.reindex(index=np.arange(len(raw)), columns=list(HEADS))
            if pivot.isna().any().any():
                raise ValueError(f"PRIDICT2 fold {fold} did not return every row/head")
            return pd.DataFrame(
                {
                    "__source_record_id": raw["__source_record_id"].to_numpy(),
                    "fold": fold,
                    "prediction_HEK": pivot["HEK"].to_numpy(dtype=np.float32),
                    "prediction_K562": pivot["K562"].to_numpy(dtype=np.float32),
                }
            )

        if limit is None:
            run_recoverable_unit(config, f"pridict2/fold_{fold}", signature, output, compute)
        else:
            result = compute()
            output.parent.mkdir(parents=True, exist_ok=True)
            result.to_parquet(output, index=False)
        paths.append(output)
    return paths


def _wide_predictions(fold_paths: list[Path]) -> pd.DataFrame:
    frames = []
    for path in fold_paths:
        frame = pd.read_parquet(path)
        fold = int(frame["fold"].iloc[0])
        frames.append(
            frame.drop(columns="fold").rename(
                columns={
                    "prediction_HEK": f"prediction_HEK_{fold}",
                    "prediction_K562": f"prediction_K562_{fold}",
                }
            )
        )
    merged = frames[0]
    for frame in frames[1:]:
        merged = merged.merge(frame, on="__source_record_id", validate="one_to_one")
    return merged


def _verify_author_columns(raw: pd.DataFrame, direct: pd.DataFrame, folds: list[int]) -> dict[str, float]:
    joined = raw.merge(direct, on="__source_record_id", validate="one_to_one")
    errors: dict[str, float] = {}
    for head in HEADS:
        for fold in folds:
            expected = pd.to_numeric(
                joined[f"PRIDICT2_0_editing_Score_deep_{head}_{fold}"], errors="raise"
            ).to_numpy(dtype=np.float64) / 100.0
            actual = joined[f"prediction_{head}_{fold}"].to_numpy(dtype=np.float64)
            errors[f"{head}_fold_{fold}"] = float(np.max(np.abs(expected - actual)))
    if max(errors.values()) > 5e-5:
        raise ValueError(f"direct PRIDICT2 inference differs from author columns: {errors}")
    return errors


def _source_level_predictions(
    raw2: pd.DataFrame,
    raw7: pd.DataFrame,
    direct: pd.DataFrame,
    folds: list[int],
) -> pd.DataFrame:
    source2 = raw2[["__source_record_id", "testset_fold"]].merge(
        direct, on="__source_record_id", validate="one_to_one"
    )
    output_frames: list[pd.DataFrame] = []
    for head in HEADS:
        fold_columns = [f"prediction_{head}_{fold}" for fold in folds]
        ensemble = source2[fold_columns].mean(axis=1).to_numpy(dtype=np.float32)
        assigned = pd.to_numeric(source2["testset_fold"], errors="coerce")
        oof = ensemble.copy()
        for fold in folds:
            mask = assigned.eq(fold).to_numpy()
            oof[mask] = source2.loc[mask, f"prediction_{head}_{fold}"].to_numpy(dtype=np.float32)
        base = source2[["__source_record_id"]].copy()
        base["head"] = head
        oof_frame = base.copy()
        oof_frame["variant"] = "oof"
        oof_frame["prediction"] = oof
        oof_frame["prediction_mode"] = np.where(
            assigned.notna(), "direct_official_out_of_fold", "direct_official_five_fold_ensemble"
        )
        ensemble_frame = base.copy()
        ensemble_frame["variant"] = "ensemble"
        ensemble_frame["prediction"] = ensemble
        ensemble_frame["prediction_mode"] = "direct_official_five_fold_ensemble"
        output_frames.extend([oof_frame, ensemble_frame])

        column = f"PRIDICT2_0_editing_Score_deep_{head}"
        external = raw7[["__source_record_id", column]].copy()
        external["head"] = head
        external["prediction"] = pd.to_numeric(external[column], errors="raise") / 100.0
        external["prediction_mode"] = "author_precomputed_five_fold_ensemble"
        for variant in ("oof", "ensemble"):
            external_variant = external.drop(columns=column).copy()
            external_variant["variant"] = variant
            output_frames.append(external_variant)
    return pd.concat(output_frames, ignore_index=True)


def run(config: OfficialReferenceConfig, *, limit: int | None = None) -> Path:
    spec = config.sources["pridict2"]
    observations = unique_test_observations(config, limit=limit)
    observations["source_sheet"] = observations["source_sheet"].astype(str)
    selected2 = observations.loc[observations["source_sheet"].eq("2")].copy()
    selected7 = observations.loc[observations["source_sheet"].eq("7")].copy()
    raw2_all = pd.read_parquet(raw_mirror_path(config, spec["raw_sheet_2"]))
    raw7_all = pd.read_parquet(raw_mirror_path(config, spec["raw_sheet_7"]))
    ids2 = set(selected2[SOURCE_ID])
    ids7 = set(selected7[SOURCE_ID])
    raw2 = raw2_all.loc[raw2_all["__source_record_id"].isin(ids2)].reset_index(drop=True)
    raw7 = raw7_all.loc[raw7_all["__source_record_id"].isin(ids7)].reset_index(drop=True)
    if len(raw2) != len(ids2) or len(raw7) != len(ids7):
        raise KeyError("PRIDICT2 raw mirror does not cover every selected source record")
    output_root = config.output_root if limit is None else config.output_root.parent / "official_reference_smoke"
    fold_paths = predict_folds(config, raw2, output_root=output_root, limit=limit)
    direct = _wide_predictions(fold_paths)
    folds = list(map(int, spec["folds"]))
    verification = _verify_author_columns(raw2, direct, folds)
    atomic_json(
        output_root / "provenance" / "pridict2_reproduction.json",
        {"maximum_absolute_error_fraction": verification, "rows": len(raw2)},
    )
    source_predictions = _source_level_predictions(raw2, raw7, direct, folds)
    observations_by_sheet = pd.concat([selected2, selected7], ignore_index=True)
    joined = observations_by_sheet.merge(
        source_predictions,
        left_on=SOURCE_ID,
        right_on="__source_record_id",
        how="left",
        validate="many_to_many",
    )
    joined["model"] = (
        "pridict2_official_" + joined["head"].str.lower() + "_" + joined["variant"]
    )
    joined["evaluation_tier"] = np.where(
        joined["variant"].eq("oof"),
        "author_fold_out_of_fold_where_available",
        "five_fold_ensemble_possible_training_overlap",
    )
    expected_by_cell = observations_by_sheet.groupby("cell_line")[ROW_ID].nunique().to_dict()
    coverage_records = []
    complete_pairs = set()
    for (model, cell), group in joined.groupby(["model", "cell_line"], sort=True):
        covered = int(group.loc[group["prediction"].notna(), ROW_ID].nunique())
        expected = int(expected_by_cell[cell])
        complete = covered == expected
        coverage_records.append(
            {"model": model, "cell": cell, "covered": covered, "expected": expected, "complete": complete}
        )
        if complete:
            complete_pairs.add((model, cell))
    joined = joined.loc[
        [(model, cell) in complete_pairs for model, cell in zip(joined["model"], joined["cell_line"])]
    ].copy()
    joined = joined.loc[joined["prediction"].notna()]
    atomic_json(output_root / "provenance" / "pridict2_coverage.json", coverage_records)
    output = joined[
        [
            ROW_ID,
            SOURCE_ID,
            "cell_line",
            "source_sheet",
            "model",
            "prediction",
            "prediction_mode",
            "evaluation_tier",
        ]
    ].copy()
    if output.duplicated(["model", ROW_ID]).any():
        raise ValueError("PRIDICT2 observation-level predictions are duplicated")
    path = output_root / "cache" / "pridict2" / "predictions.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    output.to_parquet(path, index=False)
    return path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    print(run(OfficialReferenceConfig.load(args.config), limit=args.limit))


if __name__ == "__main__":
    main()
