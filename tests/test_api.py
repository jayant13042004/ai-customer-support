from uuid import uuid4

from app.db import cfg
from app.main import app
from fastapi.testclient import TestClient
from pydantic import SecretStr


def test_api(monkeypatch):
    monkeypatch.setattr(cfg, "provider", "fake")
    monkeypatch.setattr(cfg, "admin_token", SecretStr("abcdefghijklmnop"))
    c = TestClient(app, base_url="http://test/api/v1/")

    def login():
        return {"Authorization": "Bearer " + c.post("sessions/demo").json()["token"]}

    a, b = login(), login()
    cid = c.post("conversations", headers=a).json()["id"]
    payload = dict(message="refund ORD-1042", conversation=cid, request_id=str(uuid4()))
    assert c.post("chat", headers=b, json=payload).status_code == 404
    result = c.post("chat", headers=a, json=payload).json()
    assert c.post("chat", headers=a, json=payload).json() == result
    assert c.get("tickets/" + str(result["ticket"]), headers=b).status_code == 404
    assert c.get("admin/tickets", headers=a).status_code == 403
    admin = {"Authorization": "Bearer abcdefghijklmnop"}
    assert c.get("admin/analytics", headers=admin).status_code == 200
    assert (
        c.patch(
            "admin/tickets/" + str(result["ticket"]),
            headers=admin,
            json={"status": "closed"},
        ).status_code
        == 200
    )
    assert c.get("admin/audit", headers=admin).json()
    assert len(c.get("conversations/" + cid, headers=a).json()) == 1
    assert (
        c.post(
            "chat", headers=a, json={**payload, "message": "password is abc"}
        ).status_code
        == 422
    )
