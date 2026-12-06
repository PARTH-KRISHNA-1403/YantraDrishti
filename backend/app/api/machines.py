"""Machine monitoring, telemetry history, and scenario control endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.schemas.machine import (
    MachineDetailResponse,
    MachineHistoryResponse,
    MachineListResponse,
    ScenarioTriggerRequest,
    TelemetryIngestRequest,
)
from backend.app.schemas.prediction import SensorReadingsInput
from backend.app.services.telemetry_service import telemetry_service

router = APIRouter(prefix="/api/machines", tags=["machines"])


@router.get("", response_model=MachineListResponse)
def list_machines(db: Session = Depends(get_db)) -> MachineListResponse:
    """Return all simulated demo machines with latest readings and model outputs."""
    return telemetry_service.get_machine_list(db)


@router.post("/tick")
def tick_simulation(db: Session = Depends(get_db)) -> dict:
    """Advance all simulated machines by one telemetry step."""
    ts = telemetry_service.tick_all(db=db)
    return {"status": "ok", "last_updated": ts.isoformat()}


@router.get("/{machine_id}", response_model=MachineDetailResponse)
def get_machine_detail(machine_id: str, db: Session = Depends(get_db)) -> MachineDetailResponse:
    """Return detailed telemetry, model outputs, and recent alerts for one machine."""
    try:
        return telemetry_service.get_machine_detail(machine_id, db)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{machine_id}/history", response_model=MachineHistoryResponse)
def get_machine_history(machine_id: str) -> MachineHistoryResponse:
    """Return recent simulated telemetry history for a machine."""
    try:
        history = telemetry_service.get_machine_history(machine_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return MachineHistoryResponse(machine_id=machine_id, history=history)


@router.post("/{machine_id}/scenario", response_model=MachineDetailResponse)
def trigger_machine_scenario(
    machine_id: str,
    payload: ScenarioTriggerRequest,
    db: Session = Depends(get_db),
) -> MachineDetailResponse:
    """Switch a machine to a repeatable demo scenario and generate a new reading."""
    try:
        telemetry_service.set_scenario(machine_id, payload.scenario, db=db)
        return telemetry_service.get_machine_detail(machine_id, db)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{machine_id}/ingest", response_model=MachineDetailResponse)
def ingest_realtime_telemetry(
    machine_id: str,
    payload: TelemetryIngestRequest,
    db: Session = Depends(get_db),
) -> MachineDetailResponse:
    """Ingest a real-time synthetic reading for a machine and run ML analysis."""
    readings = SensorReadingsInput(
        product_type=payload.product_type,
        air_temperature_k=payload.air_temperature_k,
        process_temperature_k=payload.process_temperature_k,
        rotational_speed_rpm=payload.rotational_speed_rpm,
        torque_nm=payload.torque_nm,
        tool_wear_min=payload.tool_wear_min,
    )
    try:
        telemetry_service.ingest_reading(
            machine_id=machine_id,
            readings=readings,
            synthetic_vibration_mm_s=payload.synthetic_vibration_mm_s,
            db=db,
        )
        return telemetry_service.get_machine_detail(machine_id, db)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
