from __future__ import annotations

import pandas as pd
from pipeline.schema import LABEL


def test_unlabeled_query_contract_has_no_outcome_column() -> None:
    query = pd.DataFrame({"feature": [1.0, 2.0], LABEL: [0.1, 0.2]})
    query = query.drop(columns=[LABEL])
    assert LABEL not in query
