from __future__ import annotations

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
EXPERIMENT_DIR = PACKAGE_DIR.parent
REPO_ROOT = EXPERIMENT_DIR.parents[3]


def experiment_path(*parts: str) -> Path:
    return EXPERIMENT_DIR.joinpath(*parts)


def repo_path(*parts: str) -> Path:
    return REPO_ROOT.joinpath(*parts)


UNIFIED_CONTRACT = repo_path(
    "code/src/tfm_pe/pipelines/unified_data/configs/data_contract_v1.yaml"
)
FEATURE_REGISTRY = repo_path(
    "code/src/tfm_pe/pipelines/unified_data/configs/feature_registry_v1.yaml"
)
DATA_DICTIONARY = repo_path(
    "code/src/tfm_pe/pipelines/unified_data/configs/data_dictionary_v1.yaml"
)
WANGHEYI_AUDIT = repo_path(
    "项目文档/数据核验/unified-v1.1-20260811/audit_results_after_repair.json"
)
CROSS_LIT_64 = repo_path(
    "干实验/域适配与迁移/cross_literature_calibration/results/real_batched_64shot_7gpu_20260910"
)
FORMAL_V1 = repo_path(
    "干实验/预测与排序/hek293t_cross_cell_adaptation/reports/formal_v1"
)
OPTIPRIME_179 = repo_path(
    "干实验/主动学习/cheap_to_expensive_optimization/results/tabpfn3_full179_20260910"
)
A549_REPLAY = repo_path(
    "干实验/主动学习/cheap_to_expensive_replay/results/a549_pe2max_interval_20260910"
)
SOUSA_REPLAY = repo_path(
    "干实验/主动学习/sousa_cftr_replay/results/sousa_hek_to_16hbe_20260910"
)
CFTR_OPT = repo_path(
    "干实验/主动学习/cheap_to_expensive_optimization/results/cftr_f508del"
)
CHEAP_OPT_DATA = repo_path(
    "干实验/主动学习/cheap_to_expensive_optimization/data.py"
)
