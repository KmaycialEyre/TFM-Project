#!/usr/bin/env bash
# ==============================================================================
# Multi-Locus Cost-Asymmetric Prime Editing Optimization Benchmark Launcher
# Evaluates OptiPrime (179 Loci) and PRIDICT2 In Vivo Liver (100 Pools)
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../../" && pwd)"
cd "${REPO_ROOT}"

echo "========================================================================"
echo "Starting Multi-Locus Prime Editing Optimization Benchmark (Q_accel)"
echo "Repo Root: ${REPO_ROOT}"
echo "Script Dir: ${SCRIPT_DIR}"
echo "========================================================================"

# Determine Python binary
if [[ -f "/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python" ]]; then
    PYTHON_BIN="/opt/homebrew/Caskroom/miniforge/base/envs/ai_env_1/bin/python"
elif [[ -f "/home/xudongran/miniconda3/envs/unipe/bin/python" ]]; then
    PYTHON_BIN="/home/xudongran/miniconda3/envs/unipe/bin/python"
else
    PYTHON_BIN="$(which python3)"
fi

echo "Using Python: ${PYTHON_BIN}"
"${PYTHON_BIN}" -V

# Set MPLCONFIGDIR to avoid permission warnings
export MPLCONFIGDIR="/tmp/matplotlib_cache_unipe"
mkdir -p "${MPLCONFIGDIR}"

# Determine surrogate: use tabpfn if GPU available, otherwise fast ExtraTrees

SURROGATE="extratrees"
if "${PYTHON_BIN}" -c "import torch; exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null; then
    echo "CUDA GPU detected! Checking for TabPFN..."
    if "${PYTHON_BIN}" -c "import tabpfn" 2>/dev/null; then
        echo "TabPFN available! Using TabPFN GPU surrogate."
        SURROGATE="tabpfn"
    else
        echo "TabPFN not installed, falling back to fast ExtraTrees."
    fi
else
    echo "Running on CPU (Fast ExtraTrees surrogate with ensemble uncertainty)."
fi

OUTPUT_DIR="${SCRIPT_DIR}/results/multilocus_production"
mkdir -p "${OUTPUT_DIR}"

echo "Executing Multi-Locus Benchmark (Dataset=both, Surrogate=${SURROGATE})..."
"${PYTHON_BIN}" "${SCRIPT_DIR}/run_multilocus_benchmark.py" \
    --dataset both \
    --max-loci 50 \
    --min-candidates 30 \
    --surrogate "${SURROGATE}" \
    --total-budget 16 \
    --rounds 4 \
    --batch-size 4 \
    --seeds "42,123,456" \
    --output-dir "${OUTPUT_DIR}"

echo "========================================================================"
echo "Multi-Locus Benchmark Complete!"
echo "Generated Artifacts in: ${OUTPUT_DIR}"
ls -lh "${OUTPUT_DIR}"
echo "========================================================================"
