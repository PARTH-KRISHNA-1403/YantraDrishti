"""Alerts and maintenance notes endpoints backed by SQLite."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.db.models import Alert, MaintenanceNote
from backend.app.schemas.alert import (
    AlertOut,
    AlertUpdateRequest,
    MaintenanceNoteCreate,
    MaintenanceNoteOut,
)
from backend.app.services.telemetry_service import _alert_to_out

router = APIRouter(prefix="/api", tags=["alerts"])


@router.get("/alerts", response_model=List[AlertOut])
def list_alerts(
    status: Optional[str] = Query(default=None, pattern="^(active|reviewed|resolved)$"),
    machine_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[AlertOut]:
    """List active and historical alerts, optionally filtered by status or machine."""
    query = db.query(Alert)
    if status:
        query = query.filter(Alert.status == status)
    if machine_id:
        query = query.filter(Alert.machine_id == machine_id)
    alerts = query.order_by(Alert.created_at.desc(), Alert.id.desc()).all()
    return [_alert_to_out(a) for a in alerts]


@router.patch("/alerts/{alert_id}", response_model=AlertOut)
def update_alert(
    alert_id: int,
    payload: AlertUpdateRequest,
    db: Session = Depends(get_db),
) -> AlertOut:
    """Update review or resolution state of an alert."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if alert is None:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found.")

    alert.status = payload.status
    if payload.status in {"reviewed", "resolved"}:
        alert.reviewed_at = datetime.now(timezone.utc)
    if payload.resolution_note is not None:
        alert.resolution_note = payload.resolution_note

    db.commit()
    db.refresh(alert)
    return _alert_to_out(alert)


@router.get("/maintenance-notes", response_model=List[MaintenanceNoteOut])
def list_maintenance_notes(
    machine_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[MaintenanceNoteOut]:
    """List saved maintenance notes."""
    query = db.query(MaintenanceNote)
    if machine_id:
        query = query.filter(MaintenanceNote.machine_id == machine_id)
    notes = query.order_by(MaintenanceNote.created_at.desc(), MaintenanceNote.id.desc()).all()
    return [MaintenanceNoteOut.model_validate(n) for n in notes]


@router.post("/maintenance-notes", response_model=MaintenanceNoteOut, status_code=201)
def create_maintenance_note(
    payload: MaintenanceNoteCreate,
    db: Session = Depends(get_db),
) -> MaintenanceNoteOut:
    """Persist an operator maintenance note in SQLite."""
    if payload.alert_id is not None:
        alert = db.query(Alert).filter(Alert.id == payload.alert_id).first()
        if alert is None:
            raise HTTPException(status_code=404, detail=f"Alert {payload.alert_id} not found.")

    note = MaintenanceNote(
        machine_id=payload.machine_id,
        alert_id=payload.alert_id,
        author=payload.author,
        note=payload.note,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return MaintenanceNoteOut.model_validate(note)
