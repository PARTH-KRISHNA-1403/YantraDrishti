"""Model loading and inference service (loaded once at startup)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import pandas as pd

from backend.app.config import settings
from backend.app.schemas.prediction import (
    AnomalyOutput,
    FailureRiskOutput,
    PredictionResponse,
    SensorReadingsInput,
)
from ml.preprocess import normalize_raw_features

NUMERIC_FEATURE_COLUMNS = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]
CLASSIFIER_FEATURE_COLUMNS = NUMERIC_FEATURE_COLUMNS + ["Type"]

MISSING_MODEL_MESSAGE = (
    "Model not trained. Run `python -m ml.train_failure_model` and "
    "`python -m ml.train_anomaly_model` to generate artifacts."
)


def _assign_risk_band(score: float) -> str:
    if score < settings.RISK_LOW_MAX:
        return "low"
    if score < settings.RISK_MEDIUM_MAX:
        return "medium"
    return "high"


class ModelService:
    """Loads saved scikit-learn pipelines once and serves validated predictions."""

    def __init__(
        self,
        artifacts_dir: Optional[Path] = None,
        reports_dir: Optional[Path] = None,
    ) -> None:
        self.artifacts_dir = artifacts_dir or settings.ML_ARTIFACTS_DIR
        self.reports_dir = reports_dir or settings.REPORTS_DIR

        self.failure_pipeline = None
        self.anomaly_pipeline = None
        self.failure_meta: Optional[Dict[str, Any]] = None
        self.anomaly_meta: Optional[Dict[str, Any]] = None
        self.evaluation_report: Optional[Dict[str, Any]] = None
        self.load_error: Optional[str] = None

    def load(self) -> None:
        """Load persisted model pipelines and metadata if present."""
        failure_path = self.artifacts_dir / "failure_classifier.joblib"
        anomaly_path = self.artifacts_dir / "anomaly_detector.joblib"
        failure_meta_path = self.artifacts_dir / "failure_model_meta.json"
        anomaly_meta_path = self.artifacts_dir / "anomaly_model_meta.json"
        eval_report_path = self.reports_dir / "ml_evaluation_report.json"

        self.failure_pipeline = None
        self.anomaly_pipeline = None
        self.failure_meta = None
        self.anomaly_meta = None
        self.evaluation_report = None
        self.load_error = None

        if not failure_path.exists() or not anomaly_path.exists():
            self.load_error = MISSING_MODEL_MESSAGE
            return

        try:
            self.failure_pipeline = joblib.load(failure_path)
            self.anomaly_pipeline = joblib.load(anomaly_path)

            # Force single-threaded inference to avoid joblib/loky deadlocks inside async workers on Windows.
            if hasattr(self.failure_pipeline, "named_steps") and "classifier" in self.failure_pipeline.named_steps:
                self.failure_pipeline.named_steps["classifier"].n_jobs = 1
            if hasattr(self.anomaly_pipeline, "named_steps") and "detector" in self.anomaly_pipeline.named_steps:
                self.anomaly_pipeline.named_steps["detector"].n_jobs = 1

            if failure_meta_path.exists():
                self.failure_meta = json.loads(failure_meta_path.read_text(encoding="utf-8"))
            if anomaly_meta_path.exists():
                self.anomaly_meta = json.loads(anomaly_meta_path.read_text(encoding="utf-8"))
            if eval_report_path.exists():
                self.evaluation_report = json.loads(eval_report_path.read_text(encoding="utf-8"))
        except Exception as exc:  # pragma: no cover - defensive load guard
            self.failure_pipeline = None
            self.anomaly_pipeline = None
            self.load_error = f"Failed to load ML artifacts: {exc}"

    @property
    def models_loaded(self) -> bool:
        return self.failure_pipeline is not None and self.anomaly_pipeline is not None

    @property
    def status_message(self) -> str:
        if self.models_loaded:
            return "Models loaded and ready."
        return self.load_error or MISSING_MODEL_MESSAGE

    def _is_normalized_model(self) -> bool:
        f_name = str((self.failure_meta or {}).get("model_name", "")).lower()
        return "cwru" in f_name or "normalized" in f_name

    def _to_dataframe(self, readings: SensorReadingsInput) -> pd.DataFrame:
        row = {
            "Air temperature [K]": readings.air_temperature_k,
            "Process temperature [K]": readings.process_temperature_k,
            "Rotational speed [rpm]": readings.rotational_speed_rpm,
            "Torque [Nm]": readings.torque_nm,
            "Tool wear [min]": readings.tool_wear_min,
            "Type": readings.product_type,
        }
        if self._is_normalized_model():
            row = normalize_raw_features(row)
        return pd.DataFrame([row], columns=CLASSIFIER_FEATURE_COLUMNS)

    def predict(self, readings: SensorReadingsInput) -> PredictionResponse:
        """Run both failure classifier and anomaly detector on validated readings."""
        if not self.models_loaded:
            msg = self.status_message
            return PredictionResponse(
                readings=readings,
                failure_classifier=FailureRiskOutput(models_loaded=False, status_message=msg),
                anomaly_detector=AnomalyOutput(models_loaded=False, status_message=msg),
            )

        df = self._to_dataframe(readings)
        pred_class = int(self.failure_pipeline.predict(df)[0])
        risk_score = round(float(self.failure_pipeline.predict_proba(df)[0, 1]), 4)
        risk_band = _assign_risk_band(risk_score)

        num_df = df[NUMERIC_FEATURE_COLUMNS]
        anom_pred = int(self.anomaly_pipeline.predict(num_df)[0])
        anom_score = round(float(self.anomaly_pipeline.decision_function(num_df)[0]), 4)

        f_name = (self.failure_meta or {}).get("model_name", "cwru_random_forest_failure_classifier")
        f_ver = (self.failure_meta or {}).get("model_version", "2.0.0")
        a_name = (self.anomaly_meta or {}).get("model_name", "cwru_isolation_forest_anomaly_detector")
        a_ver = (self.anomaly_meta or {}).get("model_version", "2.0.0")
        a_thresh = float((self.anomaly_meta or {}).get("score_threshold", 0.0))

        return PredictionResponse(
            readings=readings,
            failure_classifier=FailureRiskOutput(
                models_loaded=True,
                status_message="OK",
                predicted_class=pred_class,
                failure_risk_score=risk_score,
                risk_band=risk_band,
                model_name=f_name,
                model_version=f_ver,
            ),
            anomaly_detector=AnomalyOutput(
                models_loaded=True,
                status_message="OK",
                is_anomaly=(anom_pred == -1),
                anomaly_score=anom_score,
                score_threshold=a_thresh,
                model_name=a_name,
                model_version=a_ver,
            ),
        )


model_service = ModelService()
