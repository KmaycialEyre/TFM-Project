"""Run per-checkpoint decontamination and paired PolicyContext comparisons."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
from pathlib import Path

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
from official_reference.contamination import (
    deepprime_input_digest,
    deepprime_matched_clean_mask,
    oped_observation_input_digest,
    oped_training_input_digest,
    paired_metrics,
    pridict_clinvar_conservative_digest,
    pridict_design_digest,
    pridict_diverse_conservative_digest,
    pridict_library1_design_digest,
)
from official_reference.deepprime import (
    OfficialDeepPrimeNetwork,
    encode_sequences,
    normalized_features,
)
from official_reference.pridict2 import (
    HEADS,
    _load_prieml,
    _prediction_column,
    prepare_official_frame,
)
from pipeline.io import atomic_json, atomic_parquet, sha256_file


def _checkpoint_order(path: Path) -> tuple[str, int]:
    suffix = path.stem.rsplit("_", 1)[-1]
    return path.stem.rsplit("_", 1)[0], int(suffix)


def _predict_deepprime_individual(
    frame: pd.DataFrame,
    checkpoints: list[Path],
    weights_root: Path,
    *,
    device: torch.device,
    batch_size: int,
) -> dict[str, np.ndarray]:
    sequence = torch.from_numpy(encode_sequences(frame))
    features = torch.from_numpy(normalized_features(frame, weights_root))
    predictions: dict[str, np.ndarray] = {}
    for checkpoint in checkpoints:
        model = OfficialDeepPrimeNetwork().to(device)
        state = torch.load(checkpoint, map_location=device, weights_only=True)
        model.load_state_dict(state, strict=True)
        model.eval()
        parts: list[np.ndarray] = []
        with torch.inference_mode():
            for start in range(0, len(frame), batch_size):
                end = min(start + batch_size, len(frame))
                raw = model(sequence[start:end].to(device), features[start:end].to(device))
                parts.append(torch.expm1(raw).squeeze(1).cpu().numpy())
        prediction = np.concatenate(parts).astype(np.float64) / 100.0
        if not np.isfinite(prediction).all():
            raise ValueError(f"DeepPrime produced non-finite values: {checkpoint}")
        predictions[checkpoint.name] = prediction.astype(np.float32)
        del model, state
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    return predictions


def run_deepprime(config: OfficialReferenceConfig) -> tuple[pd.DataFrame, dict[str, object]]:
    spec = config.sources["deepprime"]
    observations = unique_test_observations(config)
    observations["source_sheet"] = observations["source_sheet"].astype(str)
    weights_root = config.path(spec["weights_root"])
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    batch_size = int(config.runtime["deepprime_batch_size"])

    base_raw = pd.read_parquet(raw_mirror_path(config, spec["base_raw_sheet_file"]))
    base_training_digest = set(
        deepprime_input_digest(base_raw.loc[~base_raw["Fold"].astype(str).eq("Test")])
    )
    outputs: list[pd.DataFrame] = []
    audit: dict[str, object] = {
        "base_training_rows": int((~base_raw["Fold"].astype(str).eq("Test")).sum()),
        "matched_sheets": {},
    }
    variants = {
        "base": {str(sheet): spec["base_model_dir"] for sheet in spec["raw_sheet_files"]},
        "matched": {str(sheet): directory for sheet, directory in spec["matched_model_dirs"].items()},
    }
    for variant, sheet_models in variants.items():
        for sheet, directory_name in sheet_models.items():
            selected = observations.loc[observations["source_sheet"].eq(sheet)].copy()
            if selected.empty:
                continue
            raw = pd.read_parquet(raw_mirror_path(config, spec["raw_sheet_files"][sheet]))
            raw_digest = deepprime_input_digest(raw)
            if variant == "base":
                clean_by_source = pd.DataFrame(
                    {
                        "__source_record_id": raw["__source_record_id"],
                        "strictly_clean": ~raw_digest.isin(base_training_digest),
                    }
                )
                reason = "external_condition_no_exact_base_training_input"
            else:
                clean_mask = deepprime_matched_clean_mask(raw)
                clean_by_source = pd.DataFrame(
                    {
                        "__source_record_id": raw["__source_record_id"],
                        "strictly_clean": clean_mask,
                    }
                )
                held_out = raw["Fold"].astype(str).eq("Test")
                audit["matched_sheets"][sheet] = {
                    "author_test_rows": int(held_out.sum()),
                    "exact_input_duplicates_in_training": int((held_out & ~clean_mask).sum()),
                    "strict_clean_rows": int(clean_mask.sum()),
                    "base_pretraining_overlaps_in_strict_rows": int(
                        raw_digest.loc[clean_mask].isin(base_training_digest).sum()
                    ),
                }
                clean_by_source.loc[
                    raw_digest.isin(base_training_digest), "strictly_clean"
                ] = False
                reason = "author_test_no_exact_finetune_or_base_training_input"

            merged = join_raw(selected, raw).merge(
                clean_by_source,
                on="__source_record_id",
                validate="many_to_one",
            )
            model_dir = weights_root / directory_name
            checkpoints = sorted(model_dir.glob("*.pt"), key=_checkpoint_order)
            output = (
                config.output_root
                / "contamination_audit"
                / "cache"
                / "deepprime"
                / variant
                / f"sheet_{sheet}.parquet"
            )
            signature = {
                "runner_sha256": sha256_file(__file__),
                "variant": variant,
                "sheet": sheet,
                "checkpoints": checkpoint_digest(checkpoints),
                "observation_ids": merged[ROW_ID].tolist(),
            }

            def compute(
                merged: pd.DataFrame = merged,
                checkpoints: list[Path] = checkpoints,
                sheet: str = sheet,
                variant: str = variant,
                reason: str = reason,
            ) -> pd.DataFrame:
                by_checkpoint = _predict_deepprime_individual(
                    merged,
                    checkpoints,
                    weights_root,
                    device=device,
                    batch_size=batch_size,
                )
                frames = []
                for filename, prediction in by_checkpoint.items():
                    checkpoint_id = (
                        f"deepprime_{variant}/sheet_{sheet}/{filename}"
                        if variant == "matched"
                        else f"deepprime_base/{filename}"
                    )
                    frames.append(
                        pd.DataFrame(
                            {
                                ROW_ID: merged[ROW_ID].to_numpy(),
                                SOURCE_ID: merged[SOURCE_ID].to_numpy(),
                                "cell_line": merged["cell_line"].to_numpy(),
                                "source_sheet": sheet,
                                "reference": f"deepprime_{variant}",
                                "checkpoint_id": checkpoint_id,
                                "prediction": prediction,
                                "strictly_clean": merged["strictly_clean"].to_numpy(dtype=bool),
                                "clean_reason": reason,
                            }
                        )
                    )
                return pd.concat(frames, ignore_index=True)

            outputs.append(
                run_recoverable_unit(
                    config,
                    f"contamination_audit/deepprime/{variant}/sheet_{sheet}",
                    signature,
                    output,
                    compute,
                )
            )
    combined = pd.concat(outputs, ignore_index=True)
    return combined, audit


def _predict_pridict_individual(
    config: OfficialReferenceConfig,
    raw: pd.DataFrame,
    *,
    device: torch.device,
) -> pd.DataFrame:
    spec = config.sources["pridict2"]
    repo = config.path(spec["repo"])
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
    frames: list[pd.DataFrame] = []
    for family_name, family_dir in zip(spec["model_family_names"], spec["model_families"]):
        for fold in map(int, spec["folds"]):
            model_dir = repo / family_dir / f"run_{fold}"
            with contextlib.redirect_stdout(io.StringIO()):
                models = template.build_retrieve_models(str(model_dir))
                result = template.predict_from_dloader_using_loaded_models(
                    dloader,
                    models,
                    y_ref=["averageedited", "averageunedited", "averageindel"],
                )
            column = _prediction_column(result)
            pivot = result.pivot(index="seq_id", columns="dataset_name", values=column).reindex(
                index=np.arange(len(raw)), columns=list(HEADS)
            )
            if pivot.isna().any().any():
                raise ValueError(f"PRIDICT2 {family_name}/run_{fold} has incomplete output")
            for head in HEADS:
                frames.append(
                    pd.DataFrame(
                        {
                            "__source_record_id": raw["__source_record_id"].to_numpy(),
                            "family": family_name,
                            "fold": fold,
                            "head": head,
                            "prediction": pivot[head].to_numpy(dtype=np.float32),
                        }
                    )
                )
            del models, result
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
    return pd.concat(frames, ignore_index=True)


def run_pridict2(config: OfficialReferenceConfig) -> tuple[pd.DataFrame, dict[str, object]]:
    spec = config.sources["pridict2"]
    observations = unique_test_observations(config)
    observations["source_sheet"] = observations["source_sheet"].astype(str)
    selected = observations.loc[observations["source_sheet"].eq("2")].copy()
    raw_all = pd.read_parquet(raw_mirror_path(config, spec["raw_sheet_2"]))
    ids = set(selected[SOURCE_ID])
    raw = raw_all.loc[raw_all["__source_record_id"].isin(ids)].reset_index(drop=True)
    if len(raw) != len(ids):
        raise KeyError("PRIDICT2 raw sheet does not cover every selected source record")

    library1_path = config.path(spec["pretraining_library1"])
    library1_sha256 = sha256_file(library1_path)
    if library1_sha256 != spec["pretraining_library1_sha256"]:
        raise ValueError("PRIDICT Library 1 SHA-256 does not match the frozen config")
    library1 = pd.read_csv(
        library1_path,
        usecols=[
            "wide_initial_target",
            "protospacerlocation_only_initial",
            "PBS_seq",
            "RT_seq",
        ],
    )
    library1_digest = set(pridict_library1_design_digest(library1))
    diverse_design = pridict_design_digest(raw_all)
    library1_overlap = diverse_design.isin(library1_digest)

    clinvar = pd.read_parquet(raw_mirror_path(config, spec["pretraining_clinvar_raw"]))
    clinvar_digest = set(pridict_clinvar_conservative_digest(clinvar))
    diverse_clinvar = pridict_diverse_conservative_digest(raw_all)
    clinvar_overlap = diverse_clinvar.isin(clinvar_digest)

    output = (
        config.output_root
        / "contamination_audit"
        / "cache"
        / "pridict2"
        / "individual_predictions.parquet"
    )
    repo = config.path(spec["repo"])
    checkpoint_files = [
        path
        for family in spec["model_families"]
        for fold in spec["folds"]
        for path in (repo / family / f"run_{fold}").rglob("*.pkl")
    ]
    signature = {
        "runner_sha256": sha256_file(__file__),
        "checkpoints": checkpoint_digest(checkpoint_files),
        "source_ids": raw["__source_record_id"].tolist(),
    }
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")

    def compute() -> pd.DataFrame:
        return _predict_pridict_individual(config, raw, device=device)

    source_predictions = run_recoverable_unit(
        config,
        "contamination_audit/pridict2/individual_predictions",
        signature,
        output,
        compute,
    )

    clean_records: list[pd.DataFrame] = []
    fold_values = raw_all["testset_fold"].astype("string")
    selected_index = raw_all["__source_record_id"].isin(ids)
    for family_name in spec["model_family_names"]:
        for fold in map(int, spec["folds"]):
            assigned = fold_values.eq(str(fold)).fillna(False)
            other_fold_designs = set(diverse_design.loc[fold_values.notna() & ~assigned])
            clean = assigned & ~diverse_design.isin(other_fold_designs) & ~library1_overlap
            if family_name == "model_b_library1_clinvar":
                clean &= ~clinvar_overlap
            chosen = raw_all.loc[selected_index, ["__source_record_id"]].copy()
            chosen["family"] = family_name
            chosen["fold"] = fold
            chosen["strictly_clean"] = clean.loc[selected_index].to_numpy(dtype=bool)
            clean_records.append(chosen)
    clean_map = pd.concat(clean_records, ignore_index=True)
    source_predictions = source_predictions.merge(
        clean_map,
        on=["__source_record_id", "family", "fold"],
        validate="many_to_one",
    )

    author_errors: dict[str, float] = {}
    for fold in map(int, spec["folds"]):
        current = source_predictions.loc[source_predictions["fold"].eq(fold)]
        for head in HEADS:
            mean_prediction = (
                current.loc[current["head"].eq(head)]
                .groupby("__source_record_id")["prediction"]
                .mean()
            )
            expected = (
                raw.set_index("__source_record_id")[f"PRIDICT2_0_editing_Score_deep_{head}_{fold}"]
                .astype(float)
                / 100.0
            )
            author_errors[f"{head}_fold_{fold}"] = float(
                np.max(np.abs(mean_prediction.reindex(expected.index).to_numpy() - expected.to_numpy()))
            )
    if max(author_errors.values()) > 5e-5:
        raise ValueError(f"individual PRIDICT2 predictions do not reproduce author columns: {author_errors}")

    joined = selected.merge(
        source_predictions,
        left_on=SOURCE_ID,
        right_on="__source_record_id",
        validate="many_to_many",
    )
    joined["reference"] = "pridict2_" + joined["family"] + "_" + joined["head"].str.lower()
    joined["checkpoint_id"] = (
        joined["reference"] + "/run_" + joined["fold"].astype(str)
    )
    joined["clean_reason"] = "author_out_of_fold_no_exact_design_or_pretraining_overlap"
    result = joined[
        [
            ROW_ID,
            SOURCE_ID,
            "cell_line",
            "source_sheet",
            "reference",
            "checkpoint_id",
            "prediction",
            "strictly_clean",
            "clean_reason",
        ]
    ].copy()
    audit = {
        "library_diverse_rows": len(raw_all),
        "rows_with_author_fold": int(fold_values.notna().sum()),
        "library1_pretraining_rows": len(library1),
        "library1_sha256": library1_sha256,
        "exact_library1_design_overlaps": int(library1_overlap.sum()),
        "clinvar_pretraining_rows": len(clinvar),
        "conservative_clinvar_candidate_overlaps": int(clinvar_overlap.sum()),
        "author_reproduction_max_absolute_error": max(author_errors.values()),
        "author_reproduction_by_head_fold": author_errors,
    }
    return result, audit


def run_oped(config: OfficialReferenceConfig) -> tuple[pd.DataFrame, dict[str, object]]:
    spec = config.sources["oped"]
    training_frames: list[pd.DataFrame] = []
    source_counts: dict[str, int] = {}
    accepted = {"ht-training", "type-training", "position-training"}
    for key in ("training_lib1", "training_lib2"):
        path = config.path(spec[key])
        actual_sha256 = sha256_file(path)
        expected_sha256 = spec[f"{key}_sha256"]
        if actual_sha256 != expected_sha256:
            raise ValueError(f"OPED training source {key} SHA-256 does not match the frozen config")
        frame = pd.read_csv(path)
        dataset_column = frame.columns[0]
        selected = frame.loc[frame[dataset_column].astype(str).str.lower().isin(accepted)].copy()
        source_counts[key] = len(selected)
        training_frames.append(selected)
    training_digest = set(
        pd.concat(
            [oped_training_input_digest(frame) for frame in training_frames],
            ignore_index=True,
        )
    )

    columns = [ROW_ID, SOURCE_ID, "source_sheet", "cell_line", "oriented_74nt_window", "pbs", "rtt"]
    observations = unique_test_observations(config)
    sequences = pd.read_parquet(config.path(config.data["wide_table"]), columns=columns)
    observations = observations.drop(columns=[column for column in columns[4:] if column in observations])
    observations = observations.merge(
        sequences,
        on=[ROW_ID, SOURCE_ID, "source_sheet", "cell_line"],
        validate="one_to_one",
    )
    digest = oped_observation_input_digest(observations)
    observations["strictly_clean"] = ~digest.isin(training_digest)
    cached = pd.read_parquet(config.output_root / "cache" / "oped" / "predictions.parquet")
    result = cached.merge(
        observations[[ROW_ID, "strictly_clean"]],
        on=ROW_ID,
        validate="one_to_one",
    )
    result["reference"] = "oped_official"
    result["checkpoint_id"] = "oped_official/" + str(spec["checkpoint_sha256"])[:12]
    result["clean_reason"] = "no_exact_target_pbs_rtt_overlap_with_public_training_corpus"
    audit = {
        "training_source_rows": source_counts,
        "training_source_sha256": {
            key: str(spec[f"{key}_sha256"])
            for key in ("training_lib1", "training_lib2")
        },
        "training_unique_exact_inputs": len(training_digest),
        "evaluated_unique_observations": len(observations),
        "exact_training_input_overlaps": int((~observations["strictly_clean"]).sum()),
    }
    return result[
        [
            ROW_ID,
            SOURCE_ID,
            "cell_line",
            "source_sheet",
            "reference",
            "checkpoint_id",
            "prediction",
            "strictly_clean",
            "clean_reason",
        ]
    ], audit


def run(config: OfficialReferenceConfig) -> dict[str, Path]:
    deepprime, deepprime_audit = run_deepprime(config)
    pridict2, pridict2_audit = run_pridict2(config)
    oped, oped_audit = run_oped(config)
    predictions = pd.concat([deepprime, pridict2, oped], ignore_index=True)
    output_root = config.output_root / "contamination_audit"
    prediction_path = output_root / "predictions.parquet"
    atomic_parquet(predictions, prediction_path)

    per_run, per_cell, per_weight = paired_metrics(config, predictions)
    per_run_path = output_root / "pairwise_per_run.parquet"
    per_cell_path = output_root / "pairwise_per_cell.csv"
    per_weight_path = output_root / "pairwise_per_weight.csv"
    atomic_parquet(per_run, per_run_path)
    per_cell.to_csv(per_cell_path, index=False)
    per_weight.to_csv(per_weight_path, index=False)

    coverage = (
        predictions.groupby("reference", as_index=False)
        .agg(
            checkpoints=("checkpoint_id", "nunique"),
            prediction_rows=(ROW_ID, "size"),
            unique_observations=(ROW_ID, "nunique"),
            strictly_clean_prediction_rows=("strictly_clean", "sum"),
        )
        .to_dict(orient="records")
    )
    summary = {
        "definition": (
            "strictly clean means the checkpoint's documented held-out/external row and no exact "
            "model-input identity in any published training corpus available to that checkpoint"
        ),
        "deepprime": deepprime_audit,
        "pridict2": pridict2_audit,
        "oped": oped_audit,
        "coverage": coverage,
        "comparison_rows": {
            "per_run": len(per_run),
            "per_cell": len(per_cell),
            "per_weight": len(per_weight),
        },
    }
    summary_path = output_root / "audit_summary.json"
    atomic_json(summary_path, summary)
    return {
        "predictions": prediction_path,
        "per_run": per_run_path,
        "per_cell": per_cell_path,
        "per_weight": per_weight_path,
        "summary": summary_path,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    paths = run(OfficialReferenceConfig.load(args.config))
    print(json.dumps({key: str(value) for key, value in paths.items()}, indent=2))


if __name__ == "__main__":
    main()
