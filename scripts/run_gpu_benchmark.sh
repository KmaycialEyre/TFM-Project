#!/usr/bin/env bash
# ==============================================================================
# Multi-GPU Server Benchmark Runner for TFM Unify Next-Generation Adaptation
#
# Features:
# - Multi-GPU auto-detection via nvidia-smi or CUDA_VISIBLE_DEVICES
# - CPU fallback with warning when no CUDA GPU is present
# - Concurrent worker scheduling across GPU devices
# - Checkpointing & automatic resume (skips existing non-empty results)
# - Per-task structured logging to $OUTPUT_DIR/logs/
# - Automatic results aggregation & statistical verification upon completion
#
# Usage:
#   ./scripts/run_gpu_benchmark.sh --output-dir results/benchmark_full
#   ./scripts/run_gpu_benchmark.sh --dry-run
#   ./scripts/run_gpu_benchmark.sh --gpus 0,1,2,3 --datasets optiprime_libmmr pridict2
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

# Prefer dedicated ai_env_1 Python interpreter, fallback to active python3
AI_ENV_PYTHON="/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python"
if [ -x "$AI_ENV_PYTHON" ]; then
    PYTHON="$AI_ENV_PYTHON"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON="$(command -v python3)"
else
    PYTHON="python"
fi

export TABPFN_DISABLE_TELEMETRY=1
export POSTHOG_DISABLED=1
export PYTHONPATH="$REPO_ROOT/projects/unify_tfm/src:$REPO_ROOT/projects/unify_tfm:$REPO_ROOT/src:$REPO_ROOT:${PYTHONPATH:-}"

# ------------------------------------------------------------------------------
# Default Configuration
# ------------------------------------------------------------------------------
OUTPUT_DIR="$REPO_ROOT/results/benchmark_full"
DATASETS=("optiprime_libmmr" "pridict2" "tableshift_acsincome" "tableshift_heloc" "synthetic_concept" "synthetic_covariate")
SHOTS=(4 16 64)
SEEDS=(1 2 3 4 5)
METHODS=("tabpfn_naive" "tabpfn_markers" "target_only" "unify_ot" "unify_soft_prompt" "unify_residual_gate" "unify_nextgen")
CLI_GPUS=""
MAX_WORKERS=""
FORCE=false
DRY_RUN=false
DEVICE=""

# ------------------------------------------------------------------------------
# CLI Argument Parsing
# ------------------------------------------------------------------------------
print_usage() {
    cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Options:
  --output-dir DIR       Output directory (default: results/benchmark_full)
  --datasets LIST        Whitespace- or comma-separated list of datasets
                         (default: optiprime_libmmr pridict2 tableshift_acsincome tableshift_heloc synthetic_concept synthetic_covariate)
  --shots LIST           Whitespace- or comma-separated shot counts (default: 4 16 64)
  --seeds LIST           Whitespace- or comma-separated seed list (default: 1 2 3 4 5)
  --methods LIST         Whitespace- or comma-separated methods (default: 7 benchmark methods)
  --gpus LIST            Comma-separated GPU indices (e.g. 0,1,2,3)
  --max-workers N        Override max concurrent workers
  --device DEV           Compute device: cuda or cpu (default: auto-detect)
  --force                Force rerun of tasks even if checkpoint exists
  --dry-run              Print task distribution plan without executing
  -h, --help             Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --output-dir)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --datasets)
            shift
            DATASETS=()
            while [[ $# -gt 0 && ! "$1" =~ ^-- ]]; do
                IFS=', ' read -r -a parts <<< "$1"
                DATASETS+=("${parts[@]}")
                shift
            done
            ;;
        --shots)
            shift
            SHOTS=()
            while [[ $# -gt 0 && ! "$1" =~ ^-- ]]; do
                IFS=', ' read -r -a parts <<< "$1"
                SHOTS+=("${parts[@]}")
                shift
            done
            ;;
        --seeds)
            shift
            SEEDS=()
            while [[ $# -gt 0 && ! "$1" =~ ^-- ]]; do
                IFS=', ' read -r -a parts <<< "$1"
                SEEDS+=("${parts[@]}")
                shift
            done
            ;;
        --methods)
            shift
            METHODS=()
            while [[ $# -gt 0 && ! "$1" =~ ^-- ]]; do
                IFS=', ' read -r -a parts <<< "$1"
                METHODS+=("${parts[@]}")
                shift
            done
            ;;
        --gpus)
            CLI_GPUS="$2"
            shift 2
            ;;
        --max-workers)
            MAX_WORKERS="$2"
            shift 2
            ;;
        --device)
            DEVICE="$2"
            shift 2
            ;;
        --force)
            FORCE=true
            shift
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        -h|--help)
            print_usage
            exit 0
            ;;
        *)
            echo "[ERROR] Unknown option: $1" >&2
            print_usage
            exit 1
            ;;
    esac
done

# ------------------------------------------------------------------------------
# Multi-GPU Detection
# ------------------------------------------------------------------------------
GPUS=()
if [ -n "$CLI_GPUS" ]; then
    IFS=',' read -r -a GPUS <<< "$CLI_GPUS"
