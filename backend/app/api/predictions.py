"""Prediction endpoint for supplied sensor readings."""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.schemas.prediction import PredictionResponse, SensorReadingsInput
from backend.app.services.model_service import model_service

router = APIRouter(prefix="/api", tags=["predictions"])


@router.post("/predict", response_model=PredictionResponse)
def predict_readings(payload: SensorReadingsInput) -> PredictionResponse:
    """Run Random Forest failure classifier and Isolation Forest anomaly detector."""
    return model_service.predict(payload)
