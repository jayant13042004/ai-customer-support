from uuid import uuid4

from app.db import engine, one
from app.llm import baseline
from app.main import app
from fastapi.testclient import TestClient


def test_key_reaches_adapter_without_persistence(monkeypatch):
    observed = []

    def fake_classify(message, provider, usage, api_key=None):
        observed.append((provider, api_key))
        return baseline(message)

    monkeypatch.setattr("app.workflow.classify", fake_classify)
    client = TestClient(app)
    token = client.post("/api/v1/sessions/demo").json()["token"]
    headers = {"Authorization": "Bearer " + token}
    cid = client.post("/api/v1/conversations", headers=headers).json()["id"]
    key = "temporary-test-key-123456"
    response = client.post(
        "/api/v1/chat",
        headers=headers,
        json={
            "conversation": cid,
            "request_id": str(uuid4()),
            "message": "Track ORD-1043",
            "provider": "groq",
            "api_key": key,
        },
    )
    assert response.status_code == 200
    assert observed == [("groq", key)]
    with engine.connect() as conn:
        message = one(
            conn,
            "select body,response::text saved from messages where conversation=:cid",
            cid=cid,
        )
        audit = one(
            conn,
            "select string_agg(event::text,' ') saved from audit_events where conversation=:cid",
            cid=cid,
        )
        assert key not in str(message)
        assert key not in str(audit)
