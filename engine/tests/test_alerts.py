import httpx
import pytest
from pipeline import alerts


@pytest.fixture
def messages(monkeypatch):
    sent = []

    def post(url, **kwargs):
        assert url == "https://api.resend.com/emails"
        sent.append(kwargs)
        return httpx.Response(200, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setenv("RESEND_API_KEY", "test-token")
    monkeypatch.setenv("RESEND_FROM", "a@example.invalid")
    monkeypatch.setenv("ADMIN_EMAILS", "b@example.invalid,c@example.invalid")
    monkeypatch.setenv("ENABLE_EMAIL", "true")
    monkeypatch.setenv("ALERT_THRESHOLD_PP", "5")
    return sent


@pytest.mark.parametrize("name", ["ENABLE_EMAIL", "RESEND_API_KEY", "ADMIN_EMAILS", "RESEND_FROM"])
def test_disabled(messages, monkeypatch, name, caplog):
    monkeypatch.delenv(name)
    assert not alerts.failure("key")
    assert not messages and "Skipping" in caplog.text and "test-token" not in caplog.text


def test_alert_types(messages):
    assert alerts.digest("slot", "edition")
    assert alerts.failure("slot")
    assert not alerts.threshold(lambda sql: [], "slot")
    baseline = [1, .4, .4, 0, .2]
    assert not alerts.threshold(lambda sql: [[2, .44, .36, 0, .2], baseline], "slot")
    assert alerts.threshold(lambda sql: [[2, .45, .35, 0, .2], baseline], "slot")
    assert len({m["headers"]["Idempotency-Key"] for m in messages}) == 3
    assert len(messages[0]["json"]["to"]) == 2
    assert "Labor majority +5.00" in messages[-1]["json"]["text"]


def test_transport_failure(messages, monkeypatch, caplog):
    def fail(*args, **kwargs):
        raise httpx.TimeoutException("test-token")

    monkeypatch.setattr(httpx, "post", fail)
    assert not alerts.failure("slot")
    assert "Unable" in caplog.text and "test-token" not in caplog.text
