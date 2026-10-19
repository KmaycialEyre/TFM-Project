"""Unify TFM test package initialization.
Configures sys.path so tests can import unify_tfm and tfm_pe modules directly.
"""

from pathlib import Path
import sys

_PROJECT_DIR = Path(__file__).resolve().parents[1]
_REPO_ROOT = Path(__file__).resolve().parents[3]
_UNIFY_SRC = _PROJECT_DIR / "src"
_ROOT_SRC = _REPO_ROOT / "src"

if str(_UNIFY_SRC) not in sys.path:
    sys.path.insert(0, str(_UNIFY_SRC))
if str(_ROOT_SRC) not in sys.path:
    sys.path.insert(0, str(_ROOT_SRC))
