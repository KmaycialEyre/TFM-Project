from tfm_pe.data.pridict2_prepare import forbidden_prediction_columns


def test_prediction_columns_are_detected() -> None:
    columns = [
        "PBSlength",
        "PRIDICT2_0_editing_Score_deep_HEK_mean5fold",
        "ePRIDICT_prediction_full",
        "base_90k_score",
    ]
    assert forbidden_prediction_columns(columns) == columns[1:]
