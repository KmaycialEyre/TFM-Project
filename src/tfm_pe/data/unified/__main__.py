"""Command-line interface for the unified prime-editing data package."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tfm_pe.data.unified.pipeline import audit_sources, build_package, load_contract, verify_package
from tfm_pe.paths import REPOSITORY_ROOT


def _default_input(source: str) -> Path:
    relative = load_contract()["inputs"][source]["default_path"]
    return REPOSITORY_ROOT / relative


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tfm_pe.data.unified",
        description="Audit and build the DeepPrime + PRIDICT2 unified v1 package.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit = subparsers.add_parser("audit", help="Validate immutable source workbooks.")
    audit.add_argument("--deepprime", type=Path, default=_default_input("deepprime"))
    audit.add_argument("--pridict2", type=Path, default=_default_input("pridict2"))

    build = subparsers.add_parser("build", help="Build a new versioned package.")
    build.add_argument("--deepprime", type=Path, default=_default_input("deepprime"))
    build.add_argument("--pridict2", type=Path, default=_default_input("pridict2"))
    build.add_argument(
        "--output",
        type=Path,
        default=REPOSITORY_ROOT / "data" / "prime_editing_unified",
    )
    build.add_argument("--version", default=load_contract()["package_version"])

    verify = subparsers.add_parser("verify", help="Verify a completed package.")
    verify.add_argument("--package", type=Path, required=True)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "audit":
        result = audit_sources(args.deepprime.resolve(), args.pridict2.resolve())
    elif args.command == "build":
        package = build_package(
            args.deepprime.resolve(),
            args.pridict2.resolve(),
            args.output.resolve(),
            args.version,
        )
        result = verify_package(package)
    else:
        result = verify_package(args.package.resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
