"""Simulated factory telemetry service with repeatable scenarios and alert triggers."""

from __future__ import annotations

import json
import random
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Deque, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.db.models import Alert
from backend.app.schemas.alert import AlertOut
from backend.app.schemas.machine import (
    MachineDetailResponse,
    MachineListResponse,
    MachineSummary,
    OperatingState,
    ScenarioName,
    TelemetryPoint,
)
from backend.app.schemas.prediction import PredictionResponse, SensorReadingsInput
from backend.app.services.model_service import ModelService, model_service

HISTORY_MAX_POINTS = 60

MACHINE_FLEET_CONFIG = [
    {
        "machine_id": "M-101",
        "name": "CNC Milling Unit A1",
        "machine_type": "5-Axis CNC Mill",
        "product_type": "M",
        "initial_scenario": "normal",
    },
    {
        "machine_id": "M-102",
        "name": "SMT Pick-and-Place B2",
        "machine_type": "High-Speed Placement",
        "product_type": "H",
        "initial_scenario": "normal",
    },
    {
        "machine_id": "M-103",
        "name": "Reflow Conveyor Drive C1",
        "machine_type": "Thermal Conveyor",
        "product_type": "M",
        "initial_scenario": "normal",
    },
    {
        "machine_id": "M-104",
        "name": "Precision Lathe D4",
        "machine_type": "CNC Turning Center",
        "product_type": "L",
        "initial_scenario": "normal",
    },
    {
        "machine_id": "M-105",
        "name": "Die-Bonding Press E2",
        "machine_type": "Hydraulic Assembly Press",
        "product_type": "L",
        "initial_scenario": "normal",
    },
]


@dataclass
class MachineState:
    machine_id: str
    name: str
    machine_type: str
    product_type: str
    scenario: ScenarioName
    step_index: int = 0
    history: Deque[TelemetryPoint] = field(default_factory=lambda: deque(maxlen=HISTORY_MAX_POINTS))
    latest_prediction: Optional[PredictionResponse] = None


def _clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def _derive_operating_state(prediction: PredictionResponse) -> OperatingState:
    fc = prediction.failure_classifier
    ad = prediction.anomaly_detector
    if not fc.models_loaded or not ad.models_loaded:
        return "normal"

    if fc.risk_band == "high" or (fc.risk_band == "medium" and bool(ad.is_anomaly)):
        return "critical"
    if fc.risk_band == "medium" or bool(ad.is_anomaly):
        return "warning"
    return "normal"


def _alert_to_out(alert: Alert) -> AlertOut:
    try:
        readings = json.loads(alert.triggering_readings_json)
    except json.JSONDecodeError:
        readings = {}
    return AlertOut(
        id=alert.id,
        machine_id=alert.machine_id,
        created_at=alert.created_at,
        severity=alert.severity,  # type: ignore[arg-type]
        title=alert.title,
        message=alert.message,
        status=alert.status,  # type: ignore[arg-type]
        triggering_readings=readings,
        failure_risk_score=alert.failure_risk_score,
        risk_band=alert.risk_band,
        is_anomaly=alert.is_anomaly,
        anomaly_score=alert.anomaly_score,
        reviewed_at=alert.reviewed_at,
        resolution_note=alert.resolution_note,
    )


