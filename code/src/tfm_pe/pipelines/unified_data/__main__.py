"""Command-line interface for the versioned unified-data pipeline."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import json
import os
from pathlib import Path
from typing import Any

import yaml

from .common import REPOSITORY_ROOT
from .pipeline import audit_sources, build_package, load_contract, verify_package
from .views import materialize_training_table, verify_training_table

CONFIG_ENV = "TFM_UNIFIED_DATA_CONFIG"
DEFAULT_CONFIG = Path(__file__).resolve().parent / 'configs/runtime.yaml'


def _load_runtime_config(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    if not isinstance(payload, dict) or "inputs" not in payload:
        raise ValueError(f"invalid unified-data runtime config: {path}")
    return payload


def _configured_path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    return path.resolve() if path.is_absolute() else (REPOSITORY_ROOT / path).resolve()


def _add_sources(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--deepprime", type=Path)
    parser.add_argument("--pridict2", type=Path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tfm_pe.pipelines.unified_data",
        description="Build an audited DeepPrime + PRIDICT2 table in the shared data directory.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(os.environ.get(CONFIG_ENV, os.environ.get("XUDONGRAN_UNIFIED_DATA_CONFIG", DEFAULT_CONFIG))),
        help=f"runtime path config; can also be set with {CONFIG_ENV}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit = subparsers.add_parser("audit", help="Validate the immutable source workbooks.")
    _add_sources(audit)

    build = subparsers.add_parser("build", help="Build and verify the versioned package.")
    _add_sources(build)
    build.add_argument("--output", type=Path)
    build.add_argument("--version", default=load_contract()["package_version"])
    build.add_argument("--workers", type=int)

    verify = subparsers.add_parser("verify", help="Verify a completed versioned package.")
    verify.add_argument("--package", type=Path)

    materialize = subparsers.add_parser(
        "materialize", help="Join labels, canonical sequences, and F1 features into one table."
    )
    materialize.add_argument("--package", type=Path)
    materialize.add_argument("--output", type=Path)

    build_all = subparsers.add_parser(
        "build-all", help="Build the package, then create and verify the wide training table."
    )
    _add_sources(build_all)
    build_all.add_argument("--output", type=Path)
    build_all.add_argument("--wide-table", type=Path)
    build_all.add_argument("--version", default=load_contract()["package_version"])
    build_all.add_argument("--workers", type=int)
    return parser


def _runtime_paths(args: argparse.Namespace) -> tuple[dict[str, Any], Path, Path, Path]:
    config = _load_runtime_config(args.config.resolve())
    deepprime = _configured_path(args.deepprime or config["inputs"]["deepprime"])
    pridict2 = _configured_path(args.pridict2 or config["inputs"]["pridict2"])
    output_root = _configured_path(getattr(args, "output", None) or config["output_root"])
    return config, deepprime, pridict2, output_root


def main() -> int:
    args = build_parser().parse_args()
    config = _load_runtime_config(args.config.resolve())
    version = str(getattr(args, "version", load_contract()["package_version"]))
    package_default = _configured_path(config["output_root"]) / version
    wide_default = _configured_path(config["wide_table"])
    workers = int(getattr(args, "workers", None) or config.get("workers", 32))

    if args.command == "audit":
        _config, deepprime, pridict2, _output = _runtime_paths(args)
        result = audit_sources(deepprime, pridict2)
    elif args.command == "build":
        _config, deepprime, pridict2, output_root = _runtime_paths(args)
        package = build_package(
            deepprime,
            pridict2,
            output_root,
            version,
            workers=workers,
        )
        result = verify_package(package)
    elif args.command == "verify":
        package = _configured_path(args.package or package_default)
        result = verify_package(package)
    elif args.command == "materialize":
        package = _configured_path(args.package or package_default)
        output = _configured_path(args.output or wide_default)
        materialize_training_table(package, output)
        result = verify_training_table(package, output)
    else:
        _config, deepprime, pridict2, output_root = _runtime_paths(args)
        package = build_package(
            deepprime,
            pridict2,
            output_root,
            version,
            workers=workers,
        )
        verify_package(package)
        wide_table = _configured_path(args.wide_table or wide_default)
        materialize_training_table(package, wide_table)
        result = {
            "package": verify_package(package),
            "wide_table": verify_training_table(package, wide_table),
        }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