elif [ -n "${CUDA_VISIBLE_DEVICES:-}" ]; then
    IFS=',' read -r -a GPUS <<< "$CUDA_VISIBLE_DEVICES"
elif command -v nvidia-smi >/dev/null 2>&1; then
    while IFS= read -r line; do
        trimmed="$(echo "$line" | xargs)"
        if [ -n "$trimmed" ]; then
            GPUS+=("$trimmed")
        fi
    done < <(nvidia-smi --query-gpu=index --format=csv,noheader,nounits 2>/dev/null || true)
fi

NUM_GPUS=${#GPUS[@]}

if [ "$NUM_GPUS" -gt 0 ]; then
    if [ -z "$DEVICE" ]; then
        DEVICE="cuda"
    fi
    echo "[INFO] Detected $NUM_GPUS CUDA GPU(s): [${GPUS[*]}]"
    if [ -z "$MAX_WORKERS" ]; then
        MAX_WORKERS="$NUM_GPUS"
    fi
else
    if [ -z "$DEVICE" ]; then
        DEVICE="cpu"
    fi
    echo "[WARN] No CUDA GPUs detected via nvidia-smi or CUDA_VISIBLE_DEVICES."
    echo "[INFO] Running on device: $DEVICE"
    if [ -z "$MAX_WORKERS" ]; then
        MAX_WORKERS=2
    fi
    GPUS=(0)
fi

# ------------------------------------------------------------------------------
# Directory Setup
# ------------------------------------------------------------------------------
RAW_DIR="$OUTPUT_DIR/raw_results"
LOG_DIR="$OUTPUT_DIR/logs"
SUMMARY_DIR="$OUTPUT_DIR/summary"

mkdir -p "$RAW_DIR" "$LOG_DIR" "$SUMMARY_DIR"

# ------------------------------------------------------------------------------
# Task Queue Formulation & Checkpoint Assessment
# ------------------------------------------------------------------------------
TOTAL_TASKS=0
PENDING_TASKS=()
SKIPPED_TASKS=0

for dataset in "${DATASETS[@]}"; do
    for shot in "${SHOTS[@]}"; do
        for seed in "${SEEDS[@]}"; do
            TOTAL_TASKS=$((TOTAL_TASKS + 1))
            task_tag="${dataset}_k${shot}_s${seed}"
            task_dir="$RAW_DIR/$task_tag"
            task_result="$task_dir/unify_tfm_benchmark_results.csv"

            if [ "$FORCE" = false ] && [ -f "$task_result" ] && [ -s "$task_result" ]; then
                SKIPPED_TASKS=$((SKIPPED_TASKS + 1))
            else
                PENDING_TASKS+=("$dataset|$shot|$seed")
            fi
        done
    done
done

NUM_PENDING=${#PENDING_TASKS[@]}

echo "================================================================================"
echo " TFM Unify Multi-GPU Benchmark Suite"
echo " Working Directory: $REPO_ROOT"
echo " Python: $PYTHON"
echo " Output Directory: $OUTPUT_DIR"
echo " Device: $DEVICE"
echo " Max Concurrent Workers: $MAX_WORKERS"
echo " Datasets (${#DATASETS[@]}): ${DATASETS[*]}"
echo " Shots (${#SHOTS[@]}): ${SHOTS[*]}"
echo " Seeds (${#SEEDS[@]}): ${SEEDS[*]}"
echo " Methods (${#METHODS[@]}): ${METHODS[*]}"
echo " Total Matrix Combinations: $TOTAL_TASKS"
echo " Checkpoints Found (Skipped): $SKIPPED_TASKS"
echo " Tasks to Execute: $NUM_PENDING"
echo "================================================================================"

if [ "$DRY_RUN" = true ]; then
    echo ""
    echo ">>> [DRY RUN] Task Execution Plan:"
    idx=1
    for task_info in "${PENDING_TASKS[@]}"; do
        IFS='|' read -r ds sh sd <<< "$task_info"
        gpu_slot="${GPUS[$(((idx - 1) % ${#GPUS[@]}))]}"
        echo "  Task $idx/$NUM_PENDING: [$ds | k=$sh | seed=$sd] -> Target GPU: $gpu_slot (device=$DEVICE)"
        idx=$((idx + 1))
    done
    echo ""
    echo "[DRY RUN COMPLETE] No benchmark commands were executed."
    exit 0
fi

if [ "$NUM_PENDING" -eq 0 ]; then
    echo "[INFO] All $TOTAL_TASKS tasks already have completed checkpoints."
    echo "[INFO] Proceeding directly to results aggregation..."
    "$PYTHON" "$REPO_ROOT/scripts/aggregate_results.py" --results-dir "$OUTPUT_DIR" --output-dir "$SUMMARY_DIR" --allow-empty || echo "[WARN] Aggregation completed with warnings or empty results."
    echo "[SUCCESS] Benchmark aggregation complete. Reports in $SUMMARY_DIR"
    exit 0
fi

# ------------------------------------------------------------------------------
# Concurrent GPU Task Dispatcher
# ------------------------------------------------------------------------------
AVAILABLE_GPUS=()
for ((i=0; i<MAX_WORKERS; i++)); do
    gpu_idx="${GPUS[$((i % ${#GPUS[@]}))]}"
    AVAILABLE_GPUS+=("$gpu_idx")
done

RUNNING_JOBS=()
FAILED_COUNT=0
COMPLETED_COUNT=0

reap_finished_jobs() {
    local STILL_RUNNING=()
    for job in ${RUNNING_JOBS+"${RUNNING_JOBS[@]}"}; do
        [ -z "$job" ] && continue
        local job_pid="${job%%:*}"
        local remainder="${job#*:}"
        local job_gpu="${remainder%%:*}"
        local job_name="${remainder#*:}"

        if kill -0 "$job_pid" 2>/dev/null; then
            STILL_RUNNING+=("$job")
        else
            if wait "$job_pid"; then
                COMPLETED_COUNT=$((COMPLETED_COUNT + 1))
                echo "  [DONE] Task '$job_name' finished successfully on GPU $job_gpu ($COMPLETED_COUNT/$NUM_PENDING completed)."
            else
                local exit_code=$?
                FAILED_COUNT=$((FAILED_COUNT + 1))
                echo "  [ERROR] Task '$job_name' on GPU $job_gpu FAILED (exit code: $exit_code). Check log: $LOG_DIR/${job_name}.log" >&2
            fi
            AVAILABLE_GPUS+=("$job_gpu")
        fi
    done
    RUNNING_JOBS=()
    for item in ${STILL_RUNNING+"${STILL_RUNNING[@]}"}; do
        [ -n "$item" ] && RUNNING_JOBS+=("$item")
    done
}

echo ""
echo ">>> Dispatching $NUM_PENDING benchmark tasks..."

for task_info in "${PENDING_TASKS[@]}"; do
    IFS='|' read -r ds sh sd <<< "$task_info"
    task_name="${ds}_k${sh}_s${sd}"
    task_out_dir="$RAW_DIR/$task_name"
    task_log="$LOG_DIR/${task_name}.log"
    mkdir -p "$task_out_dir"

    # Wait for an available GPU slot
    while [ "${#AVAILABLE_GPUS[@]}" -eq 0 ]; do
        reap_finished_jobs
        sleep 0.5
    done

    # Pop first available GPU
    gpu_id="${AVAILABLE_GPUS[0]}"
    AVAILABLE_GPUS=("${AVAILABLE_GPUS[@]:1}")

    echo "  [LAUNCH] Task '$task_name' on GPU $gpu_id (Shots: $sh, Seed: $sd) -> Log: $task_log"

    CUDA_VISIBLE_DEVICES="$gpu_id" "$PYTHON" "$REPO_ROOT/projects/unify_tfm/run_benchmark.py" \
        --output "$task_out_dir" \
        --dataset "$ds" \
        --shots "$sh" \
        --seeds "$sd" \
        --methods "${METHODS[@]}" \
        --device "$DEVICE" > "$task_log" 2>&1 &
    task_pid=$!

    RUNNING_JOBS+=("${task_pid}:${gpu_id}:${task_name}")
done

# Wait for all remaining jobs
while [ "${#RUNNING_JOBS[@]}" -gt 0 ]; do
    reap_finished_jobs
    sleep 0.5
done

echo ""
echo "================================================================================"
echo " Task Execution Summary"
echo " Total Matrix Tasks: $TOTAL_TASKS"
echo " Skipped (Cached): $SKIPPED_TASKS"
echo " Completed this run: $COMPLETED_COUNT"
echo " Failed tasks: $FAILED_COUNT"
echo "================================================================================"

# ------------------------------------------------------------------------------
# Automatic Results Aggregation
# ------------------------------------------------------------------------------
echo ""
echo ">>> Triggering automatic results aggregation via scripts/aggregate_results.py..."
"$PYTHON" "$REPO_ROOT/scripts/aggregate_results.py" --results-dir "$OUTPUT_DIR" --output-dir "$SUMMARY_DIR" --allow-empty || echo "[WARN] Aggregation completed with warnings or empty results."

if [ "$FAILED_COUNT" -gt 0 ]; then
    echo ""
    echo "[WARN] Benchmark finished with $FAILED_COUNT failed task(s). Summary generated from successful tasks."
    exit 1
fi

echo ""
echo "================================================================================"
echo " [SUCCESS] Multi-GPU Benchmark Suite Completed Successfully!"
echo " Aggregated reports available in: $SUMMARY_DIR"
echo " - $SUMMARY_DIR/summary_metrics.csv"
echo " - $SUMMARY_DIR/pivot_mae.csv"
echo " - $SUMMARY_DIR/pivot_spearman.csv"
echo " - $SUMMARY_DIR/statistical_comparison.json"
echo " - $SUMMARY_DIR/statistical_comparison.md"
echo "================================================================================"
exit 0
