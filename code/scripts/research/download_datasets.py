#!/usr/bin/env python3
"""Download project datasets without proxy environment variables."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

WORKSPACE = (REPOSITORY_ROOT / "code")
PROJECT_ROOT = REPOSITORY_ROOT
MANIFEST_PATH = REPOSITORY_ROOT / "data/dataset_manifest.json"
STATUS_PATH = WORKSPACE / 'logs/data_download_status.json'
PROXY_VARIABLES = (
    "http_proxy",
    "https_proxy",
    "all_proxy",
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
)
CHUNK_SIZE = 4 * 1024 * 1024


@dataclass(frozen=True)
class Asset:
    name: str
    url: str
    destination: Path
    source_kind: str
    expected_bytes: int | None = None
    expected_sha256: str | None = None


def disable_proxies() -> None:
    for name in PROXY_VARIABLES:
        os.environ.pop(name, None)
    os.environ["NO_PROXY"] = "*"
    os.environ["no_proxy"] = "*"
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="使用无代理连接和镜像下载 TFM-Project 数据集。")
    parser.add_argument(
        "names",
        nargs="*",
        help="只下载指定条目；不填写时下载 manifest 中的全部条目。",
    )
    parser.add_argument("--workers", type=int, default=3, help="并行下载数。")
    parser.add_argument("--list", action="store_true", help="列出条目后退出。")
    return parser.parse_args()


def load_assets() -> dict[str, Asset]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assets: dict[str, Asset] = {}
    for name, item in manifest["datasets"].items():
        assets[name] = Asset(
            name=name,
            url=item["url"],
            destination=PROJECT_ROOT / item["destination"],
            source_kind=item["source_kind"],
            expected_bytes=item.get("bytes"),
            expected_sha256=item.get("sha256"),
        )
    return assets


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(CHUNK_SIZE):
            digest.update(block)
    return digest.hexdigest()


def validate_file(asset: Asset, path: Path) -> tuple[int, str]:
    size = path.stat().st_size
    if asset.expected_bytes is not None and size != asset.expected_bytes:
        raise ValueError(f"{asset.name}: 文件大小不符，得到 {size}，预期 {asset.expected_bytes}")
    digest = file_sha256(path)
    if asset.expected_sha256 is not None and digest != asset.expected_sha256:
        raise ValueError(f"{asset.name}: SHA-256 不符，得到 {digest}，预期 {asset.expected_sha256}")
    return size, digest


def open_no_proxy(request: Request):
    opener = build_opener(ProxyHandler({}))
    return opener.open(request, timeout=60)


def download(asset: Asset) -> dict[str, Any]:
    started = time.monotonic()
    destination = asset.destination
    part = destination.with_name(destination.name + ".part")
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists():
        try:
            size, digest = validate_file(asset, destination)
            return {
                "status": "already_verified",
                "bytes": size,
                "sha256": digest,
                "seconds": round(time.monotonic() - started, 3),
            }
        except ValueError:
            destination.replace(part)

    existing = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": "TFM-Project-dataset-downloader/1.0"}
    if existing:
        headers["Range"] = f"bytes={existing}-"
    request = Request(asset.url, headers=headers)

    try:
        response = open_no_proxy(request)
    except HTTPError as error:
        if error.code == 416 and part.exists():
            size, digest = validate_file(asset, part)
            part.replace(destination)
            return {
                "status": "resumed_and_verified",
                "bytes": size,
                "sha256": digest,
                "seconds": round(time.monotonic() - started, 3),
            }
        raise

    response_code = getattr(response, "status", response.getcode())
    if existing and response_code != 206:
        existing = 0
        mode = "wb"
    else:
        mode = "ab" if existing else "wb"

    with response, part.open(mode) as handle:
        shutil.copyfileobj(response, handle, length=CHUNK_SIZE)

    size, digest = validate_file(asset, part)
    part.replace(destination)
    return {
        "status": "downloaded_verified",
        "bytes": size,
        "sha256": digest,
        "seconds": round(time.monotonic() - started, 3),
        "source_kind": asset.source_kind,
    }


def write_status(results: dict[str, dict[str, Any]]) -> None:
    STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": datetime.now(UTC).isoformat(),
        "proxy_variables_present": [name for name in PROXY_VARIABLES if name in os.environ],
        "results": results,
    }
    temporary = STATUS_PATH.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(STATUS_PATH)


def main() -> int:
    args = parse_args()
    disable_proxies()
    assets = load_assets()

    if args.list:
        for asset in assets.values():
            print(f"{asset.name:36} {asset.destination.relative_to(PROJECT_ROOT)}")
        return 0

    unknown = sorted(set(args.names) - set(assets))
    if unknown:
        print(f"未知条目: {', '.join(unknown)}", file=sys.stderr)
        return 2
    selected = [assets[name] for name in args.names] if args.names else list(assets.values())
    workers = max(1, min(args.workers, len(selected)))
    results: dict[str, dict[str, Any]] = {}

    print(f"项目目录: {PROJECT_ROOT}", flush=True)
    print(f"下载 {len(selected)} 个条目，并行数 {workers}；代理已关闭。", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_to_asset = {executor.submit(download, asset): asset for asset in selected}
        for future in as_completed(future_to_asset):
            asset = future_to_asset[future]
            try:
                result = future.result()
            except Exception as exc:  # noqa: BLE001 - report all worker failures together
                result = {"status": "failed", "error": f"{type(exc).__name__}: {exc}"}
                print(f"[失败] {asset.name}: {result['error']}", flush=True)
            else:
                mib = result["bytes"] / (1024 * 1024)
                print(f"[完成] {asset.name}: {mib:.1f} MiB, {result['status']}", flush=True)
            results[asset.name] = result
            write_status(results)

    failures = [name for name, result in results.items() if result["status"] == "failed"]
    if failures:
        print(f"失败条目: {', '.join(failures)}", file=sys.stderr)
        return 1
    print(f"全部完成。状态文件: {STATUS_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
