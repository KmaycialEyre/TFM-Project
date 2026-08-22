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
gpus=(0 1 2 3)
pids=()
status=0

mapfile -t task_dirs < <(
  find "$generation_root" -mindepth 1 -maxdepth 1 -type d -name 'task_[0-9]*' | sort
)
if [[ ${#task_dirs[@]} -eq 0 ]]; then
  echo "no task directories found under $generation_root" >&2
  exit 3
fi
mkdir -p "$run_root/logs" "$run_root/outputs"

wait_batch() {
  local batch_status=0
  local pid
  for pid in "${pids[@]}"; do
    if ! wait "$pid"; then
      batch_status=1
    fi
  done
  pids=()
  return "$batch_status"
}

for index in "${!task_dirs[@]}"; do
  generation_dir=${task_dirs[$index]}
  task_name=$(basename "$generation_dir")
  task_digits=${task_name#task_}
  task_row=$((10#$task_digits))
  gpu=${gpus[$((index % ${#gpus[@]}))]}
  "$python_bin" "$script_root/score_task.py" \
    --source-task-row "$task_row" \
    --generation-dir "$generation_dir" \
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
  if [[ ${#pids[@]} -eq ${#gpus[@]} ]]; then
    if ! wait_batch; then
      status=1
    fi
  fi
done

if [[ ${#pids[@]} -gt 0 ]] && ! wait_batch; then
  status=1
fi
exit "$status"
