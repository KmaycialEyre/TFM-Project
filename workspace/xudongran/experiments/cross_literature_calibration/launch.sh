#!/usr/bin/env bash
# Real-data paired-context inference on physical GPUs 3, 4, 5 only.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../.." && pwd)"
PYTHON="${TFM_PYTHON:-/home/z/Projects/TFM-Project/.venv/bin/python}"
OUTPUT="${1:-${SCRIPT_DIR}/results/real_batched_v2_final_20260909}"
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
      message='{"title":"跨文献标定实验完成","body":"GPU 3、4、5 的完整评估已结束，结果与图表已生成。"}'
    else
      message='{"title":"跨文献标定实验需要检查","body":"实验进程已退出，请检查运行日志；已完成的预测保留在断点文件中。"}'
    fi
    curl --silent --show-error --max-time 15 -X POST "$BARK_ENDPOINT" -H 'Content-Type: application/json' --data "$message" >/dev/null || true
  fi
}
trap notify_exit EXIT
"$PYTHON" "$SCRIPT_DIR/run_calibration.py" --stage prepare --device cuda:3 --output-dir "$OUTPUT" --eval-limit "$EVAL_LIMIT"
# Each GPU handles one third of the fixed queries for every seed; source/probes are identical.
run_group() {
  local device="$1"
  local shard="$2"
  shift 2
  for seed in "$@"; do
    "$PYTHON" "$SCRIPT_DIR/run_calibration.py" --stage run --device "$device" --seed "$seed" --shard-index "$shard" --batch-size "$BATCH_SIZE" --output-dir "$OUTPUT"
  done
}
run_group cuda:3 0 42 43 44 45 46 > "$OUTPUT/gpu3.log" 2>&1 & p3=$!
run_group cuda:4 1 42 43 44 45 46 > "$OUTPUT/gpu4.log" 2>&1 & p4=$!
run_group cuda:5 2 42 43 44 45 46 > "$OUTPUT/gpu5.log" 2>&1 & p5=$!
status=0
wait "$p3" || status=1
wait "$p4" || status=1
wait "$p5" || status=1
if [ "$status" -ne 0 ]; then
  echo "At least one worker failed; inspect gpu3.log, gpu4.log, gpu5.log. Checkpoints are resumable." >&2
  exit 1
fi
"$PYTHON" "$SCRIPT_DIR/run_calibration.py" --stage collect --output-dir "$OUTPUT"
