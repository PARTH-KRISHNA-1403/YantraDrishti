"""Train the Isolation Forest anomaly detector on CWRU non-failure training rows."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline

from ml.preprocess import (
    NUMERIC_FEATURES,
    RANDOM_STATE,
    build_anomaly_preprocessor,
    load_and_split_data,
    normalize_raw_features,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "anomaly_detector.joblib"
META_PATH = ARTIFACTS_DIR / "anomaly_model_meta.json"

MODEL_NAME = "cwru_isolation_forest_anomaly_detector"
MODEL_VERSION = "2.0.0"
ANOMALY_SCORE_THRESHOLD = 0.0
CONTAMINATION = 0.035


def train_anomaly_model() -> dict:
    """Fit Isolation Forest on non-failure training rows and save artifacts."""
    X_train, _, y_train, _ = load_and_split_data(save_processed=True)

    # Baseline normal subset: majority/non-failure rows from the training split only.
    X_train_normal = X_train.loc[y_train == 0, NUMERIC_FEATURES].copy()

    pipeline = Pipeline(
        steps=[
            ("preprocessor", build_anomaly_preprocessor()),
            (
                "detector",
                IsolationForest(
                    n_estimators=200,
                    contamination=CONTAMINATION,
                    random_state=RANDOM_STATE,
                    n_jobs=1,
                ),
            ),
        ]
    )

    pipeline.fit(X_train_normal)

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)

    metadata = {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "random_state": RANDOM_STATE,
        "normal_subset_definition": (
            "Training-split rows where Machine failure == 0. "
            "Note: absence of the dataset failure label is a practical baseline, "
            "not a guarantee that every row represents ideal operation."
        ),
        "train_normal_rows": int(len(X_train_normal)),
        "feature_order": NUMERIC_FEATURES,
        "contamination": CONTAMINATION,
        "score_threshold": ANOMALY_SCORE_THRESHOLD,
        "score_direction_and_interpretation": (
            "Uses scikit-learn decision_function: negative values (< 0.0) indicate "
            "anomalous operating conditions (predict == -1); values >= 0.0 indicate "
            "inliers/normal operating conditions (predict == 1). Lower scores are more anomalous."
        ),
        "disclaimer": (
            "Anomaly detection flags unusual sensor combinations relative to training baselines; "
            "not every anomaly is a machine failure and not every failure will be flagged."
        ),
    }
    META_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def detect_anomaly(
    readings: dict,
    model_path: Path = MODEL_PATH,
) -> dict:
    """Validate numeric features and return anomaly flag and score."""
    if not model_path.exists():
        raise FileNotFoundError(
            f"Anomaly model artifact not found at {model_path}. Run ml/train_anomaly_model.py first."
        )

    missing = [col for col in NUMERIC_FEATURES if col not in readings]
    if missing:
        raise ValueError(f"Missing required numeric features: {missing}")

    row = {col: float(readings[col]) for col in NUMERIC_FEATURES}
    if any(row[col] > 1.5 for col in NUMERIC_FEATURES):
        row = normalize_raw_features(row)
    input_df = pd.DataFrame([row], columns=NUMERIC_FEATURES)
    pipeline: Pipeline = joblib.load(model_path)

    raw_pred = int(pipeline.predict(input_df)[0])  # -1 = anomaly, 1 = normal
    score = float(pipeline.decision_function(input_df)[0])

    return {
        "is_anomaly": raw_pred == -1,
        "anomaly_score": round(score, 4),
        "score_threshold": ANOMALY_SCORE_THRESHOLD,
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
    }


def main() -> None:
    meta = train_anomaly_model()
    print("=== Trained Isolation Forest Anomaly Detector ===")
    print(f"Model: {meta['model_name']} v{meta['model_version']}")
    print(f"Normal training rows: {meta['train_normal_rows']}")
    print(f"Feature order: {meta['feature_order']}")
    print(f"Saved model to {MODEL_PATH}")
    print(f"Saved metadata to {META_PATH}")


if __name__ == "__main__":
    main()
