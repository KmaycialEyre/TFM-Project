from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
from pathlib import Path

EXPERIMENT_ROOT = (REPOSITORY_ROOT / '干实验/可解释性/tabpfn_feature_mechanism')
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))
