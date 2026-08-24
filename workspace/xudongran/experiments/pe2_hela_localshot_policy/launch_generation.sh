#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "usage: $0 RUN_ROOT INPUT_CSV" >&2
  exit 2
fi

run_root=$1
input_csv=$2
script_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo_root=$(git -C "$script_root" rev-parse --show-toplevel)
python_bin=${PYTHON_BIN:-/home/z/Projects/TFM-Project/.venv/bin/python3}
task_input_root="$run_root/generation_inputs"
generation_root="$run_root/generation"
pids=()
status=0

mkdir -p "$run_root/logs" "$generation_root"
"$python_bin" "$script_root/prepare_generation_tasks.py" \
  --input "$input_csv" \
  --output-dir "$task_input_root" \
  >"$run_root/logs/prepare_generation_tasks.log" 2>&1
mapfile -t task_inputs < <(find "$task_input_root" -maxdepth 1 -type f -name 'task_*.csv' | sort)
if [[ ${#task_inputs[@]} -eq 0 ]]; then
  echo "no task CSV files created under $task_input_root" >&2
  exit 3
fi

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

for task_input in "${task_inputs[@]}"; do
  task_name=$(basename "$task_input" .csv)
  PYTHONPATH="$repo_root/workspace/xudongran" "$python_bin" \
    -m pipelines.generator_ranker \
    --input "$task_input" \
    --generate-only \
    --format parquet \
    --output-dir "$generation_root/$task_name" \
    >"$run_root/logs/generate_${task_name}.log" 2>&1 &
  pids+=("$!")
  if [[ ${#pids[@]} -eq 4 ]]; then
    if ! wait_batch; then
      status=1
    fi
  fi
done

if [[ ${#pids[@]} -gt 0 ]] && ! wait_batch; then
  status=1
fi
exit "$status"
