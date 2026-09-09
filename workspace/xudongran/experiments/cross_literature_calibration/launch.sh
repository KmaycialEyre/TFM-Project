#!/usr/bin/env bash
# ==============================================================================
# launch.sh: 跨文献与极少样本动态标定实验一键运行脚本 (供徐东冉在服务器上执行)
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"

# 环境变量清理与 Python 环境配置
unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY
export UV_CACHE_DIR="${REPO_ROOT}/.uv-cache"
export PYTHONPATH="${REPO_ROOT}/src:${REPO_ROOT}/workspace/xudongran:${SCRIPT_DIR}:${PYTHONPATH:-}"

LOG_DIR="${SCRIPT_DIR}/logs"
RESULTS_DIR="${SCRIPT_DIR}/results"
REPORTS_DIR="${SCRIPT_DIR}/reports"
mkdir -p "${LOG_DIR}" "${RESULTS_DIR}" "${REPORTS_DIR}"

TIMESTAMP="$(date +'%Y%m%d_%H%M%S')"
LOG_FILE="${LOG_DIR}/calibration_run_${TIMESTAMP}.log"

echo "======================================================================"
echo "🚀 [UniPE] 启动统一跨文献与极少样本上下文标定实验"
echo "工作目录: ${SCRIPT_DIR}"
echo "日志输出: ${LOG_FILE}"
echo "======================================================================"

# 步骤 1: 运行本地冒烟测试
echo "[1/4] 运行算法组件冒烟测试..."
python -m pytest "${SCRIPT_DIR}/tests/test_calibration_pipeline.py" -q 2>&1 | tee -a "${LOG_FILE}"

# 步骤 2: 运行主评测流水线 (默认使用 GPU 0)
DEVICE="${1:-cuda:0}"
echo "[2/4] 执行主标定流水线 (Device: ${DEVICE})..."
python "${SCRIPT_DIR}/run_calibration.py" \
  --device "${DEVICE}" \
  --output-dir "${RESULTS_DIR}" 2>&1 | tee -a "${LOG_FILE}"

# 步骤 3: 自动生成出版级图表
echo "[3/4] 渲染标定散点对比图与饱和曲线图..."
python "${SCRIPT_DIR}/visualize.py" \
  --results-dir "${RESULTS_DIR}" \
  --output-dir "${REPORTS_DIR}/figures" 2>&1 | tee -a "${LOG_FILE}"

# 步骤 4: 汇总指标并生成 Markdown 报告
echo "[4/4] 汇总指标与生成实验报告..."
python "${SCRIPT_DIR}/summarize.py" \
  --results-dir "${RESULTS_DIR}" \
  --reports-dir "${REPORTS_DIR}" 2>&1 | tee -a "${LOG_FILE}"

echo "======================================================================"
echo "🎉 实验圆满完成！"
echo "报告地址: ${REPORTS_DIR}/CALIBRATION_REPORT.md"
echo "高清图表: ${REPORTS_DIR}/figures/"
echo "======================================================================"
