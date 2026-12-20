"""Core data-quality checks. Each check returns a list of Issue objects."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

import pandas as pd

SEVERITY_ORDER = {"info": 0, "warn": 1, "error": 2}


@dataclass
class Issue:
    severity: str  # "info" | "warn" | "error"
    check: str
    column: Optional[str]
    message: str


def check_dataframe(
    df: pd.DataFrame,
    key: Optional[List[str]] = None,
    max_null_pct: float = 20.0,
    outlier_iqr: float = 3.0,
) -> List[Issue]:
    """Run all checks on a DataFrame and return a list of issues."""
    issues: List[Issue] = []

    if df.empty:
        return [Issue("error", "empty", None, "Dataset has no rows.")]

    # Key column checks
    if key:
        missing = [k for k in key if k not in df.columns]
        if missing:
            issues.append(Issue("error", "key_missing", None, f"Key column(s) not found: {missing}"))
        else:
            nulls = int(df[key].isna().any(axis=1).sum())
            if nulls:
                issues.append(Issue("error", "key_null", ",".join(key), f"{nulls} row(s) have a null key."))
            dups = int(df.duplicated(subset=key, keep=False).sum())
            if dups:
                issues.append(Issue("error", "key_duplicate", ",".join(key), f"{dups} row(s) share a non-unique key."))

    # Fully duplicated rows
    full_dups = int(df.duplicated().sum())
    if full_dups:
        issues.append(Issue("warn", "duplicate_rows", None, f"{full_dups} fully duplicated row(s)."))

    for col in df.columns:
        s = df[col]
        null_pct = s.isna().mean() * 100

        if null_pct == 100:
            issues.append(Issue("error", "all_null", col, "Column is entirely null."))
            continue
        if null_pct > max_null_pct:
            issues.append(Issue("warn", "high_nulls", col, f"{null_pct:.1f}% null (limit {max_null_pct:g}%)."))

        non_null = s.dropna()
        if non_null.nunique() == 1 and len(df) > 1:
            issues.append(Issue("info", "constant", col, f"Constant column (always {non_null.iloc[0]!r})."))

        if pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s):
            strs = non_null[non_null.map(lambda v: isinstance(v, str))]
            ws = int((strs != strs.str.strip()).sum())
            if ws:
                issues.append(Issue("warn", "whitespace", col, f"{ws} value(s) with leading/trailing whitespace."))
            types = non_null.map(lambda v: type(v).__name__).nunique()
            if types > 1:
                issues.append(Issue("warn", "mixed_types", col, "Column contains mixed value types."))
            # Numbers stored as text
            if len(strs) and pd.to_numeric(strs, errors="coerce").notna().mean() > 0.9:
                issues.append(Issue("info", "numeric_as_text", col, "Looks numeric but is stored as text."))

        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s) and len(non_null) >= 4:
            q1, q3 = non_null.quantile(0.25), non_null.quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                lo, hi = q1 - outlier_iqr * iqr, q3 + outlier_iqr * iqr
                n_out = int(((non_null < lo) | (non_null > hi)).sum())
                if n_out:
                    issues.append(Issue("warn", "outliers", col, f"{n_out} extreme outlier(s) outside [{lo:.4g}, {hi:.4g}]."))

    return issues


def _markdown_cell(value: object) -> str:
    text = re.sub(r"\r\n?|\n", " ", str(value))
    # Keep any literal backslashes immediately before the escaped table delimiter.
    return re.sub(r"(?<!\\)(\\*)\|", lambda match: match[1] * 2 + r"\|", text)


def to_markdown(df: pd.DataFrame, issues: List[Issue], source: str = "dataset") -> str:
    """Render a Markdown report."""
    lines = [
        f"# Data quality report: {source}",
        "",
        f"- Rows: **{len(df):,}**",
        f"- Columns: **{df.shape[1]}**",
        f"- Issues: **{len(issues)}**",
        "",
    ]
    if not issues:
        lines.append("No issues found.")
        return "\n".join(lines)
    lines += ["| Severity | Check | Column | Details |", "|---|---|---|---|"]
    for i in sorted(issues, key=lambda x: -SEVERITY_ORDER[x.severity]):
        column = _markdown_cell(i.column or "-")
        details = _markdown_cell(i.message)
        lines.append(f"| {i.severity} | {i.check} | {column} | {details} |")
    return "\n".join(lines)
