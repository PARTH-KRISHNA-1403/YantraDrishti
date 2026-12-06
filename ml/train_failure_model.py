"""Train the leakage-safe Random Forest failure-risk classifier on CWRU."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

from ml.preprocess import (
    CATEGORICAL_FEATURES,
    EXCLUDED_COLUMNS,
    MODEL_FEATURES,
    NUMERIC_FEATURES,
    RANDOM_STATE,
    RISK_BAND_THRESHOLDS,
    assign_risk_band,
    build_classifier_preprocessor,
    load_and_split_data,
    normalize_raw_features,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "failure_classifier.joblib"
META_PATH = ARTIFACTS_DIR / "failure_model_meta.json"

MODEL_NAME = "cwru_random_forest_failure_classifier"
MODEL_VERSION = "2.0.0"


def train_failure_model() -> dict:
    """Fit the Random Forest pipeline on the stratified training split and save artifacts."""
    X_train, _, y_train, _ = load_and_split_data(save_processed=True)

    pipeline = Pipeline(
        steps=[
            ("preprocessor", build_classifier_preprocessor()),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=200,
                    max_depth=None,
                    min_samples_leaf=2,
                    class_weight="balanced",
                    random_state=RANDOM_STATE,
                    n_jobs=1,
                ),
            ),
        ]
    )

    pipeline.fit(X_train, y_train)

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)

    metadata = {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "random_state": RANDOM_STATE,
        "train_rows": int(len(X_train)),
        "train_positive_count": int(y_train.sum()),
        "features": MODEL_FEATURES,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "excluded_leakage_and_id_columns": EXCLUDED_COLUMNS,
        "class_weight": "balanced",
        "risk_band_thresholds": RISK_BAND_THRESHOLDS,
        "disclaimer": (
            "Dataset-trained failure-risk estimate on CWRU Normal Baseline Prepared v2 data; "
            "not a calibrated real-world probability or breakdown guarantee."
        ),
    }
    META_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def predict_failure_risk(
    readings: dict,
    model_path: Path = MODEL_PATH,
) -> dict:
    """Validate input features and return a structured failure-risk prediction."""
    if not model_path.exists():
        raise FileNotFoundError(
            f"Failure model artifact not found at {model_path}. Run ml/train_failure_model.py first."
        )

    missing = [col for col in NUMERIC_FEATURES if col not in readings]
    if missing:
        raise ValueError(f"Missing required numeric features: {missing}")

    row = {col: float(readings[col]) for col in NUMERIC_FEATURES}
    if any(row[col] > 1.5 for col in NUMERIC_FEATURES):
        row = normalize_raw_features(row)
    product_type = str(readings.get("Type", "M")).upper()
    if product_type not in {"L", "M", "H"}:
        raise ValueError(f"Invalid product Type '{product_type}'; expected one of L, M, H.")
    row["Type"] = product_type

    input_df = pd.DataFrame([row], columns=MODEL_FEATURES)
    pipeline: Pipeline = joblib.load(model_path)

    predicted_class = int(pipeline.predict(input_df)[0])
    risk_score = float(pipeline.predict_proba(input_df)[0, 1])

    return {
        "predicted_class": predicted_class,
        "failure_risk_score": round(risk_score, 4),
        "risk_band": assign_risk_band(risk_score),
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "estimate_label": "dataset-trained failure-risk estimate",
    }


def main() -> None:
    meta = train_failure_model()
    print("=== Trained Random Forest Failure Classifier ===")
    print(f"Model: {meta['model_name']} v{meta['model_version']}")
    print(f"Train rows: {meta['train_rows']} (positives: {meta['train_positive_count']})")
    print(f"Features: {meta['features']}")
    print(f"Saved model to {MODEL_PATH}")
    print(f"Saved metadata to {META_PATH}")


if __name__ == "__main__":
    main()
