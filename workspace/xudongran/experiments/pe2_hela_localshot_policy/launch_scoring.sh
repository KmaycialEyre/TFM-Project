#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 5 ]]; then
  echo "usage: $0 RUN_ROOT GENERATION_ROOT SOURCE_SCALED TRANSFORMER MODEL_PATH" >&2
  exit 2
fi

run_root=$1
generation_root=$2
source_scaled=$3
transformer=$4
model_path=$5
script_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
python_bin=${PYTHON_BIN:-/home/z/Projects/TFM-Project/.venv/bin/python3}
pids=()

for gpu in 0 1 2 3; do
  task_row=$((gpu + 1))
  task_name=$(printf 'task_%06d' "$task_row")
  "$python_bin" "$script_root/score_task.py" \
    --source-task-row "$task_row" \
    --generation-dir "$generation_root/$task_name" \
    --assets-dir "$run_root/assets" \
    --neighbor-cache "$run_root/cache/hela_source_neighbors.npz" \
    --source-scaled "$source_scaled" \
    --transformer "$transformer" \
    --model-path "$model_path" \
    --selected-k "$run_root/validation/selected_k.json" \
    --device "cuda:$gpu" \
    --output-dir "$run_root/outputs/$task_name" \
    --pair-batch-size 56 \
    >"$run_root/logs/score_${task_name}_gpu${gpu}.log" 2>&1 &
  pids+=("$!")
done

status=0
for pid in "${pids[@]}"; do
  if ! wait "$pid"; then
    status=1
  fi
done
exit "$status"
