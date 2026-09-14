import sys
from pathlib import Path
_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
import tests

from tfm_pe.paths import DATA_ROOT, REPOSITORY_ROOT, WANGHEYI_WORKSPACE


def test_collaboration_layout_paths() -> None:
    assert DATA_ROOT == REPOSITORY_ROOT / "data"
    assert WANGHEYI_WORKSPACE == REPOSITORY_ROOT / "workspace" / "wangheyi"
    assert (DATA_ROOT / "metadata.md").is_file()
    assert (WANGHEYI_WORKSPACE / "configs" / "splits.yaml").is_file()
