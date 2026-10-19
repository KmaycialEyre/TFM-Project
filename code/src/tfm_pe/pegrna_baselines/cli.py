"""Command-line entry points for retraining and evaluating pegRNA baselines."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .evaluation import (
    load_retraining_tables,
    prepare_cross_cell_retraining_tables,
    regression_metrics,
)
from .registry import (
    CAPABILITY_ONLY_BASELINES,
    TRAINABLE_BASELINES,
    create_baseline,
    preflight_all,
)
from .schema import LABEL_COLUMN, read_table, write_table


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Retrain pegRNA efficiency baselines without published weights"
    )
    parser.add_argument("--config", type=Path, default=None)
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("list", help="list trainable and capability-only baselines")

    prepare = commands.add_parser("prepare", help="materialize fair 8,023-row train tables")
    prepare.add_argument("--workbook", type=Path, required=True)
    prepare.add_argument("--output-dir", type=Path, required=True)
    prepare.add_argument("--context-budget", type=int, default=8023)
    prepare.add_argument("--candidate-source-cap", type=int, default=20_000)
    prepare.add_argument("--random-state", type=int, default=42)

    preflight = commands.add_parser("preflight", help="check fields/resources without training")
    preflight.add_argument("--input", type=Path, required=True)
    preflight.add_argument(
        "--model",
        choices=("all", *TRAINABLE_BASELINES),
        default="all",
    )
    preflight.add_argument("--operation", choices=("train", "predict"), default="train")
    preflight.add_argument("--device", default=None)

    train = commands.add_parser("train", help="train one model from random initialization")
    _add_training_arguments(train)
    train.add_argument("--train-table", type=Path, required=True)
    train.add_argument("--validation-table", type=Path, default=None)
    train.add_argument("--checkpoint", type=Path, required=True)

    predict = commands.add_parser("predict", help="run inference with our checkpoint")
    predict.add_argument("--model", choices=TRAINABLE_BASELINES, required=True)
    predict.add_argument("--checkpoint", type=Path, required=True)
    predict.add_argument("--input", type=Path, required=True)
    predict.add_argument("--output", type=Path, required=True)
    predict.add_argument("--device", default=None)
    predict.add_argument("--batch-size", type=int, default=1024)

    evaluate = commands.add_parser(
        "evaluate",
        help="select epoch on HeLa calibration-validation, retrain, and score the held-out query",
    )
    _add_training_arguments(evaluate)
    evaluate.add_argument("--tables-dir", type=Path, required=True)
    evaluate.add_argument("--checkpoint", type=Path, required=True)
    evaluate.add_argument("--predictions", type=Path, required=True)
    evaluate.add_argument("--report", type=Path, required=True)
    return parser


def _add_training_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model", choices=TRAINABLE_BASELINES, required=True)
    parser.add_argument("--device", default=None)
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--learning-rate", type=float, default=None)
    parser.add_argument("--weight-decay", type=float, default=None)
    parser.add_argument("--patience", type=int, default=8)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "list":
        print(
            json.dumps(
                {
                    "trainable": list(TRAINABLE_BASELINES),
                    "capability_only": list(CAPABILITY_ONLY_BASELINES),
                    "published_weights_enabled": False,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    if args.command == "prepare":
        tables = prepare_cross_cell_retraining_tables(
            args.workbook,
            args.output_dir,
            context_budget=args.context_budget,
            candidate_source_cap=args.candidate_source_cap,
            random_state=args.random_state,
        )
        print(
            json.dumps(
                {name: len(getattr(tables, name)) for name in tables.__dataclass_fields__},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    if args.command == "preflight":
        frame = read_table(args.input)
        if args.model == "all":
            reports = preflight_all(
                frame,
                operation=args.operation,
                config_path=args.config,
            )
        else:
            model = create_baseline(
                args.model,
                device=args.device or "cpu",
                config_path=args.config,
            )
            reports = [model.preflight(frame, operation=args.operation)]
        print(
            json.dumps(
                [report.to_dict() for report in reports],
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if all(report.ready for report in reports) else 2
    if args.command == "train":
        _validate_device(args.device)
        train = read_table(args.train_table)
        validation = read_table(args.validation_table) if args.validation_table else None
        model = create_baseline(
            args.model,
            device=args.device,
            config_path=args.config,
            random_state=args.random_state,
        )
        _fit_model(model, args.model, train, validation, args)
        model.save(args.checkpoint)
        print(json.dumps(_training_summary(model, args.checkpoint), ensure_ascii=False, indent=2))
        return 0
    if args.command == "predict":
        _validate_device(args.device)
        frame = read_table(args.input)
        model = create_baseline(
            args.model,
            checkpoint=args.checkpoint,
            device=args.device,
            config_path=args.config,
        )
        prediction = model.predict(frame, batch_size=args.batch_size)
        output = _prediction_frame(frame, prediction)
        write_table(output, args.output)
        print(json.dumps({"rows": len(output), "output": str(args.output)}, indent=2))
        return 0
    if args.command == "evaluate":
        _validate_device(args.device)
        return _evaluate(args)
    raise AssertionError(f"unhandled command: {args.command}")


def _evaluate(args: argparse.Namespace) -> int:
    tables = load_retraining_tables(args.tables_dir)
    tuning = create_baseline(
        args.model,
        device=args.device,
        config_path=args.config,
        random_state=args.random_state,
    )
    _fit_model(tuning, args.model, tables.tuning_train, tables.tuning_validation, args)
    best_epoch = _best_epoch(tuning)
    final_model = create_baseline(
        args.model,
        device=args.device,
        config_path=args.config,
        random_state=args.random_state,
    )
    final_args = argparse.Namespace(**vars(args))
    final_args.epochs = args.epochs if best_epoch is None else best_epoch
    _fit_model(final_model, args.model, tables.final_train, None, final_args)
    final_model.save(args.checkpoint)
    prediction = final_model.predict(tables.query, batch_size=args.batch_size)
    labels = tables.query[LABEL_COLUMN].to_numpy(dtype=np.float64)
    metrics = regression_metrics(labels, prediction)
    write_table(_prediction_frame(tables.query, prediction), args.predictions)
    report = {
        "format": "xudongran.pegrna_baseline_evaluation.v1",
        "model": args.model,
        "uses_published_weights": False,
        "selection_metric": "spearman",
        "selected_epoch": best_epoch,
        "context_budget": len(tables.final_train),
        "tuning_train_rows": len(tables.tuning_train),
        "tuning_validation_rows": len(tables.tuning_validation),
        "query_rows": len(tables.query),
        "query_labels_used_for_training_or_selection": False,
        "checkpoint": str(args.checkpoint),
        "predictions": str(args.predictions),
        "metrics": metrics,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _fit_model(
    model: Any,
    model_name: str,
    train: pd.DataFrame,
    validation: pd.DataFrame | None,
    args: argparse.Namespace,
) -> None:
    kwargs: dict[str, Any] = {"validation": validation}
    if model_name in {"deepprime", "oped", "pridict2_74bp"}:
        kwargs.update(
            {
                "epochs": args.epochs,
                "batch_size": args.batch_size,
                "patience": args.patience,
            }
        )
        if args.learning_rate is not None:
            kwargs["learning_rate"] = args.learning_rate
        if args.weight_decay is not None:
            kwargs["weight_decay"] = args.weight_decay
    model.fit(train, **kwargs)


def _best_epoch(model: Any) -> int | None:
    history = getattr(model, "history", None)
    if not history:
        return None
    candidates = [row for row in history if "validation_spearman" in row]
    if not candidates:
        return None
    best = max(
        candidates,
        key=lambda row: (
            float(row["validation_spearman"]),
            -int(row["epoch"]),
        ),
    )
    return int(best["epoch"])


def _prediction_frame(frame: pd.DataFrame, prediction: np.ndarray) -> pd.DataFrame:
    columns = [
        column
        for column in (
            "example_id",
            "source_sheet",
            "source_row",
            "cell_line",
            "target_locus_id",
            LABEL_COLUMN,
        )
        if column in frame
    ]
    output = frame.loc[:, columns].copy()
    output["prediction"] = np.asarray(prediction, dtype=np.float64)
    return output


def _training_summary(model: Any, checkpoint: Path) -> dict[str, Any]:
    return {
        "model": model.name,
        "checkpoint": str(checkpoint),
        "uses_published_weights": False,
        "epochs_completed": len(getattr(model, "history", [])),
    }


def _validate_device(device: str | None) -> None:
    if device is None or device == "cpu":
        return
    if device not in {"cuda:4", "cuda:5"}:
        raise ValueError("this workspace is restricted to cuda:4 or cuda:5")


if __name__ == "__main__":
    raise SystemExit(main())
