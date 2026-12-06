"""Phase 2 backend tests covering health, ML inference, validation, telemetry, alerts, and notes."""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.db.database import Base, get_db
from backend.app.main import app
from backend.app.schemas.prediction import SensorReadingsInput
from backend.app.services.model_service import ModelService, model_service
from backend.app.services.telemetry_service import telemetry_service


class SyncASGITestClient:
    """Minimal synchronous wrapper over httpx.AsyncClient + ASGITransport."""

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        async def _call():
            transport = httpx.ASGITransport(app=self.asgi_app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
                return await ac.request(method, url, **kwargs)

        return asyncio.run(_call())

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def patch(self, url: str, **kwargs) -> httpx.Response:
        return self.request("PATCH", url, **kwargs)


@pytest.fixture()
def client(tmp_path: Path):
    """Provide a SyncASGITestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_factory.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    model_service.load()
    db = TestingSessionLocal()
    try:
        telemetry_service.initialize(db=db)
    finally:
        db.close()

    yield SyncASGITestClient(app)

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def test_health_endpoint(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["models_loaded"] is True
    assert data["telemetry_simulated"] is True


def test_predict_valid_features_and_isolation_forest_format(client: TestClient):
    payload = {
        "product_type": "L",
        "air_temperature_k": 304.2,
        "process_temperature_k": 313.5,
        "rotational_speed_rpm": 1205.0,
        "torque_nm": 73.0,
        "tool_wear_min": 240.0,
    }
    resp = client.post("/api/predict", json=payload)
    assert resp.status_code == 200
    data = resp.json()

    fc = data["failure_classifier"]
    assert fc["models_loaded"] is True
    assert fc["predicted_class"] in (0, 1)
    assert 0.0 <= fc["failure_risk_score"] <= 1.0
    assert fc["risk_band"] in {"low", "medium", "high"}
    assert fc["model_name"]
    assert fc["model_version"]

    ad = data["anomaly_detector"]
    assert ad["models_loaded"] is True
    assert isinstance(ad["is_anomaly"], bool)
    assert isinstance(ad["anomaly_score"], float)
    assert ad["score_threshold"] == 0.0


def test_predict_validation_failure_for_missing_or_invalid_fields(client: TestClient):
    # Missing required fields
    resp_missing = client.post("/api/predict", json={"air_temperature_k": 300.0})
    assert resp_missing.status_code == 422

    # Out-of-range torque and negative tool wear
    resp_invalid = client.post(
        "/api/predict",
        json={
            "product_type": "M",
            "air_temperature_k": 300.0,
            "process_temperature_k": 310.0,
            "rotational_speed_rpm": 1500.0,
            "torque_nm": -5.0,
            "tool_wear_min": -10.0,
        },
    )
    assert resp_invalid.status_code == 422


def test_telemetry_generator_valid_features_and_ranges(client: TestClient):
    resp = client.get("/api/machines")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_simulated"] is True
    assert data["total_machines"] == 5
    assert len(data["machines"]) == 5

    for machine in data["machines"]:
        r = machine["latest_readings"]
        assert machine["product_type"] in {"L", "M", "H"}
        assert 250.0 <= r["air_temperature_k"] <= 400.0
        assert 250.0 <= r["process_temperature_k"] <= 450.0
        assert 0.0 <= r["rotational_speed_rpm"] <= 10000.0
        assert 0.0 <= r["torque_nm"] <= 300.0
        assert 0.0 <= r["tool_wear_min"] <= 1000.0

    hist_resp = client.get("/api/machines/M-101/history")
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()["history"]) >= 15


def test_alert_creation_retrieval_and_update(client: TestClient):
    # Trigger combined_abnormal on M-101 to guarantee an alert is created
    scen_resp = client.post(
        "/api/machines/M-101/scenario",
        json={"scenario": "combined_abnormal"},
    )
    assert scen_resp.status_code == 200
    assert scen_resp.json()["machine"]["operating_state"] in {"warning", "critical"}

    alerts_resp = client.get("/api/alerts", params={"machine_id": "M-101"})
    assert alerts_resp.status_code == 200
    alerts = alerts_resp.json()
    assert len(alerts) >= 1
    alert_id = alerts[0]["id"]

    patch_resp = client.patch(
        f"/api/alerts/{alert_id}",
        json={"status": "resolved", "resolution_note": "Inspected spindle and recalibrated."},
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.json()
    assert updated["status"] == "resolved"
    assert updated["resolution_note"] == "Inspected spindle and recalibrated."
    assert updated["reviewed_at"] is not None


def test_maintenance_note_persistence(client: TestClient):
    create_resp = client.post(
        "/api/maintenance-notes",
        json={
            "machine_id": "M-104",
            "author": "Tech-1",
            "note": "Checked chuck torque sensor and tool insert wear.",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["machine_id"] == "M-104"

    list_resp = client.get("/api/maintenance-notes", params={"machine_id": "M-104"})
    assert list_resp.status_code == 200
    notes = list_resp.json()
    assert any(n["id"] == created["id"] for n in notes)


def test_missing_model_artifacts_handled_gracefully(tmp_path: Path):
    empty_dir = tmp_path / "no_models"
    empty_dir.mkdir()
    svc = ModelService(artifacts_dir=empty_dir, reports_dir=empty_dir)
    svc.load()

    assert svc.models_loaded is False
    assert "Model not trained" in svc.status_message

    result = svc.predict(
        SensorReadingsInput(
            product_type="M",
            air_temperature_k=300.0,
            process_temperature_k=310.0,
            rotational_speed_rpm=1500.0,
            torque_nm=40.0,
            tool_wear_min=50.0,
        )
    )
    assert result.failure_classifier.models_loaded is False
    assert result.failure_classifier.failure_risk_score is None
    assert result.anomaly_detector.models_loaded is False


def test_copilot_fallback_without_api_key(client: SyncASGITestClient):
    resp = client.post(
        "/api/copilot/explain",
        json={"question": "Why is machine M-104 showing elevated risk?", "machine_id": "M-104"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["used_llm"] is False
    assert data["fallback_mode"] is True
    assert "AI assistant not configured" in data["status_message"]
    assert "M-104" in data["answer"]
    assert data["grounded_machine_ids"] == ["M-104"]


def test_copilot_handles_llm_provider_error_gracefully(
    client: SyncASGITestClient, monkeypatch: pytest.MonkeyPatch
):
    from backend.app.config import settings

    monkeypatch.setattr(settings, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-fake-key")

    def raise_timeout(*args, **kwargs):
        raise httpx.TimeoutException("Simulated provider timeout")

    monkeypatch.setattr(httpx.Client, "post", raise_timeout)

    resp = client.post(
        "/api/copilot/explain",
        json={"question": "Summarize today's machine alerts."},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["used_llm"] is False
    assert data["fallback_mode"] is True
    assert "TimeoutException" in data["status_message"]
    assert len(data["answer"]) > 0


def test_shift_summary_report(client: SyncASGITestClient):
    resp = client.get("/api/reports/shift-summary")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_simulated"] is True
    assert len(data["machines"]) == 5
    assert data["ai_summary_available"] is False
    assert data["ai_summary"] is None


def test_realtime_demo_generator_and_ingest(client: SyncASGITestClient):
    from Demo.realtime_generator import RealTimeSyntheticGenerator

    gen = RealTimeSyntheticGenerator(seed=123)
    batch = gen.next_batch()
    assert set(batch.keys()) == {"M-101", "M-102", "M-103", "M-104", "M-105"}

    for machine_id, payload in batch.items():
        resp = client.post(f"/api/machines/{machine_id}/ingest", json=payload)
        assert resp.status_code == 200
        detail = resp.json()
        assert detail["machine"]["machine_id"] == machine_id
        assert detail["machine"]["failure_classifier"]["models_loaded"] is True
        assert detail["machine"]["anomaly_detector"]["models_loaded"] is True


