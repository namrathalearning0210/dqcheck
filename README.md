# dqcheck

[![CI](https://github.com/namrathalearning0210/dqcheck/actions/workflows/main.yml/badge.svg?branch=main)](https://github.com/namrathalearning0210/dqcheck/actions/workflows/main.yml) · [MIT license](LICENSE) · [Releases](https://github.com/namrathalearning0210/dqcheck/releases) · [Contribute](CONTRIBUTING.md)

**Check a CSV or Excel export before it reaches a dashboard.** Get a Markdown report for review and a process exit code for your pipeline. No configuration file required.

**[Try six examples in your browser](https://namrathalearning0210.github.io/dqcheck/)** · [Download and reproduce the checks](https://github.com/namrathalearning0210/dqcheck/blob/main/USE_CASES.md) · [Find a first contribution](https://github.com/namrathalearning0210/dqcheck/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22)

Start with [a duplicate order](https://namrathalearning0210.github.io/dqcheck/#orders) or [a missing supplier lot](https://namrathalearning0210.github.io/dqcheck/#lots). Switch to **Corrected** to see why the check passes. If dqcheck helps you catch a problem, star this repository to find it again.

## Catch a duplicate that looks like two sales

[Four sample orders](examples/orders.csv) contain a repeated order ID. The amounts differ, so every row looks unique. If the source promises one row per order, the key check catches the problem.

| Order ID | Region | Amount |
| --- | --- | ---: |
| 1001 | North | 120 |
| **1002** | South | **70** |
| **1002** | South | **90** |
| 1003 | West | 50 |

### Try it locally

Use Python 3.9+ in a virtual environment.

```bash
git clone https://github.com/namrathalearning0210/dqcheck.git
cd dqcheck
python -m pip install -e ".[excel]"
dqcheck examples/orders.csv --key order_id --output report.md
```

The first run intentionally exits with **1**. [View the generated report](examples/report.md).

| Severity | Check | Column | Details |
| --- | --- | --- | --- |
| error | key_duplicate | order_id | 2 row(s) share a non-unique key. |

In this synthetic example, the source confirms that the second 1002 belongs to order 1004. Run the [corrected file](examples/orders_corrected.csv) to see a clean report and exit code **0**.

```bash
dqcheck examples/orders_corrected.csv --key order_id
```

If each order has multiple lines, use a composite key such as `--key order_id,line_id`. Always confirm what a row represents before changing source data.

## Choose what stops a pipeline

| Flag | Behavior after a successful scan |
| --- | --- |
| `--fail-on error` | Default. Exit 1 for an error. |
| `--fail-on warn` | Exit 1 for a warning or an error. |
| `--fail-on never` | Report findings and exit 0. |

**Errors** include empty datasets, missing or non-unique keys, null keys and entirely null columns. **Warnings** include duplicated rows, excessive missing values, whitespace, mixed types and numeric outliers. **Info** highlights constants and numeric-looking text.

```bash
dqcheck sales.xlsx --max-null-pct 10 --fail-on warn --output report.md
```

For CSV alone, install with `python -m pip install -e .`. Excel support adds openpyxl for .xlsx files.

If the input file is missing, dqcheck prints the path to stderr and exits with code 2 without writing a report. This also applies with `--fail-on never`, which only affects completed scans.

## Use in GitHub Actions

After checkout and Python setup, add these steps to a job that has access to your export. Replace the sample path and key with your own.

```yaml
- run: python -m pip install git+https://github.com/namrathalearning0210/dqcheck.git@v0.1.0
- run: dqcheck data/orders.csv --key order_id --fail-on warn
```

Reports can include column names, file paths and constant values. Keep private data out of public CI logs and issue reports.

## Use from Python

```python
import pandas as pd
from dqcheck import check_dataframe, to_markdown

orders = pd.read_csv("examples/orders.csv")
issues = check_dataframe(orders, key=["order_id"])
print(to_markdown(orders, issues, "orders.csv"))
```

## Contribute

[Run the tests and report a reproducible issue](CONTRIBUTING.md). Useful examples include a check that missed a bad row or flagged a valid one. Use synthetic data.

### Roadmap

- Compare schemas between two exports.
- Export an HTML report.
- Configure custom rules in YAML.
- Check SQL Server and PostgreSQL tables.
