"""Unify TFM test package initialization.
Configures sys.path so tests can import unify_tfm and tfm_pe modules directly.
"""

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path
import sys

_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_REPO_ROOT = REPOSITORY_ROOT
_UNIFY_SRC = _PROJECT_DIR / "src"
_ROOT_SRC = _REPO_ROOT / 'code/src'

if str(_UNIFY_SRC) not in sys.path:
    sys.path.insert(0, str(_UNIFY_SRC))
if str(_ROOT_SRC) not in sys.path:
    sys.path.insert(0, str(_ROOT_SRC))
