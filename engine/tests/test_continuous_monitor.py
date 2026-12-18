"""Exercise production monitor recovery without any network or live credentials."""
from base64 import b64decode, b64encode
from hashlib import sha256

import httpx
import pytest

from continuous import __main__ as entry, transport


@pytest.fixture
def monitor(monkeypatch):
    archive = transport.Archive(b64encode(bytes(range(32))), service="https://monitor.invalid")
    archive.revision = 17
    calls, replies = [], []

    def respond(request):
        assert request.url.host == "monitor.invalid"
        calls.append(request.url.path)
        if request.url.path == "/monitor":
            assert request.method == "POST" and request.content == b'{"revision":17}'
            stamp = request.headers["X-Time"]
            digest = sha256(request.content).hexdigest()
            message = f"nsw-votes-2027\n{stamp}\nPOST\n/monitor\n{digest}".encode()
            archive.signer.public_key().verify(b64decode(request.headers["X-Signature"]), message)
        else:
            assert request.method == "GET" and request.url.path == "/health.json"
            assert "X-Signature" not in request.headers
        result = replies.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(transport.time, "sleep", lambda _: None)
    archive.client.close()
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        archive.client = client
        yield archive, replies, calls


def health(status):
    code = 503 if status in ("monitor delayed", "overdue", "unavailable") else 200
    return httpx.Response(code, json={"status": status})


@pytest.mark.parametrize("status", ["ok", "due", "partial", "closed"])
def test_normal_monitor_needs_no_write(monitor, status):
    archive, replies, calls = monitor
    replies.append(health(status))
    assert archive.verify_monitor() == status
    assert calls == ["/health.json"]


@pytest.mark.parametrize("lost_reply", [True, False])
def test_transient_outage_then_rearm_once_and_verify(monitor, lost_reply):
    archive, replies, calls = monitor
    replies.extend([httpx.Response(502), health("monitor delayed"),
                    httpx.ReadTimeout("lost") if lost_reply else httpx.Response(200, json={"ok": True}),
                    health("monitor delayed"), health("ok")])
    assert archive.verify_monitor() == "ok"
    assert calls == ["/health.json", "/health.json", "/monitor", "/health.json", "/health.json"]


@pytest.mark.parametrize("status", ["overdue", "unavailable", "monitor delayed", "unknown"])
def test_persistent_fault_is_reported_without_hiding_missed_slots(monitor, status):
    archive, replies, calls = monitor
    if status == "monitor delayed":
        replies.extend([health(status), httpx.Response(200, json={"ok": True})])
    replies.extend(health(status) for _ in range(3))
    with pytest.raises(ValueError, match="monitor"):
        archive.verify_monitor()
    assert calls.count("/monitor") == int(status == "monitor delayed")
    assert not replies


@pytest.mark.parametrize("verify_only", [True, False])
def test_monitor_runs_after_production_only(monkeypatch, verify_only):
    events = []

    class Stub:
        def verify_monitor(self):
            events.append("monitor")
            return "ok"

    monkeypatch.setenv("PATH_A_KEY", "unused")
    monkeypatch.setenv("PATH_A_INPUTS", "YQ==")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    monkeypatch.setenv("VERIFY_ONLY", str(verify_only).lower())
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    monkeypatch.setattr(entry, "Archive", lambda _: Stub())
    monkeypatch.setattr(entry, "_inputs", lambda _: None)
    monkeypatch.setattr(entry, "replay", lambda *_: events.append("replay"))
    monkeypatch.setattr(entry, "run", lambda *_, **kw: events.append("run"))
    entry.main()
    assert events == (["replay"] if verify_only else ["run", "monitor"])


@pytest.mark.parametrize("reserve,incomplete", [(False, True), (True, True), (True, False)])
def test_only_an_incomplete_reserve_check_requests_a_timer(monkeypatch, tmp_path, reserve, incomplete):
    class Clock:
        @staticmethod
        def now(zone):
            from datetime import datetime
            return datetime(2027, 2, 2, 4, 3, tzinfo=zone)

    class Stub:
        def verify_monitor(self):
            return "partial" if incomplete else "ok"

        def current(self):
            return dict(version="fixture", sources=[], checked="fixture", hash="a"*64)

    def production(archive, bundle, *, manual):
        assert manual is not reserve
        return incomplete

    output = tmp_path / "outputs"
    monkeypatch.setenv("PATH_A_KEY", "unused")
    monkeypatch.setenv("PATH_A_INPUTS", "YQ==")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    monkeypatch.setenv("DUE_ONLY", str(reserve).lower())
    monkeypatch.setenv("VERIFY_ONLY", "false")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    monkeypatch.setattr(entry, "Archive", lambda _: Stub())
    monkeypatch.setattr(entry, "_inputs", lambda _: None)
    monkeypatch.setattr(entry, "datetime", Clock)
    monkeypatch.setattr(entry, "run", production)
    entry.main()
    lines = output.read_text().splitlines()
    assert "ensure_reserve=yes" in lines
    assert ("retry=yes" in lines) == (reserve and incomplete)
