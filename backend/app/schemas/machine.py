"""Schemas for simulated factory machines and telemetry history."""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from backend.app.schemas.alert import AlertOut
from backend.app.schemas.prediction import AnomalyOutput, FailureRiskOutput, SensorReadingsInput

OperatingState = Literal["normal", "warning", "critical"]
ScenarioName = Literal[
    "normal",
    "temp_rise",
    "torque_rpm",
    "tool_wear",
    "combined_abnormal",
]


class TelemetryPoint(BaseModel):
    """Single timestamped telemetry snapshot for a simulated machine."""

    timestamp: datetime
    readings: SensorReadingsInput
    synthetic_vibration_mm_s: float = Field(
        ...,
        description="Display-only synthetic demo signal; NOT fed into AI4I-trained models.",
    )
    operating_state: OperatingState
    failure_risk_score: Optional[float] = None
    risk_band: Optional[Literal["low", "medium", "high"]] = None
    is_anomaly: Optional[bool] = None
    anomaly_score: Optional[float] = None


class MachineSummary(BaseModel):
    """Overview card representation of a simulated machine."""

    machine_id: str
    name: str
    machine_type: str
    product_type: Literal["L", "M", "H"]
    scenario: ScenarioName
    operating_state: OperatingState
    last_updated: datetime
    latest_readings: SensorReadingsInput
    synthetic_vibration_mm_s: float
    failure_classifier: FailureRiskOutput
    anomaly_detector: AnomalyOutput
    active_alert_count: int = 0


class MachineListResponse(BaseModel):
    """Factory overview response with fleet counts and simulated data banner."""

    is_simulated: bool = True
    disclaimer: str = "Simulated telemetry — not real Samsung equipment data."
    last_updated: datetime
    total_machines: int
    normal_count: int
    warning_count: int
    critical_count: int
    active_alerts_count: int
    models_loaded: bool
    models_status_message: str
    machines: List[MachineSummary]


class MachineDetailResponse(BaseModel):
    """Detailed machine view including recent telemetry and alerts."""

    is_simulated: bool = True
    disclaimer: str = "Simulated telemetry — not real Samsung equipment data."
    machine: MachineSummary
    recent_history: List[TelemetryPoint]
    recent_alerts: List[AlertOut]


class MachineHistoryResponse(BaseModel):
    """Time-series telemetry history for a machine."""

    machine_id: str
    is_simulated: bool = True
    history: List[TelemetryPoint]


class ScenarioTriggerRequest(BaseModel):
    """Request to switch a machine's simulation scenario."""

    scenario: ScenarioName


class TelemetryIngestRequest(SensorReadingsInput):
    """Real-time telemetry ingestion payload from Demo generator."""

    synthetic_vibration_mm_s: float = Field(
        default=1.5,
        ge=0.0,
        le=50.0,
        description="Display-only synthetic vibration signal; NOT fed into AI4I models.",
    )
