"""Schemas for ML predictions and sensor reading validation."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class SensorReadingsInput(BaseModel):
    """Validated sensor readings for model inference."""

    product_type: Literal["L", "M", "H"] = Field(
        default="M",
        description="Product quality variant (L, M, or H).",
    )
    air_temperature_k: float = Field(
        ...,
        ge=250.0,
        le=400.0,
        description="Air temperature [K].",
    )
    process_temperature_k: float = Field(
        ...,
        ge=250.0,
        le=450.0,
        description="Process temperature [K].",
    )
    rotational_speed_rpm: float = Field(
        ...,
        ge=0.0,
        le=10000.0,
        description="Rotational speed [rpm].",
    )
    torque_nm: float = Field(
        ...,
        ge=0.0,
        le=300.0,
        description="Torque [Nm].",
    )
    tool_wear_min: float = Field(
        ...,
        ge=0.0,
        le=1000.0,
        description="Tool wear [min].",
    )


class FailureRiskOutput(BaseModel):
    """Output from the Random Forest failure classifier."""

    models_loaded: bool
    status_message: str
    predicted_class: Optional[int] = None
    failure_risk_score: Optional[float] = None
    risk_band: Optional[Literal["low", "medium", "high"]] = None
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    estimate_label: str = (
        "Dataset-trained failure-risk estimate (not a calibrated probability or guarantee)"
    )


class AnomalyOutput(BaseModel):
    """Output from the Isolation Forest anomaly detector."""

    models_loaded: bool
    status_message: str
    is_anomaly: Optional[bool] = None
    anomaly_score: Optional[float] = None
    score_threshold: Optional[float] = None
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    interpretation: str = (
        "Negative decision_function scores (< 0.0) indicate anomalous operating conditions."
    )


class PredictionResponse(BaseModel):
    """Combined prediction response for supplied sensor readings."""

    readings: SensorReadingsInput
    failure_classifier: FailureRiskOutput
    anomaly_detector: AnomalyOutput
