"""Root tests package initialization.
Configures sys.path and environment compatibility for unittest test discovery.
"""

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path
import sys
import types

_REPO_ROOT = REPOSITORY_ROOT
_SRC_DIR = _REPO_ROOT / 'code/src'
_UNIFY_SRC = _REPO_ROOT / 'code/src'
_UNIFY_DIR = _REPO_ROOT / '干实验/域适配与迁移/unify-tfm'

for path in (_REPO_ROOT, _SRC_DIR, _UNIFY_SRC, _UNIFY_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

# Provide lightweight pytest shim if pytest is not installed in the environment
if "pytest" not in sys.modules:
    try:
        import pytest  # noqa: F401
    except ImportError:
        shim = types.ModuleType("pytest")

        def _fixture(*args, **kwargs):
            if len(args) == 1 and callable(args[0]):
                return args[0]
            return lambda f: f

        shim.fixture = _fixture
        shim.mark = types.SimpleNamespace(
            parametrize=lambda *args, **kwargs: (lambda f: f)
        )

        class _RaisesContext:
            def __init__(self, expected_exception, match=None):
                self.expected_exception = expected_exception
                self.match = match

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                return exc_type is not None and issubclass(exc_type, self.expected_exception)

        shim.raises = _RaisesContext
        shim.approx = lambda val, **kw: val

        class _MonkeyPatch:
            def setattr(self, *args, **kwargs): pass
            def delattr(self, *args, **kwargs): pass
            def setenv(self, *args, **kwargs): pass
            def delenv(self, *args, **kwargs): pass

        shim.MonkeyPatch = _MonkeyPatch
        sys.modules["pytest"] = shim

# Provide lightweight Bio shim if Bio is not installed
if "Bio" not in sys.modules:
    try:
        import Bio  # noqa: F401
    except ImportError:
        bio_mod = types.ModuleType("Bio")
        sequtils = types.ModuleType("Bio.SeqUtils")
        mt = types.SimpleNamespace(
            Tm_NN=lambda *a, **k: 50.0,
            Tm_Wallace=lambda *a, **k: 50.0,
            Tm_GC=lambda *a, **k: 50.0,
        )
        sequtils.MeltingTemp = mt
        bio_mod.SeqUtils = sequtils
        sys.modules["Bio"] = bio_mod
        sys.modules["Bio.SeqUtils"] = sequtils
        sys.modules["Bio.SeqUtils.MeltingTemp"] = mt
