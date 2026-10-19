from __future__ import annotations

import numpy as np
import pytest
from inference import _scalar_audit_positions


def test_scalar_audit_covers_query_order_and_largest_old_disagreements() -> None:
    drift = np.asarray([0.0, 0.1, 0.2, 9.0, 0.4, 8.0, 0.6, 0.7])
    positions, reasons = _scalar_audit_positions(
        len(drift),
        drift,
        evenly_spaced=4,
        largest_historical_drift=2,
    )

    assert positions == [0, 2, 3, 4, 5, 7]
    assert reasons[0] == {"evenly_spaced"}
    assert reasons[3] == {"largest_historical_drift"}
    assert reasons[5] == {"largest_historical_drift"}


def test_scalar_audit_deduplicates_overlapping_reasons() -> None:
    positions, reasons = _scalar_audit_positions(
        3,
        np.asarray([0.0, 1.0, 2.0]),
        evenly_spaced=3,
        largest_historical_drift=1,
    )

    assert positions == [0, 1, 2]
    assert reasons[2] == {"evenly_spaced", "largest_historical_drift"}


def test_scalar_audit_rejects_misaligned_drift() -> None:
    with pytest.raises(ValueError, match="aligned"):
        _scalar_audit_positions(
            3,
            np.asarray([0.0, 1.0]),
            evenly_spaced=2,
            largest_historical_drift=1,
        )
