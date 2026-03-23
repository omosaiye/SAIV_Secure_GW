from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.routes import audit as audit_route
from app.api.routes import requests as requests_route
from app.infrastructure.db import Base
from app.main import app


def _configure_sqlite_session(tmp_path, monkeypatch) -> None:
    engine = create_engine(
        f"sqlite+pysqlite:///{tmp_path / 'audit.db'}",
        future=True,
        connect_args={"check_same_thread": False},
    )
    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True,
    )
    Base.metadata.create_all(engine)
    monkeypatch.setattr(requests_route, "SessionLocal", session_factory)
    monkeypatch.setattr(audit_route, "SessionLocal", session_factory)


def test_create_request_returns_structured_summary_payload_and_persists_audit(
    monkeypatch,
    tmp_path,
) -> None:
    monkeypatch.setenv("SAIV_STORAGE_ROOT", str(tmp_path))
    _configure_sqlite_session(tmp_path, monkeypatch)

    client = TestClient(app)
    upload_response = client.post(
        "/documents",
        data={"workspace_id": "default"},
        files={"file": ("hello.txt", b"Alpha page", "text/plain")},
    )
    document_id = upload_response.json()["document"]["document_id"]

    response = client.post(
        "/requests",
        json={
            "workspace_id": "default",
            "prompt": "Summarize the uploaded incident response notes for leadership.",
            "file_ids": [document_id],
            "requested_output": "summary",
            "external_sources": [{"type": "url", "value": "https://example.com/report"}],
        },
    )

    assert response.status_code == 200

    payload = response.json()
    assert payload["request_id"].startswith("req_")
    assert payload["title"].startswith("Bootstrap Summary:")
    assert "Routing decision: local-only fallback path selected" in payload["body"]
    assert "Notes" in payload["body"]
    assert len(payload["citations"]) == 1
    assert payload["citations"][0]["document_id"] == document_id

    audit_response = client.get("/audit")

    assert audit_response.status_code == 200
    events = audit_response.json()["events"]
    request_events = [event for event in events if event["request_id"] == payload["request_id"]]
    assert request_events
    assert {event["event_type"] for event in request_events} >= {
        "request.submitted",
        "request.completed",
    }


def test_create_request_rejects_non_summary_outputs_for_bootstrap_slice() -> None:
    client = TestClient(app)
    response = client.post(
        "/requests",
        json={
            "workspace_id": "ws_bootstrap",
            "prompt": "Build a presentation.",
            "file_ids": [],
            "requested_output": "presentation",
            "external_sources": [],
        },
    )

    assert response.status_code == 422
    assert "requested_output='summary' only" in response.json()["detail"]
