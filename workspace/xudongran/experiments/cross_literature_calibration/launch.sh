#!/usr/bin/env bash
# Real-data paired-context inference on physical GPUs 0 through 6 only; GPU 7 stays idle.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../.." && pwd)"
PYTHON="${TFM_PYTHON:-/home/z/Projects/TFM-Project/.venv/bin/python}"
OUTPUT="${1:-${SCRIPT_DIR}/results/real_batched_64shot_7gpu_20260910}"
BATCH_SIZE="${BATCH_SIZE:-16}"
EVAL_LIMIT="${EVAL_LIMIT:-0}"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
unset CUDA_VISIBLE_DEVICES
mkdir -p "$OUTPUT"
exec 9> "$OUTPUT/run.lock"
if ! flock -n 9; then
  echo "Another launcher owns this output directory: $OUTPUT" >&2
  exit 1
fi
printf '%s\n' "$$" > "$OUTPUT/launcher.pid"
notify_exit() {
  local status=$?
  printf '%s\n' "$status" > "$OUTPUT/exit_code"
  if [ -n "${BARK_ENDPOINT:-}" ]; then
    if [ "$status" -eq 0 ]; then
      message='{"title":"跨文献标定实验完成","body":"GPU 0–6 的完整评估已结束，结果与图表已生成。"}'
    else
      message='{"title":"跨文献标定实验需要检查","body":"实验进程已退出，请检查运行日志；已完成的预测保留在断点文件中。"}'
    fi
    curl --silent --show-error --max-time 15 -X POST "$BARK_ENDPOINT" -H 'Content-Type: application/json' --data "$message" >/dev/null || true
  fi
}
trap notify_exit EXIT
"$PYTHON" "$SCRIPT_DIR/run_calibration.py" --stage prepare --device cuda:0 --output-dir "$OUTPUT" --eval-limit "$EVAL_LIMIT"
# Each GPU handles one seventh of the fixed queries for every seed; source/probes are identical.
run_group() {
  local device="$1"
  local shard="$2"
  shift 2
  for seed in "$@"; do
    "$PYTHON" "$SCRIPT_DIR/run_calibration.py" --stage run --device "$device" --seed "$seed" --shard-index "$shard" --batch-size "$BATCH_SIZE" --output-dir "$OUTPUT"
  done
}
pids=()
for device in 0 1 2 3 4 5 6; do
  run_group "cuda:$device" "$device" 42 43 44 45 46 > "$OUTPUT/gpu${device}.log" 2>&1 &
  pids+=("$!")
done
status=0
for pid in "${pids[@]}"; do
  wait "$pid" || status=1
done
if [ "$status" -ne 0 ]; then
  echo "At least one worker failed; inspect gpu0.log through gpu6.log. Checkpoints are resumable." >&2
  exit 1
fi
"$PYTHON" "$SCRIPT_DIR/run_calibration.py" --stage collect --output-dir "$OUTPUT"
