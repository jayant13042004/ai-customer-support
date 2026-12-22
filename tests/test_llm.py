import httpx
import pytest
from app.llm import cfg, classify
from pydantic import SecretStr


def test_offline():
    assert classify("urgent refund ORD-1042", "fake", []).priority == "high"


def test_timeout(monkeypatch):
    monkeypatch.setattr(cfg, "groq_api_key", SecretStr("fake"))

    def fail(*a, **k):
        raise httpx.ReadTimeout("test")

    monkeypatch.setattr(httpx, "post", fail)
    usage = []
    with pytest.raises(httpx.ReadTimeout):
        classify("hey", "groq", usage)
    assert len(usage) == 2
