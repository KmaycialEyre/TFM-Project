"""Test resource requirements: keep optional real-model checks explicit and offline."""
import inspect
import os
from pathlib import Path
import pytest
from tfm_pe.paths import DATA_ROOT


def pytest_collection_modifyitems(config, items):
    for item in items:
        if '/unify_tfm/' not in str(item.path):
            continue
        try:
            source = inspect.getsource(item.obj)
            setup = getattr(item.cls, 'setUp', None) if item.cls else None
            if setup:
                source += inspect.getsource(setup)
        except (TypeError, OSError):
            continue
        for loader, filename in [('load_optiprime', 'optiprime_libmmr_paired.parquet'),
                                 ('load_pridict2', 'pridict2_paired.parquet')]:
            if (loader in source or (item.name == 'test_dispatch_optiprime' and loader == 'load_optiprime') or (item.name == 'test_dispatch_pridict2' and loader == 'load_pridict2')) and not (DATA_ROOT / 'expensive_cell_pe/interim' / filename).is_file():
                item.add_marker(pytest.mark.skip(reason=f'Optional historical input is not available: {filename}'))
        if (item.name in {'test_evaluate_model_all_methods', 'test_run_benchmark_dry_run'} or 'TabPFNWithMarkers(' in source or
                ('evaluate_model(' in source and ('tabpfn' in source or 'unify_next_gen' in source))):
            item.add_marker(pytest.mark.model_integration)
            if os.environ.get('TFM_RUN_MODEL_TESTS') != '1':
                item.add_marker(pytest.mark.skip(reason='Real TabPFN weights required; set TFM_RUN_MODEL_TESTS=1 to opt in'))
