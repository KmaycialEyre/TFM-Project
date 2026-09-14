#!/usr/bin/env bash
# ==============================================================================
# 1-Click Local Smoke Test Runner for TFM Unify Next-Generation Adaptation
#
# Steps:
# 1. Root unittest discovery: tests/ (including root unittest discovery bridge)
# 2. Unify project unittest discovery: projects/unify_tfm/tests/
# 3. Lightweight benchmark dry-run & aggregation verification
#
# Usage:
#   ./scripts/run_smoke_test.sh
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

echo "================================================================================"
echo " Starting TFM Unify 1-Click Local Smoke Test Suite"
echo " Python: $PYTHON"
echo " Working Directory: $REPO_ROOT"
echo "================================================================================"

# ------------------------------------------------------------------------------
# Step 1: Root unittest discovery
# ------------------------------------------------------------------------------
echo ""
echo ">>> [STEP 1/3] Running root unittest discovery: tests/"
echo "Command: $PYTHON -m unittest discover -s tests"
"$PYTHON" -m unittest discover -s tests
echo "[PASSED] Root unittest discovery completed successfully."

# ------------------------------------------------------------------------------
# Step 2: Unify project unittest discovery
# ------------------------------------------------------------------------------
echo ""
echo ">>> [STEP 2/3] Running unify_tfm project unittest discovery: projects/unify_tfm/tests/"
echo "Command: $PYTHON -m unittest discover -s projects/unify_tfm/tests"
"$PYTHON" -m unittest discover -s projects/unify_tfm/tests
echo "[PASSED] Unify project unittest discovery completed successfully."

# ------------------------------------------------------------------------------
# Step 3: Fast benchmark dry run & aggregation
# ------------------------------------------------------------------------------
echo ""
echo ">>> [STEP 3/3] Running fast benchmark dry-run and aggregation"
SMOKE_OUT="$REPO_ROOT/results/smoke_test"
mkdir -p "$SMOKE_OUT"

echo "Running quick benchmark dry run..."
"$PYTHON" projects/unify_tfm/run_benchmark.py --quick --output "$SMOKE_OUT"

echo "Running automatic results aggregation on smoke run..."
"$PYTHON" scripts/aggregate_results.py --results-dir "$SMOKE_OUT" --output-dir "$SMOKE_OUT/summary"

# Verify that essential summary artifacts were produced
if [ ! -f "$SMOKE_OUT/summary/summary_metrics.csv" ]; then
    echo "[ERROR] summary_metrics.csv was not generated!" >&2
    exit 1
fi
if [ ! -f "$SMOKE_OUT/summary/pivot_mae.csv" ]; then
    echo "[ERROR] pivot_mae.csv was not generated!" >&2
    exit 1
fi
if [ ! -f "$SMOKE_OUT/summary/statistical_comparison.json" ]; then
    echo "[ERROR] statistical_comparison.json was not generated!" >&2
    exit 1
fi

echo ""
echo "================================================================================"
echo " [SUCCESS] All Smoke Test Steps Passed 100%!"
echo " - Root unit tests passed"
echo " - Unify_tfm unit tests passed"
echo " - Benchmark dry-run executed cleanly"
echo " - Aggregation suite produced summary tables and statistical comparison"
echo "================================================================================"
exit 0
