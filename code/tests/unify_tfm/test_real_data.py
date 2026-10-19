import numpy as np
import pandas as pd

from unify_tfm.datasets.optiprime import GROUP, split_groups


def test_locus_split_is_disjoint_and_independent_of_outcomes():
    frame = pd.DataFrame({GROUP: np.repeat(list('ABCDEFGH'), 7), 'target_percent': np.arange(56)})
    train, test = split_groups(frame, 42)
    assert not set(frame.iloc[train][GROUP]) & set(frame.iloc[test][GROUP])
    assert set(train) | set(test) == set(range(len(frame)))
    frame['target_percent'] *= -123
    same_train, same_test = split_groups(frame, 42)
    np.testing.assert_array_equal(train, same_train)
    np.testing.assert_array_equal(test, same_test)
