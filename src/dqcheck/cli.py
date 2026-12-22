from __future__ import annotations

import argparse
import sys

import pandas as pd

from .core import SEVERITY_ORDER, check_dataframe, to_markdown


def _load(path: str) -> pd.DataFrame:
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    return pd.read_csv(path)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="dqcheck", description="Data-quality checks for CSV/Excel files.")
    p.add_argument("file", help="Path to a .csv or .xlsx file")
    p.add_argument("--key", help="Comma-separated key column(s) that must be unique and non-null")
    p.add_argument("--max-null-pct", type=float, default=20.0, help="Warn above this null %% per column (default 20)")
    p.add_argument("--outlier-iqr", type=float, default=3.0, help="IQR multiplier for outliers (default 3)")
    p.add_argument("--fail-on", choices=["warn", "error", "never"], default="error",
                   help="Exit with code 1 at this severity or above (default: error)")
    p.add_argument("--output", help="Write the Markdown report to this file")
    args = p.parse_args(argv)

    try:
        df = _load(args.file)
    except FileNotFoundError:
        print(f"dqcheck: File not found: {args.file}", file=sys.stderr)
        return 2
    key = [k.strip() for k in args.key.split(",")] if args.key else None
    issues = check_dataframe(df, key=key, max_null_pct=args.max_null_pct, outlier_iqr=args.outlier_iqr)
    report = to_markdown(df, issues, source=args.file)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
    print(report)

    if args.fail_on != "never":
        threshold = SEVERITY_ORDER[args.fail_on]
        if any(SEVERITY_ORDER[i.severity] >= threshold for i in issues):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
