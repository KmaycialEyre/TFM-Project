#!/usr/bin/env bash
set -euo pipefail
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$script_dir"
while [[ ! -f "$repo_root/pyproject.toml" ]]; do
  [[ "$repo_root" != / ]] || exit 1
  repo_root="$(dirname "$repo_root")"
done
cd "$repo_root"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
exec uv run pytest code/tests "$@"
