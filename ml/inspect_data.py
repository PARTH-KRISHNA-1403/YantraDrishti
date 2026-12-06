"""Inspect and validate the CWRU Normal Baseline Prepared v2 dataset."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "cwru_normal_baseline_prepared-v2.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "dataset_inspection.json"

EXPECTED_COLUMNS = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
    "Type",
    "Machine failure",
]


def inspect_dataset(data_path: Path = RAW_DATA_PATH) -> dict:
    """Load, validate, and summarize the CWRU dataset."""
    if not data_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {data_path}. Place cwru_normal_baseline_prepared-v2.csv in data/raw/."
        )

    df = pd.read_csv(data_path)
    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    extra_cols = [c for c in df.columns if c not in EXPECTED_COLUMNS]

    if missing_cols:
        raise ValueError(f"Missing expected columns: {missing_cols}")

    target_counts = df["Machine failure"].value_counts().sort_index().to_dict()
    numeric_cols = [
        "Air temperature [K]",
        "Process temperature [K]",
        "Rotational speed [rpm]",
        "Torque [Nm]",
        "Tool wear [min]",
    ]
    numeric_summary = df[numeric_cols].describe().round(4).to_dict()

    return {
        "dataset_path": str(data_path.relative_to(PROJECT_ROOT)),
        "row_count": int(df.shape[0]),
        "column_count": int(df.shape[1]),
        "columns": list(df.columns),
        "extra_columns": extra_cols,
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values": {col: int(cnt) for col, cnt in df.isna().sum().items()},
        "duplicate_rows": int(df.duplicated().sum()),
        "product_type_counts": {str(k): int(v) for k, v in df["Type"].value_counts().items()},
        "target_column": "Machine failure",
        "target_distribution": {str(k): int(v) for k, v in target_counts.items()},
        "failure_rate_pct": round(float(df["Machine failure"].mean() * 100), 3),
        "numeric_feature_summary": numeric_summary,
    }


def main() -> None:
    summary = inspect_dataset()
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== CWRU Normal Baseline Prepared v2 Dataset Inspection ===")
    print(f"Rows: {summary['row_count']} | Columns: {summary['column_count']}")
    print(f"Duplicates: {summary['duplicate_rows']}")
    print(
        f"Target ('Machine failure') distribution: {summary['target_distribution']} "
        f"({summary['failure_rate_pct']}% positive)"
    )
    print(f"Product Type counts: {summary['product_type_counts']}")
    print(f"Saved inspection report to {REPORT_PATH}")


if __name__ == "__main__":
    main()
