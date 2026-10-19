"""Shared configuration, data joins, provenance, recovery, and summaries."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import json
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from pipeline.io import atomic_json, atomic_parquet, sha256_file, stable_hash
from pipeline.metrics import regression_metrics
from pipeline.state import UnitLock, UnitState

ROW_ID = "observation_id"
SOURCE_ID = "source_record_id"
LABEL = "editing_efficiency_fraction"


@dataclass(frozen=True)
class OfficialReferenceConfig:
    """Path-resolved configuration kept separate from the main experiment."""

    root: Path
    values: dict[str, Any]
    config_path: Path

    @classmethod
    def load(cls, path: str | Path | None = None) -> OfficialReferenceConfig:
        selected = (
            Path(path).resolve()
            if path is not None
            else (REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation') / 'configs/official_weights.yaml'
        )
        with selected.open("r", encoding="utf-8") as handle:
            values = yaml.safe_load(handle)
        if not isinstance(values, dict):
            raise TypeError(f"official reference config must be a mapping: {selected}")
        root_value = Path(str(values["repo_root"]))
        root = root_value.resolve() if root_value.is_absolute() else (selected.parent / root_value).resolve()
        config = cls(root=root, values=values, config_path=selected)
        config.validate()
        return config

    def path(self, value: str | Path) -> Path:
        selected = Path(value)
        return selected if selected.is_absolute() else (self.root / selected).resolve()

    @property
    def data(self) -> dict[str, Any]:
        return self.values["data"]

    @property
    def runtime(self) -> dict[str, Any]:
        return self.values["runtime"]

    @property
    def sources(self) -> dict[str, Any]:
        return self.values["sources"]

    @property
    def output_root(self) -> Path:
        return self.path(self.runtime["output_root"])

    def validate(self) -> None:
        if not self.root.is_dir():
            raise FileNotFoundError(f"repository root does not exist: {self.root}")
        for key in ("wide_table", "raw_mirror", "split_root"):
            if not self.path(self.data[key]).exists():
                raise FileNotFoundError(f"configured data path does not exist: {key}")
        physical = {
            int(self.runtime["deepprime_physical_gpu"]),
            int(self.runtime["pridict2_physical_gpu"]),
            int(self.runtime["oped_physical_gpu"]),
            int(self.runtime["contamination_audit_physical_gpu"]),
        }
        if not physical <= {4, 5}:
            raise ValueError(f"official references may use only physical GPUs 4 and 5, found {physical}")


def load_test_manifest(config: OfficialReferenceConfig) -> pd.DataFrame:
    """Return the exact formal test rows for every target cell and seed."""

    columns = [ROW_ID, SOURCE_ID, "source_sheet", "cell_line", LABEL]
    wide = pd.read_parquet(config.path(config.data["wide_table"]), columns=columns)
    if wide[ROW_ID].duplicated().any():
        raise ValueError("unified table has duplicate observation IDs")
    indexed = wide.set_index(ROW_ID, drop=False)
    split_root = config.path(config.data["split_root"])
    frames: list[pd.DataFrame] = []
    for cell in map(str, config.data["target_cells"]):
        for seed in map(int, config.data["split_seeds"]):
            split_path = split_root / cell / f"seed_{seed}.parquet"
            split = pd.read_parquet(split_path)
            selected = split.loc[split["role"].eq("test")].sort_values("selection_order")
            missing = pd.Index(selected[ROW_ID]).difference(indexed.index)
            if len(missing):
                raise KeyError(f"{split_path} references {len(missing)} missing observations")
            frame = indexed.loc[selected[ROW_ID]].copy().reset_index(drop=True)
            if not frame["cell_line"].eq(cell).all():
                raise ValueError(f"split cell mismatch in {split_path}")
            frame["cell"] = cell
            frame["seed"] = seed
            frame["selection_order"] = selected["selection_order"].to_numpy()
            frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def unique_test_observations(config: OfficialReferenceConfig, *, limit: int | None = None) -> pd.DataFrame:
    manifest = load_test_manifest(config)
    unique = manifest.drop_duplicates(ROW_ID).sort_values(["cell_line", "source_sheet", ROW_ID])
    if limit is not None:
        unique = unique.groupby("cell_line", group_keys=False).head(int(limit))
    return unique.reset_index(drop=True)


def raw_mirror_path(config: OfficialReferenceConfig, filename: str) -> Path:
    return config.path(config.data["raw_mirror"]) / filename


def join_raw(observations: pd.DataFrame, raw: pd.DataFrame) -> pd.DataFrame:
    """Join canonical observations to an author supplement without positional assumptions."""

    if raw["__source_record_id"].duplicated().any():
        raise ValueError("raw mirror source IDs must be unique before joining")
    merged = observations.merge(
        raw,
        how="left",
        left_on=SOURCE_ID,
        right_on="__source_record_id",
        validate="many_to_one",
    )
    if merged["__source_record_id"].isna().any():
        raise KeyError(f"raw mirror is missing {int(merged['__source_record_id'].isna().sum())} rows")
    return merged


def checkpoint_digest(paths: list[Path]) -> str:
    records = []
    for path in sorted(paths):
        records.append({"name": str(path), "size": path.stat().st_size, "sha256": sha256_file(path)})
    return stable_hash(records)


def run_recoverable_unit(
    config: OfficialReferenceConfig,
    unit_id: str,
    signature_payload: dict[str, Any],
    output: Path,
    function: Callable[[], pd.DataFrame],
) -> pd.DataFrame:
    signature = stable_hash(signature_payload)
    state = UnitState(config.output_root, f"official_reference/{unit_id}")
    try:
        with UnitLock(state.lock_path):
            if state.is_complete(signature, [output]):
                return pd.read_parquet(output)
            state.start(signature, metadata=signature_payload)
            try:
                frame = function()
                atomic_parquet(frame, output)
                state.complete(outputs={"prediction": str(output)}, metrics={"rows": len(frame)})
                return frame
            except BaseException as error:
                state.fail(error)
                raise
    except BlockingIOError as error:
        raise RuntimeError(f"official reference unit is already running: {unit_id}") from error


def git_source_record(config: OfficialReferenceConfig, name: str) -> dict[str, Any]:
    spec = config.sources[name]
    repo = config.path(spec["repo"])
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    remote = subprocess.check_output(["git", "remote", "get-url", "origin"], cwd=repo, text=True).strip()
    status = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=no"], cwd=repo, text=True
    ).strip()
    expected = str(spec["expected_commit"])
    if commit != expected:
        raise ValueError(f"{name} commit changed: expected {expected}, found {commit}")
    if status:
        raise ValueError(f"{name} official checkout has tracked local modifications")
    return {
        "canonical_url": spec["canonical_url"],
        "configured_repo": str(repo),
        "download_remote": remote,
        "commit": commit,
        "clean": True,
    }


def verify_sources(config: OfficialReferenceConfig) -> dict[str, Any]:
    records = {name: git_source_record(config, name) for name in ("deepprime", "pridict2", "oped")}
    pridict_spec = config.sources["pridict2"]
    supplement_repo = config.path(pridict_spec["supplement_repo"])
    supplement_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=supplement_repo, text=True
    ).strip()
    if supplement_commit != pridict_spec["supplement_expected_commit"]:
        raise ValueError(
            "PRIDICT supplement commit changed: "
            f"expected {pridict_spec['supplement_expected_commit']}, found {supplement_commit}"
        )
    library1 = config.path(pridict_spec["pretraining_library1"])
    library1_sha256 = sha256_file(library1)
    if library1_sha256 != pridict_spec["pretraining_library1_sha256"]:
        raise ValueError("PRIDICT Library 1 SHA-256 does not match the frozen config")
    records["pridict_supplement"] = {
        "configured_repo": str(supplement_repo),
        "commit": supplement_commit,
        "library1_sha256": library1_sha256,
    }

    oped_spec = config.sources["oped"]
    training_repo = config.path(oped_spec["training_source_repo"])
    training_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=training_repo, text=True
    ).strip()
    if training_commit != oped_spec["training_source_expected_commit"]:
        raise ValueError(
            "OPED training-source commit changed: "
            f"expected {oped_spec['training_source_expected_commit']}, found {training_commit}"
        )
    training_hashes = {}
    for key in ("training_lib1", "training_lib2"):
        actual = sha256_file(config.path(oped_spec[key]))
        if actual != oped_spec[f"{key}_sha256"]:
            raise ValueError(f"OPED training source {key} SHA-256 does not match the frozen config")
        training_hashes[key] = actual
    records["oped_training_source"] = {
        "configured_repo": str(training_repo),
        "commit": training_commit,
        "files": training_hashes,
    }
    deepprime_root = config.path(config.sources["deepprime"]["weights_root"])
    deepprime_files = sorted(deepprime_root.rglob("*.pt"))
    pridict_repo = config.path(config.sources["pridict2"]["repo"])
    pridict_files = sorted((pridict_repo / "trained_models").rglob("*.pkl"))
    oped_checkpoint = config.path(config.sources["oped"]["checkpoint"])
    oped_sha = sha256_file(oped_checkpoint)
    if oped_sha != config.sources["oped"]["checkpoint_sha256"]:
        raise ValueError("OPED checkpoint SHA-256 does not match the frozen config")
    if len(deepprime_files) < 100 or len(pridict_files) < 100:
        raise FileNotFoundError("an official checkpoint bundle appears incomplete")
    records["deepprime"]["checkpoint_count"] = len(deepprime_files)
    records["deepprime"]["checkpoint_bytes"] = sum(path.stat().st_size for path in deepprime_files)
    records["pridict2"]["checkpoint_count"] = len(pridict_files)
    records["pridict2"]["checkpoint_bytes"] = sum(path.stat().st_size for path in pridict_files)
    records["oped"]["checkpoint_count"] = 1
    records["oped"]["checkpoint_bytes"] = oped_checkpoint.stat().st_size
    records["oped"]["checkpoint_sha256"] = oped_sha
    result = {
        "config_sha256": sha256_file(config.config_path),
        "download_policy": {
        "proxy": "disabled during fetch",
        "mirror": "ghfast GitHub mirror recorded in each download_remote",
        },
        "sources": records,
    }
    atomic_json(config.output_root / 'provenance/verification.json', result)
    return result


def summarize_predictions(config: OfficialReferenceConfig, prediction_files: list[Path]) -> dict[str, Path]:
    predictions = pd.concat([pd.read_parquet(path) for path in prediction_files], ignore_index=True)
    if predictions.duplicated(["model", ROW_ID]).any():
        raise ValueError("official prediction caches contain duplicate model/observation pairs")
    manifest = load_test_manifest(config)
    rows: list[dict[str, Any]] = []
    for model, model_predictions in predictions.groupby("model", sort=True):
        supported_cells = sorted(model_predictions["cell_line"].unique())
        for cell in supported_cells:
            cell_predictions = model_predictions.loc[model_predictions["cell_line"].eq(cell)]
            for seed in map(int, config.data["split_seeds"]):
                truth = manifest.loc[manifest["cell"].eq(cell) & manifest["seed"].eq(seed)]
                joined = truth.merge(
                    cell_predictions[[ROW_ID, "prediction", "prediction_mode", "evaluation_tier"]],
                    how="left",
                    on=ROW_ID,
                    validate="one_to_one",
                )
                valid = np.isfinite(pd.to_numeric(joined["prediction"], errors="coerce"))
                coverage = float(valid.mean()) if len(joined) else 0.0
                if coverage != 1.0:
                    raise ValueError(f"{model}/{cell}/seed_{seed} has incomplete coverage: {coverage:.4f}")
                metrics = regression_metrics(
                    joined[LABEL].to_numpy(dtype=np.float64),
                    joined["prediction"].to_numpy(dtype=np.float64),
                )
                rows.append(
                    {
                        "model": model,
                        "cell": cell,
                        "seed": seed,
                        "coverage": coverage,
                        "prediction_mode": "+".join(sorted(joined["prediction_mode"].unique())),
                        "evaluation_tier": "+".join(sorted(joined["evaluation_tier"].unique())),
                        **metrics,
                    }
                )
    per_run = pd.DataFrame(rows).sort_values(["model", "cell", "seed"]).reset_index(drop=True)
    cell_summary = (
        per_run.groupby(["model", "cell"], as_index=False)
        .agg(
            seeds=("seed", "nunique"),
            n=("n", "mean"),
            spearman_mean=("spearman", "mean"),
            spearman_std=("spearman", "std"),
            pearson_mean=("pearson", "mean"),
            mae_mean=("mae", "mean"),
            rmse_mean=("rmse", "mean"),
            evaluation_tier=("evaluation_tier", "first"),
        )
        .sort_values(["model", "cell"])
    )
    macro = (
        cell_summary.groupby("model", as_index=False)
        .agg(
            cells=("cell", "nunique"),
            spearman_macro=("spearman_mean", "mean"),
            pearson_macro=("pearson_mean", "mean"),
            mae_macro=("mae_mean", "mean"),
            rmse_macro=("rmse_mean", "mean"),
            evaluation_tier=("evaluation_tier", "first"),
        )
        .sort_values("spearman_macro", ascending=False)
        .reset_index(drop=True)
    )
    macro.insert(0, "reference_rank", np.arange(1, len(macro) + 1))
    primary = (
        cell_summary.loc[~cell_summary["cell"].eq("HepG2")]
        .groupby("model", as_index=False)
        .agg(
            primary_cells=("cell", "nunique"),
            spearman_macro_excluding_hepg2=("spearman_mean", "mean"),
            pearson_macro_excluding_hepg2=("pearson_mean", "mean"),
        )
    )
    macro = macro.merge(primary, on="model", how="left", validate="one_to_one")
    primary_order = macro["spearman_macro_excluding_hepg2"].rank(method="min", ascending=False)
    macro.insert(1, "primary_reference_rank", primary_order.astype(int))

    comparisons: list[dict[str, Any]] = []
    main_metrics_path = config.output_root.parent / 'results/per_run_metrics_final.parquet'
    if main_metrics_path.is_file():
        main_metrics = pd.read_parquet(main_metrics_path)
        for reference, reference_rows in per_run.groupby("model", sort=True):
            cells = sorted(reference_rows["cell"].unique())
            reference_score = float(reference_rows["spearman"].mean())
            for baseline, baseline_rows in main_metrics.loc[main_metrics["cell"].isin(cells)].groupby(
                "model", sort=True
            ):
                comparisons.append(
                    {
                        "reference": reference,
                        "cells": ",".join(cells),
                        "reference_spearman": reference_score,
                        "baseline": baseline,
                        "baseline_spearman": float(baseline_rows["spearman"].mean()),
                        "reference_minus_baseline": reference_score
                        - float(baseline_rows["spearman"].mean()),
                    }
                )
    comparison = pd.DataFrame(comparisons)

    result_root = config.output_root / "results"
    outputs = {
        "predictions": result_root / "predictions.parquet",
        "per_run": result_root / "per_run_metrics.parquet",
        "cell_summary": result_root / "cell_summary.parquet",
        "macro": result_root / "macro_summary.parquet",
        "same_cell_comparison": result_root / "same_cell_comparison.parquet",
        "summary_json": result_root / "summary.json",
    }
    atomic_parquet(predictions, outputs["predictions"])
    atomic_parquet(per_run, outputs["per_run"])
    atomic_parquet(cell_summary, outputs["cell_summary"])
    atomic_parquet(macro, outputs["macro"])
    atomic_parquet(comparison, outputs["same_cell_comparison"])
    atomic_json(
        outputs["summary_json"],
        {
            "references": json.loads(macro.to_json(orient="records")),
            "warning": (
                "These are appendix references. Matched-condition DeepPrime and five-fold ensemble "
                "scores can include checkpoints trained on evaluated source rows."
            ),
        },
    )
    return outputs
