import pandas as pd
from dqcheck import check_dataframe, to_markdown
from dqcheck.core import Issue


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


def test_whitespace_and_numeric_text():
    df = pd.DataFrame({"a": [" x", "y", "z"], "n": ["1", "2", "3"]})
    c = checks(check_dataframe(df))
    assert {"whitespace", "numeric_as_text"} <= c


def test_outliers():
    df = pd.DataFrame({"v": [10, 11, 10, 12, 11, 10, 9999]})
    assert "outliers" in checks(check_dataframe(df))


def test_empty():
    assert checks(check_dataframe(pd.DataFrame())) == {"empty"}


def test_markdown_keeps_multiline_findings_in_one_row():
    df = pd.DataFrame({"amount": [10, 20]})
    issue = Issue(
        "warn", "example", "cost|centre\r\n(USD)",
        "Expected north|south.\nFound west.\rCheck the label.",
    )

    report = to_markdown(df, [issue])

    table_body = report.split("|---|---|---|---|\n", 1)[1]
    assert table_body.splitlines() == [
        r"| warn | example | cost\|centre (USD) | Expected north\|south. Found west. Check the label. |"
    ]


def test_markdown_preserves_backslash_before_a_pipe():
    df = pd.DataFrame({r"cost\|centre": [10, 20]})
    issue = Issue("warn", "example", df.columns[0], "Check the column.")

    expected = r"| warn | example | cost\\\|centre | Check the column. |"
    assert expected in to_markdown(df, [issue]).splitlines()
