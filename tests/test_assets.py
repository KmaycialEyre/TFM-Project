from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from tfm_pe.assets import safe_extract_zip


def test_safe_extract_zip_rejects_parent_traversal(tmp_path: Path) -> None:
    archive = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("../escape.txt", "blocked")

    with pytest.raises(ValueError, match="Unsafe ZIP path"):
        safe_extract_zip(archive, tmp_path / "output")
