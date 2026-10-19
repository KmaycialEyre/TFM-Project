#!/usr/bin/env bash
# ==============================================================================
# Launch Script for Cheap-to-Expensive Prime Editing Optimization (Q_accel)
# Designed for Xu Dongran on server (aietheia) or local workstation.
# ==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"

cd "${REPO_ROOT}"

# Set non-interactive matplotlib and writable cache
export MPLCONFIGDIR="${TMPDIR:-/tmp}/matplotlib_cache_$$"
mkdir -p "${MPLCONFIGDIR}"
export PYTHONPATH="${REPO_ROOT}:${SCRIPT_DIR}:${PYTHONPATH}"

# Python environment discovery
if [ -n "${VIRTUAL_ENV}" ] && [ -x "${VIRTUAL_ENV}/bin/python" ]; then
    PYTHON="${VIRTUAL_ENV}/bin/python"
elif [ -x "${REPO_ROOT}/.venv/bin/python" ]; then
    PYTHON="${REPO_ROOT}/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON="$(command -v python3)"
else
    PYTHON="python"
fi

echo "=============================================================================="
echo " Starting Cheap-to-Expensive Prime Editing Optimization (Q_accel)"
echo " Working Dir: ${REPO_ROOT}"
echo " Python:      ${PYTHON}"
echo " Script Dir:  ${SCRIPT_DIR}"
echo "=============================================================================="

# 1. Run Unit Tests First
echo -e "\n[Step 1/3] Running Validation Test Suite..."
"${PYTHON}" "${SCRIPT_DIR}/tests/test_optimization.py"

# 2. Run Sousa et al. CFTR F508del Campaign (Primary Airway Epithelial Cells)
echo -e "\n[Step 2/3] Running Sousa CFTR F508del Primary Airway Optimization Campaign..."
"${PYTHON}" "${SCRIPT_DIR}/run_optimization.py" \
    --mode cftr \
    --output-dir "${SCRIPT_DIR}/runs/reorganized_20261019/cftr_f508del"

# 3. Run Mathis et al. PRIDICT2 (In Vivo Mouse Liver AdV Screen)
echo -e "\n[Step 3/3] Running PRIDICT2 In Vivo Mouse Liver Optimization Benchmark..."
"${PYTHON}" "${SCRIPT_DIR}/run_optimization.py" \
    --mode pridict2 \
    --output-dir "${SCRIPT_DIR}/runs/reorganized_20261019/pridict2_in_vivo"

echo -e "\n=============================================================================="
echo " All Optimization Experiments Completed Successfully!"
echo " Results available in:"
echo "   - ${SCRIPT_DIR}/runs/reorganized_20261019/cftr_f508del/"
echo "   - ${SCRIPT_DIR}/runs/reorganized_20261019/pridict2_in_vivo/"
echo " Publication figures generated:"
echo "   - Fig_cumulative_best_trajectory.png"
echo "   - Fig_budget_to_first_hit.png"
echo "   - Fig_domain_shift_landscape.png"
echo "=============================================================================="
