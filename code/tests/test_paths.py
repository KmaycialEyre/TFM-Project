
from tfm_pe.paths import REPOSITORY_ROOT
import sys
from pathlib import Path
_REPO_ROOT = REPOSITORY_ROOT
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
import tests

from tfm_pe.paths import DATA_ROOT, REPOSITORY_ROOT, CONFIG_ROOT


def test_collaboration_layout_paths() -> None:
    assert DATA_ROOT == REPOSITORY_ROOT / "data"
    assert CONFIG_ROOT == REPOSITORY_ROOT / "code/configs"
    assert (DATA_ROOT / "metadata.md").is_file()
    assert (CONFIG_ROOT / "splits.yaml").is_file()


def test_path_environment_overrides_are_respected(tmp_path):
    import json
    import os
    import subprocess
    env = dict(os.environ, TFM_REPOSITORY_ROOT=str(tmp_path),
               TFM_DATA_ROOT=str(tmp_path / 'inputs'),
               TFM_CONFIG_ROOT=str(tmp_path / 'settings'))
    result = subprocess.check_output([
        sys.executable, '-c',
        'import json; from tfm_pe.paths import REPOSITORY_ROOT, DATA_ROOT, CONFIG_ROOT; '
        'print(json.dumps(list(map(str, (REPOSITORY_ROOT, DATA_ROOT, CONFIG_ROOT)))))'
    ], env=env, cwd=tmp_path, text=True)
    assert json.loads(result) == [str(tmp_path), str(tmp_path / 'inputs'), str(tmp_path / 'settings')]
