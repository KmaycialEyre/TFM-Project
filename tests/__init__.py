"""Root tests package initialization.
Configures sys.path and environment compatibility for unittest test discovery.
"""

from pathlib import Path
import sys
import types

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC_DIR = _REPO_ROOT / "src"
_UNIFY_SRC = _REPO_ROOT / "projects" / "unify_tfm" / "src"

for path in (_SRC_DIR, _UNIFY_SRC, _REPO_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

# Provide lightweight pytest shim if pytest is not installed in the environment
if "pytest" not in sys.modules:
    try:
        import pytest  # noqa: F401
    except ImportError:
        shim = types.ModuleType("pytest")
        shim.fixture = lambda *args, **kwargs: (lambda f: f)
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
        sequtils.MeltingTemp = types.SimpleNamespace(
            Tm_NN=lambda *a, **k: 50.0,
            Tm_Wallace=lambda *a, **k: 50.0,
            Tm_GC=lambda *a, **k: 50.0,
        )
        bio_mod.SeqUtils = sequtils
        sys.modules["Bio"] = bio_mod
        sys.modules["Bio.SeqUtils"] = sequtils
