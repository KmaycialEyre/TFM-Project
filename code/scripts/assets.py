"""Verify assets or restore absent files from a local archive; never overwrite."""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
from tfm_pe.paths import REPOSITORY_ROOT


def digest(path: Path) -> str:
    if path.is_symlink():
        return hashlib.sha256(os.readlink(path).encode()).hexdigest()
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['verify', 'restore'])
    parser.add_argument('--prefix', default='code/apps/primetab/')
    parser.add_argument('--manifest', type=Path, default=REPOSITORY_ROOT / '项目文档/资产清单/assets.jsonl.gz')
    parser.add_argument('--from-directory', type=Path, help='Mirror with current paths, or migration snapshot files/')
    args = parser.parse_args()
    failures = []; checked = 0; restored = 0
    with gzip.open(args.manifest, 'rt', encoding='utf-8') as stream:
        for line in stream:
            item = json.loads(line)
            if not item['path'].startswith(args.prefix):
                continue
            target = REPOSITORY_ROOT / item['path']
            if not target.parent.resolve().is_relative_to(REPOSITORY_ROOT.resolve()) or Path(item['path']).is_absolute():
                raise ValueError('Asset path escapes repository')
            if not target.exists() and not target.is_symlink() and args.action == 'restore':
                if args.from_directory is None:
                    parser.error('restore requires --from-directory')
                candidates = [args.from_directory / item['path']]
                candidates += [args.from_directory / x['path'] for x in item.get('source', [])]
                for candidate in candidates:
                    if (candidate.exists() or candidate.is_symlink()) and digest(candidate) == item['sha256']:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        if item['kind'] == 'symlink':
                            target.symlink_to(item['link_target'])
                        else:
                            # Exclusive creation refuses to overwrite a file created concurrently.
                            with candidate.open('rb') as src, target.open('xb') as dst:
                                shutil.copyfileobj(src, dst)
                        restored += 1
                        break
            checked += 1
            if not (target.exists() or target.is_symlink()):
                failures.append({'path': item['path'], 'error': 'missing'})
            elif digest(target) != item['sha256']:
                failures.append({'path': item['path'], 'error': 'checksum mismatch; left unchanged'})
    print(json.dumps({'checked': checked, 'restored': restored, 'failures': failures}, ensure_ascii=False, indent=2))
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
