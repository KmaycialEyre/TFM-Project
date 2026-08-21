#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 4 ]]; then
  echo "usage: $0 RUN_ROOT SOURCE_SCALED MODEL_PATH NEIGHBOR_CACHE" >&2
  exit 2
fi

run_root=$1
source_scaled=$2
model_path=$3
neighbor_cache=$4
script_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
python_bin=${PYTHON_BIN:-/home/z/Projects/TFM-Project/.venv/bin/python3}
starts=(0 1013 2026 3038)
stops=(1013 2026 3038 4050)
pids=()

for gpu in 0 1 2 3; do
  "$python_bin" "$script_root/run_validation_shard.py" \
    --assets-dir "$run_root/assets" \
    --neighbor-cache "$neighbor_cache" \
    --source-scaled "$source_scaled" \
    --model-path "$model_path" \
    --device "cuda:$gpu" \
    --start "${starts[$gpu]}" \
    --stop "${stops[$gpu]}" \
    --output-dir "$run_root/validation/shards/gpu${gpu}" \
    --pair-batch-size 56 \
    >"$run_root/logs/validation_gpu${gpu}.log" 2>&1 &
  pids+=("$!")
done

status=0
for pid in "${pids[@]}"; do
  if ! wait "$pid"; then
    status=1
  fi
done
exit "$status"
