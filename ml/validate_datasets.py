"""Dataset validation and reporting script for TrustPay.

Validates data/raw/creditcard.csv against the expected ULB Credit Card Fraud
Detection schema, checks dimensions, class counts, missing values, and
duplicate rows, and writes JSON + Markdown validation reports.

Uses Python's standard library (csv, statistics) so it runs reliably even in
environments where compiled .pyd extensions are restricted by Application Control.
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = REPO_ROOT / "data" / "raw" / "creditcard.csv"
REPORT_DIR = REPO_ROOT / "data" / "reports"
REPORT_JSON = REPORT_DIR / "creditcard_validation_report.json"
REPORT_MD = REPORT_DIR / "creditcard_validation_report.md"

EXPECTED_COLUMNS = ["Time", *[f"V{i}" for i in range(1, 29)], "Amount", "Class"]


def validate_creditcard_csv(csv_path: Path = RAW_CSV) -> dict:
    if not csv_path.exists():
        raise FileNotFoundError(f"Primary dataset not found at {csv_path}")

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        try:
            actual_columns = next(reader)
        except StopIteration as exc:
            raise ValueError(f"Dataset file {csv_path} is empty.") from exc

        missing_columns = [col for col in EXPECTED_COLUMNS if col not in actual_columns]
        extra_columns = [col for col in actual_columns if col not in EXPECTED_COLUMNS]
        if missing_columns:
            raise ValueError(f"Missing expected columns: {missing_columns}")

        col_count = len(actual_columns)
        amount_idx = actual_columns.index("Amount")
        class_idx = actual_columns.index("Class")

        row_count = 0
        genuine_count = 0
        fraud_count = 0
        missing_values_total = 0
        missing_by_column: dict[str, int] = {}
        seen_rows: set[tuple[str, ...]] = set()
        duplicate_rows = 0
        amounts: list[float] = []

        for row in reader:
            row_count += 1
            row_tuple = tuple(row)
            if row_tuple in seen_rows:
                duplicate_rows += 1
            else:
                seen_rows.add(row_tuple)

            for idx, val in enumerate(row):
                if val == "" or val.lower() in {"na", "nan", "null"}:
                    missing_values_total += 1
                    col_name = actual_columns[idx] if idx < col_count else f"col_{idx}"
                    missing_by_column[col_name] = missing_by_column.get(col_name, 0) + 1

            amounts.append(float(row[amount_idx]))
            cls_val = int(float(row[class_idx]))
            if cls_val == 0:
                genuine_count += 1
            elif cls_val == 1:
                fraud_count += 1

    fraud_rate_pct = round((fraud_count / row_count) * 100, 4) if row_count else 0.0

    report = {
        "dataset_name": "ULB Credit Card Fraud Detection",
        "source": "https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud",
        "license": "Database Contents License (DbCL) v1.0",
        "file_path": str(csv_path.relative_to(REPO_ROOT)).replace("\\", "/"),
        "file_size_bytes": csv_path.stat().st_size,
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dimensions": {"rows": row_count, "columns": col_count},
        "columns_match_expected": actual_columns == EXPECTED_COLUMNS,
        "missing_columns": missing_columns,
        "extra_columns": extra_columns,
        "columns": actual_columns,
        "class_distribution": {
            "genuine_0": genuine_count,
            "fraud_1": fraud_count,
            "fraud_rate_percent": fraud_rate_pct,
        },
        "missing_values_total": missing_values_total,
        "missing_by_column": missing_by_column,
        "duplicate_rows": duplicate_rows,
        "amount_summary": {
            "min": min(amounts) if amounts else 0.0,
            "max": max(amounts) if amounts else 0.0,
            "mean": round(statistics.fmean(amounts), 4) if amounts else 0.0,
            "median": statistics.median(amounts) if amounts else 0.0,
        },
        "validation_passed": (
            not missing_columns
            and not extra_columns
            and missing_values_total == 0
            and row_count > 0
            and (genuine_count + fraud_count) == row_count
        ),
    }
    return report


def write_reports(report: dict) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_lines = [
        "# Credit Card Fraud Dataset Validation Report",
        "",
        f"- **Dataset:** {report['dataset_name']}",
        f"- **Source:** {report['source']}",
        f"- **License:** {report['license']}",
        f"- **File:** `{report['file_path']}` ({report['file_size_bytes']:,} bytes)",
        f"- **Validated At (UTC):** {report['validated_at_utc']}",
        f"- **Validation Passed:** `{report['validation_passed']}`",
        "",
        "## Dimensions & Schema",
        f"- **Rows:** {report['dimensions']['rows']:,}",
        f"- **Columns:** {report['dimensions']['columns']}",
        f"- **Exact Schema Match (`Time`, `V1`–`V28`, `Amount`, `Class`):** `{report['columns_match_expected']}`",
        "",
        "## Class Distribution",
        f"- **Genuine (`Class = 0`):** {report['class_distribution']['genuine_0']:,}",
        f"- **Fraud (`Class = 1`):** {report['class_distribution']['fraud_1']:,}",
        f"- **Fraud Rate:** {report['class_distribution']['fraud_rate_percent']}%",
        "",
        "## Data Quality",
        f"- **Missing Values (Total):** {report['missing_values_total']}",
        f"- **Duplicate Rows:** {report['duplicate_rows']:,}",
        "",
        "## Amount Summary",
        f"- **Min:** {report['amount_summary']['min']}",
        f"- **Median:** {report['amount_summary']['median']}",
        f"- **Mean:** {report['amount_summary']['mean']}",
        f"- **Max:** {report['amount_summary']['max']}",
        "",
    ]
    REPORT_MD.write_text("\n".join(md_lines), encoding="utf-8")


def main() -> int:
    try:
        report = validate_creditcard_csv()
        write_reports(report)
        print(json.dumps(report, indent=2))
        return 0 if report["validation_passed"] else 1
    except Exception as exc:
        print(f"[error] Dataset validation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
