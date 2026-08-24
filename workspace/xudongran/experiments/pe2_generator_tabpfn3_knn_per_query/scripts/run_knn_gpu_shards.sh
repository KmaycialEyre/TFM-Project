#!/usr/bin/env bash
set -euo pipefail

script_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
project_root=${PROJECT_ROOT:-$(git -C "$script_root" rev-parse --show-toplevel)}
generation_root=${GENERATION_ROOT:?Set GENERATION_ROOT to task_000001...task_000004 generator outputs}
run_root=${RUN_ROOT:?Set RUN_ROOT to a new, empty run directory}
python_bin=${PYTHON_BIN:-$project_root/.venv/bin/python}
experiment_root=${FORMAL_EXPERIMENT_ROOT:-$project_root/workspace/xudongran/experiments/hek293t_cross_cell_adaptation/runs/formal_v1}
model_path=${TABPFN_MODEL_PATH:-/home/z/Projects/TabPFN/weights/tabpfn-v3-regressor-v3_default.ckpt}
runner="$script_root/run_knn_per_query_task.py"

mkdir -p "$run_root/outputs"
declare -a pids=()
declare -a names=()

for task_index in 1 2 3 4; do
  gpu_index=$((task_index - 1))
  task_name=$(printf "task_%06d" "$task_index")
  output="$run_root/outputs/$task_name"
  log="$run_root/$task_name.gpu${gpu_index}.log"
  if [[ -e "$output" ]]; then
    printf "refusing to overwrite existing output: %s\n" "$output" >&2
    exit 2
  fi
  if [[ ! -d "$generation_root/$task_name" ]]; then
    printf "missing generator output: %s\n" "$generation_root/$task_name" >&2
    exit 2
  fi

  (
    cd "$project_root"
    export PYTHONPATH="$project_root/workspace/xudongran:$project_root/workspace/xudongran/experiments/hek293t_cross_cell_adaptation"
    export OMP_NUM_THREADS=${OMP_NUM_THREADS:-20}
    export MKL_NUM_THREADS=${MKL_NUM_THREADS:-20}
    export OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-20}
    "$python_bin" "$runner" \
      --source-task-row "$task_index" \
      --device "cuda:$gpu_index" \
      --generation-dir "$generation_root/$task_name" \
      --output-dir "$output" \
      --source-scaled "$experiment_root/tfm/features/source_scaled.npy" \
      --source-manifest "$experiment_root/splits/source.parquet" \
      --wide-table "$project_root/workspace/xudongran/data/prime_editing_training_wide_v1.1.parquet" \
      --transformer "$experiment_root/tfm/features/transformer.npz" \
      --model-path "$model_path" \
      --neighbors 1000 \
      --knn-query-batch-size 512 \
      --pair-batch-size 56 \
      --model-seed 42
  ) >"$log" 2>&1 &

  pids+=("$!")
  names+=("$task_name@gpu$gpu_index")
  printf "launched %s pid=%s log=%s\n" "${names[-1]}" "${pids[-1]}" "$log"
done

failed=0
for index in "${!pids[@]}"; do
  if wait "${pids[$index]}"; then
    printf "completed %s\n" "${names[$index]}"
  else
    status=$?
    printf "failed %s exit=%s\n" "${names[$index]}" "$status" >&2
    failed=1
  fi
done

exit "$failed"
