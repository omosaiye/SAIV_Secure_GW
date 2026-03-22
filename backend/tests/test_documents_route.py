from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_upload_document_persists_file_and_page_index(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SAIV_STORAGE_ROOT", str(tmp_path))

    client = TestClient(app)
    response = client.post(
        "/documents",
        data={"workspace_id": "workspace_a"},
        files={"file": ("hello.txt", b"Alpha page", "text/plain")},
    )

    assert response.status_code == 200
    payload = response.json()["document"]
    assert payload["workspace_id"] == "workspace_a"
    assert payload["filename"] == "hello.txt"
    assert payload["status"] == "queued_for_processing"
    assert payload["page_count"] == 1
    assert payload["handoff"]["actor_name"] == "index_document"
    assert Path(payload["storage_path"]).exists()
    assert Path(payload["manifest_path"]).exists()
    assert Path(payload["page_index_path"]).exists()

    manifest = json.loads(Path(payload["manifest_path"]).read_text(encoding="utf-8"))
    assert manifest["document_id"] == payload["document_id"]
    assert manifest["status"] == "queued_for_processing"

    audit_log = tmp_path / "audit" / "events.jsonl"
    audit_events = audit_log.read_text(encoding="utf-8").strip().splitlines()
    assert len(audit_events) == 2


def test_list_documents_returns_uploaded_documents(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SAIV_STORAGE_ROOT", str(tmp_path))

    client = TestClient(app)
    upload_response = client.post(
        "/documents",
        data={"workspace_id": "workspace_a"},
        files={"file": ("hello.txt", b"Alpha page", "text/plain")},
    )
    document_id = upload_response.json()["document"]["document_id"]

    response = client.get("/documents")

    assert response.status_code == 200
    documents = response.json()["documents"]
    assert len(documents) == 1
    assert documents[0]["document_id"] == document_id