class TelemetryService:
    """Generates plausible simulated AI4I telemetry for demo machines."""

    def __init__(self, ml_service: ModelService = model_service, seed: int = 42) -> None:
        self.ml_service = ml_service
        self.rng = random.Random(seed)
        self.machines: Dict[str, MachineState] = {}
        self.last_updated: datetime = datetime.now(timezone.utc)
        self._initialized = False

    def initialize(self, db: Optional[Session] = None) -> None:
        """Initialize the machine fleet and seed recent telemetry history."""
        self.machines.clear()
        now = datetime.now(timezone.utc)

        for cfg in MACHINE_FLEET_CONFIG:
            state = MachineState(
                machine_id=cfg["machine_id"],
                name=cfg["name"],
                machine_type=cfg["machine_type"],
                product_type=cfg["product_type"],
                scenario=cfg["initial_scenario"],  # type: ignore[arg-type]
            )
            self.machines[state.machine_id] = state

            # Seed 15 historical points spaced 1 minute apart.
            for idx in range(15):
                ts = now - timedelta(minutes=(14 - idx))
                point = self._generate_point(state, ts)
                state.history.append(point)
                state.step_index += 1

            # Evaluate latest point for alerts if DB session provided.
            if db is not None and state.history:
                self._maybe_create_alert(db, state, state.history[-1])

        self.last_updated = now
        self._initialized = True

    def _generate_point(self, state: MachineState, timestamp: datetime) -> TelemetryPoint:
        """Generate one simulated telemetry reading for the machine's active scenario."""
        t = state.step_index
        noise = lambda scale: self.rng.uniform(-scale, scale)

        if state.scenario == "normal":
            air = 299.4 + noise(0.4)
            process = air + 10.0 + noise(0.3)
            rpm = 1525.0 + noise(35.0)
            torque = 40.0 + noise(2.5)
            wear = 45.0 + (t % 30) * 1.5
            vib = 1.4 + noise(0.25)
        elif state.scenario == "temp_rise":
            drift = min(t * 0.35, 5.0)
            air = 299.5 + drift + noise(0.3)
            process = 309.5 + drift * 0.9 + noise(0.3)
            rpm = 1480.0 + noise(30.0)
            torque = 44.0 + noise(2.5)
            wear = 90.0 + (t % 20) * 1.5
            vib = 2.1 + drift * 0.15 + noise(0.2)
        elif state.scenario == "torque_rpm":
            air = 300.1 + noise(0.3)
            process = 310.1 + noise(0.3)
            rpm = 1215.0 + noise(25.0)
            torque = 70.5 + noise(3.0)
            wear = 135.0 + (t % 15) * 1.5
            vib = 3.8 + noise(0.4)
        elif state.scenario == "tool_wear":
            air = 300.3 + noise(0.3)
            process = 310.2 + noise(0.3)
            rpm = 1445.0 + noise(25.0)
            torque = 48.0 + noise(2.5)
            wear = _clamp(195.0 + (t % 12) * 4.5, 0.0, 250.0)
            vib = 3.1 + noise(0.35)
        else:  # combined_abnormal
            air = 304.1 + noise(0.3)
            process = 313.5 + noise(0.3)
            rpm = 1200.0 + noise(20.0)
            torque = 73.5 + noise(2.5)
            wear = _clamp(230.0 + (t % 8) * 2.5, 0.0, 252.0)
            vib = 5.2 + noise(0.45)

        readings = SensorReadingsInput(
            product_type=state.product_type,  # type: ignore[arg-type]
            air_temperature_k=round(_clamp(air, 290.0, 315.0), 2),
            process_temperature_k=round(_clamp(process, 300.0, 325.0), 2),
            rotational_speed_rpm=round(_clamp(rpm, 1100.0, 2900.0), 1),
            torque_nm=round(_clamp(torque, 3.0, 85.0), 2),
            tool_wear_min=round(_clamp(wear, 0.0, 260.0), 1),
        )

        prediction = self.ml_service.predict(readings)
        state.latest_prediction = prediction
        op_state = _derive_operating_state(prediction)

        return TelemetryPoint(
            timestamp=timestamp,
            readings=readings,
            synthetic_vibration_mm_s=round(max(0.2, vib), 2),
            operating_state=op_state,
            failure_risk_score=prediction.failure_classifier.failure_risk_score,
            risk_band=prediction.failure_classifier.risk_band,
            is_anomaly=prediction.anomaly_detector.is_anomaly,
            anomaly_score=prediction.anomaly_detector.anomaly_score,
        )

    def _maybe_create_alert(self, db: Session, state: MachineState, point: TelemetryPoint) -> None:
        if point.operating_state == "normal":
            return

        severity = "critical" if point.operating_state == "critical" else "warning"
        existing = (
            db.query(Alert)
            .filter(
                Alert.machine_id == state.machine_id,
                Alert.status == "active",
                Alert.severity == severity,
            )
            .first()
        )
        if existing is not None:
            return

        reasons: List[str] = []
        if point.risk_band in {"medium", "high"}:
            reasons.append(
                f"failure-risk estimate is {point.risk_band} ({point.failure_risk_score})"
            )
        if point.is_anomaly:
            reasons.append(
                f"Isolation Forest flagged an anomaly (score={point.anomaly_score})"
            )
        reason_text = " and ".join(reasons) if reasons else "elevated operating condition"

        alert = Alert(
            machine_id=state.machine_id,
            severity=severity,
            title=f"{state.machine_id}: {severity.capitalize()} operating condition",
            message=(
                f"Simulated telemetry for {state.name} ({state.scenario}) triggered a "
                f"{severity} alert because {reason_text}. Recommended next step: "
                f"operator inspection."
            ),
            status="active",
            triggering_readings_json=point.readings.model_dump_json(),
            failure_risk_score=point.failure_risk_score,
            risk_band=point.risk_band,
            is_anomaly=bool(point.is_anomaly),
            anomaly_score=point.anomaly_score,
        )
        db.add(alert)
        db.commit()

    def tick_all(self, db: Optional[Session] = None) -> datetime:
        """Advance all machines by one simulated telemetry step."""
        if not self._initialized:
            self.initialize(db=db)
            return self.last_updated

        now = datetime.now(timezone.utc)
        for state in self.machines.values():
            point = self._generate_point(state, now)
            state.history.append(point)
            state.step_index += 1
            if db is not None:
                self._maybe_create_alert(db, state, point)

        self.last_updated = now
        return now

    def set_scenario(
        self, machine_id: str, scenario: ScenarioName, db: Optional[Session] = None
    ) -> MachineState:
        """Switch a machine's simulation scenario and immediately sample a new reading."""
        if not self._initialized:
            self.initialize(db=db)
        if machine_id not in self.machines:
            raise KeyError(f"Machine '{machine_id}' not found.")

        state = self.machines[machine_id]
        state.scenario = scenario
        state.step_index = 0
        now = datetime.now(timezone.utc)
        point = self._generate_point(state, now)
        state.history.append(point)
        state.step_index += 1
        self.last_updated = now
        if db is not None:
            self._maybe_create_alert(db, state, point)
        return state

    def ingest_reading(
        self,
        machine_id: str,
        readings: SensorReadingsInput,
        synthetic_vibration_mm_s: float = 1.5,
        db: Optional[Session] = None,
    ) -> MachineState:
        """Ingest a real-time synthetic reading, run ML analysis, and update history/alerts."""
        if not self._initialized:
            self.initialize(db=db)
        if machine_id not in self.machines:
            raise KeyError(f"Machine '{machine_id}' not found.")

        state = self.machines[machine_id]
        now = datetime.now(timezone.utc)
        prediction = self.ml_service.predict(readings)
        state.latest_prediction = prediction
        op_state = _derive_operating_state(prediction)

        point = TelemetryPoint(
            timestamp=now,
            readings=readings,
            synthetic_vibration_mm_s=round(synthetic_vibration_mm_s, 2),
            operating_state=op_state,
            failure_risk_score=prediction.failure_classifier.failure_risk_score,
            risk_band=prediction.failure_classifier.risk_band,
            is_anomaly=prediction.anomaly_detector.is_anomaly,
            anomaly_score=prediction.anomaly_detector.anomaly_score,
        )
        state.history.append(point)
        state.step_index += 1
        self.last_updated = now
        if db is not None:
            self._maybe_create_alert(db, state, point)
        return state

    def _build_summary(self, state: MachineState, db: Session) -> MachineSummary:
        latest = state.history[-1]
        pred = state.latest_prediction or self.ml_service.predict(latest.readings)
        active_count = (
            db.query(Alert)
            .filter(Alert.machine_id == state.machine_id, Alert.status == "active")
            .count()
        )
        return MachineSummary(
            machine_id=state.machine_id,
            name=state.name,
            machine_type=state.machine_type,
            product_type=state.product_type,  # type: ignore[arg-type]
            scenario=state.scenario,
            operating_state=latest.operating_state,
            last_updated=latest.timestamp,
            latest_readings=latest.readings,
            synthetic_vibration_mm_s=latest.synthetic_vibration_mm_s,
            failure_classifier=pred.failure_classifier,
            anomaly_detector=pred.anomaly_detector,
            active_alert_count=active_count,
        )

    def get_machine_list(self, db: Session) -> MachineListResponse:
        if not self._initialized:
            self.initialize(db=db)

        summaries = [self._build_summary(s, db) for s in self.machines.values()]
        normal_count = sum(1 for m in summaries if m.operating_state == "normal")
        warning_count = sum(1 for m in summaries if m.operating_state == "warning")
        critical_count = sum(1 for m in summaries if m.operating_state == "critical")
        active_alerts_count = db.query(Alert).filter(Alert.status == "active").count()

        return MachineListResponse(
            last_updated=self.last_updated,
            total_machines=len(summaries),
            normal_count=normal_count,
            warning_count=warning_count,
            critical_count=critical_count,
            active_alerts_count=active_alerts_count,
            models_loaded=self.ml_service.models_loaded,
            models_status_message=self.ml_service.status_message,
            machines=summaries,
        )

    def get_machine_detail(self, machine_id: str, db: Session) -> MachineDetailResponse:
        if not self._initialized:
            self.initialize(db=db)
        if machine_id not in self.machines:
            raise KeyError(f"Machine '{machine_id}' not found.")

        state = self.machines[machine_id]
        summary = self._build_summary(state, db)
        alerts = (
            db.query(Alert)
            .filter(Alert.machine_id == machine_id)
            .order_by(Alert.created_at.desc())
            .limit(20)
            .all()
        )
        return MachineDetailResponse(
            machine=summary,
            recent_history=list(state.history),
            recent_alerts=[_alert_to_out(a) for a in alerts],
        )

    def get_machine_history(self, machine_id: str) -> List[TelemetryPoint]:
        if not self._initialized:
            self.initialize(db=None)
        if machine_id not in self.machines:
            raise KeyError(f"Machine '{machine_id}' not found.")
        return list(self.machines[machine_id].history)


telemetry_service = TelemetryService()
