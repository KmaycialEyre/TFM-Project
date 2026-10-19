from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import zipfile
from pathlib import Path

import sys
from pathlib import Path
_REPO_ROOT = REPOSITORY_ROOT
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
import tests
import pytest

from tfm_pe.assets import safe_extract_zip


def test_safe_extract_zip_rejects_parent_traversal(tmp_path: Path) -> None:
    archive = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("../escape.txt", "blocked")

    with pytest.raises(ValueError, match="Unsafe ZIP path"):
        safe_extract_zip(archive, tmp_path / "output")
