import pandas as pd
from dqcheck import check_dataframe


def checks(issues):
    return {i.check for i in issues}


def test_clean_data_has_no_errors():
    df = pd.DataFrame({"id": [1, 2, 3, 4], "v": [10, 11, 12, 13]})
    assert not [i for i in check_dataframe(df, key=["id"]) if i.severity != "info"]


def test_duplicate_and_null_key():
    df = pd.DataFrame({"id": [1, 1, None], "v": [1, 2, 3]})
    c = checks(check_dataframe(df, key=["id"]))
    assert {"key_null", "key_duplicate"} <= c


def test_high_nulls_and_all_null():
    df = pd.DataFrame({"a": [None, None, None, 1], "b": [None] * 4})
    c = checks(check_dataframe(df))
    assert {"high_nulls", "all_null"} <= c


def test_high_nulls_only_above_threshold():
    df = pd.DataFrame({"id": [1, 2, 3, 4, 5], "amount": [10, 20, None, 40, 50]})

    at_limit = check_dataframe(df, max_null_pct=20)
    assert "high_nulls" not in checks(at_limit)

    above_limit = check_dataframe(df, max_null_pct=19)
    assert [i.column for i in above_limit if i.check == "high_nulls"] == ["amount"]


def test_whitespace_and_numeric_text():
    df = pd.DataFrame({"a": [" x", "y", "z"], "n": ["1", "2", "3"]})
    c = checks(check_dataframe(df))
    assert {"whitespace", "numeric_as_text"} <= c


def test_outliers():
    df = pd.DataFrame({"v": [10, 11, 10, 12, 11, 10, 9999]})
    assert "outliers" in checks(check_dataframe(df))


def test_empty():
    assert checks(check_dataframe(pd.DataFrame())) == {"empty"}
