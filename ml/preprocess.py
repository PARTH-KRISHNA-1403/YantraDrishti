"""Leakage-safe preprocessing and deterministic train/test splitting for CWRU."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "cwru_normal_baseline_prepared-v2.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

RANDOM_STATE = 42
TEST_SIZE = 0.2

NUMERIC_FEATURES = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]
CATEGORICAL_FEATURES = ["Type"]
MODEL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
PRODUCT_TYPE_CATEGORIES = [["L", "M", "H"]]

TARGET_COLUMN = "Machine failure"

# Strictly excluded from model features to prevent target leakage and ID memorization.
EXCLUDED_COLUMNS = [
    "UDI",
    "Product ID",
    "Machine failure",
    "TWF",
    "HDF",
    "PWF",
    "OSF",
    "RNF",
]

# Documented risk band thresholds for the Random Forest failure-risk estimate.
RISK_BAND_THRESHOLDS = {
    "low_max": 0.25,     # score < 0.25 -> low
    "medium_max": 0.60,  # 0.25 <= score < 0.60 -> medium; >= 0.60 -> high
}

# Physical sensor min/max bounds used to normalize raw readings into [0, 1]
# for models trained on cwru_normal_baseline_prepared-v2.csv.
RAW_FEATURE_BOUNDS = {
    "Air temperature [K]": (295.3, 304.5),
    "Process temperature [K]": (305.7, 313.8),
    "Rotational speed [rpm]": (1168.0, 2886.0),
    "Torque [Nm]": (3.8, 76.6),
    "Tool wear [min]": (0.0, 253.0),
}


def normalize_raw_features(row: dict) -> dict:
    """Scale raw physical sensor readings into [0, 1] using RAW_FEATURE_BOUNDS."""
    scaled = dict(row)
    for col, (lo, hi) in RAW_FEATURE_BOUNDS.items():
        if col in scaled:
            val = float(scaled[col])
            scaled[col] = (val - lo) / (hi - lo)
    return scaled


def load_and_split_data(
    data_path: Path = RAW_DATA_PATH,
    save_processed: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Load CWRU dataset, drop excluded columns if present, and return a stratified split."""
    if not data_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {data_path}. Place cwru_normal_baseline_prepared-v2.csv in data/raw/."
        )

    df = pd.read_csv(data_path)
    required = set(MODEL_FEATURES + [TARGET_COLUMN])
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")

    # Assert no leakage columns remain in the feature matrix.
    X = df[MODEL_FEATURES].copy()
    for forbidden in EXCLUDED_COLUMNS:
        assert forbidden not in X.columns, f"Leakage/ID column {forbidden} found in features!"

    y = df[TARGET_COLUMN].astype(int).copy()

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    if save_processed:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        train_df = X_train.copy()
        train_df[TARGET_COLUMN] = y_train
        test_df = X_test.copy()
        test_df[TARGET_COLUMN] = y_test
        train_df.to_csv(PROCESSED_DIR / "train.csv", index=False)
        test_df.to_csv(PROCESSED_DIR / "test.csv", index=False)

    return X_train, X_test, y_train, y_test


def build_classifier_preprocessor() -> ColumnTransformer:
    """Build preprocessing pipeline for the Random Forest failure classifier."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(
                    categories=PRODUCT_TYPE_CATEGORIES,
                    handle_unknown="ignore",
                    sparse_output=False,
                ),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )


def build_anomaly_preprocessor() -> ColumnTransformer:
    """Build preprocessing pipeline for the Isolation Forest anomaly detector."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
        ],
        remainder="drop",
    )


def assign_risk_band(score: float) -> str:
    """Map a failure-risk score in [0, 1] to a documented risk band."""
    if score < RISK_BAND_THRESHOLDS["low_max"]:
        return "low"
    if score < RISK_BAND_THRESHOLDS["medium_max"]:
        return "medium"
    return "high"
