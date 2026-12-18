"""Offline evidence for the first live Sydney slot and its one recovery request."""
from base64 import b64encode
from datetime import timedelta
from hashlib import sha256
import json

import pytest

from continuous import first_publication as watch


@pytest.fixture
def live(monkeypatch):
    checked = (watch.FIRST + timedelta(minutes=1)).isoformat()
    version = "20261219-" + "c"*16
    body = json.dumps(dict(version=version, cutoff="2026-12-19", settings=[0]*72,
                           districts=[0]*93, draws=50000)).encode()
    digest = sha256(body).hexdigest()
    data = dict(checked=checked, updated="2026-12-19T03:41:00+11:00", partial=False, hash=digest,
                version=version, cutoff="2026-12-19", sources=[{}]*7)
    release = dict(status="ok", due=None, next=watch.NEXT.isoformat(),
                   **{k:data[k] for k in ("checked", "updated", "version")})
    record = dict(data, run=456, commit="c"*40)
    main = dict(head_branch="main", path=".github/workflows/pipeline.yml",
                head_sha=record["commit"], conclusion="success", event="workflow_dispatch")
    pages = {"/":f'data-forecast="{digest}" data-checked="{checked}" {version}'.encode(),
             "/scenarios":f'data-forecast="{digest}"'.encode(),
             "/snapshots/"+digest+".json":body}
    def api(path):
        if path == "git/ref/heads/" + watch.BRANCH:
            return {"object":{"sha":"a"*40}}
        if path == "contents/verified.json?ref=" + "a"*40:
            return {"content":b64encode(json.dumps(record).encode())}
        assert path == "actions/runs/456"
        return main

    monkeypatch.setattr(watch, "health", lambda: release)
    monkeypatch.setattr(watch, "get", lambda p: json.dumps(data) if p=="/forecast.json" else pages[p])
    monkeypatch.setattr(watch, "api", api)
    return release, data, record, main, pages


def test_quiet_publication_requires_new_check_without_redating_model(live):
    now = watch.FIRST + timedelta(minutes=4)
    assert "workflow_dispatch run 456" in watch.verify(now)
    live[3]["event"] = "schedule"
    assert "schedule run 456" in watch.verify(now)


@pytest.mark.parametrize("failure", ["partial", "delayed", "stale", "candidate", "snapshot",
                                      "page", "receipt", "other workflow", "failed run"])
def test_monitor_rejects_incomplete_publication(live, failure):
    release, data, record, main, pages = live
    if failure == "partial":
        data["partial"] = True
    elif failure == "delayed":
        release["status"] = "overdue"
    elif failure == "stale":
        release["checked"] = data["checked"] = (watch.FIRST - timedelta(seconds=1)).isoformat()
    elif failure == "candidate":
        release["version"] = "prior"
    elif failure == "snapshot":
        pages["/snapshots/"+data["hash"]+".json"] += b" "
    elif failure == "page":
        pages["/scenarios"] = b"fallback"
    elif failure == "receipt":
        record["checked"] = "prior"
    elif failure == "other workflow":
        main["path"] = ".github/workflows/reserve.yml"
    else:
        main["conclusion"] = "failure"
    with pytest.raises(watch.Pending):
        watch.verify(watch.FIRST + timedelta(minutes=5))


def test_watch_waits_for_slot_and_recovers_only_once_when_idle(monkeypatch):
    now = watch.FIRST - timedelta(minutes=4)
    def sleep(seconds):
        nonlocal now
        now += timedelta(seconds=seconds)

    def verify(t, baseline):
        assert not baseline and t >= watch.FIRST
        if t < watch.FIRST + timedelta(minutes=18):
            raise watch.Pending("No result")
        return "Verified"

    def jobs(path):
        assert path == watch.RUNS
        running = now < watch.FIRST + timedelta(minutes=14)
        return {"workflow_runs":[{"status":"queued" if running else "completed"}]}

    events = []
    monkeypatch.setattr(watch, "report", lambda message, recover=False: events.append((now, recover)))
    monkeypatch.setattr(watch, "verify", verify)
    monkeypatch.setattr(watch, "api", jobs)
    watch.monitor("observe", clock=lambda: now, sleep=sleep)
    watch.monitor("confirm", clock=lambda: now, sleep=sleep)
    assert [retry for _, retry in events] == [True, False]
    assert events[0][0] >= watch.FIRST + timedelta(minutes=14)
    with pytest.raises(ValueError):
        watch.monitor("observe", clock=lambda: watch.FIRST - timedelta(hours=1), sleep=sleep)
