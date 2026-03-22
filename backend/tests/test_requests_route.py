from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_create_request_returns_structured_summary_payload() -> None:
    response = client.post(
        "/requests",
        json={
            "workspace_id": "ws_bootstrap",
            "prompt": "Summarize the uploaded incident response notes for leadership.",
            "file_ids": ["doc_001", "doc_002"],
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
    assert len(payload["citations"]) == 2
    assert payload["citations"][0]["document_id"] == "doc_001"


def test_create_request_rejects_non_summary_outputs_for_bootstrap_slice() -> None:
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
