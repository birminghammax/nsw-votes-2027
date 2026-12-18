"""Offline checks for Sydney slot selection and public GitHub receipt history."""
from base64 import encodebytes
from datetime import datetime
from hashlib import sha256
import json

import pytest

from continuous import audit
from continuous.__main__ import needs_receipt
from continuous.calendar import SYDNEY, window


@pytest.mark.parametrize("now,checked,manual,expected", [
    ("2026-12-21T03:45", "2026-12-19T04:32:44+11:00", False, False),
    ("2026-12-21T04:03", None, False, False),
    ("2026-12-21T04:03", "2026-12-21T03:59:59+11:00", False, False),
    ("2026-12-21T04:03", "2026-12-20T17:00:00Z", False, True),
    ("2026-12-21T04:37", "2026-12-21T04:36:30+11:00", False, True),
    ("2026-12-22T03:45", "2026-12-22T03:44:00+11:00", False, True),
    ("2026-12-28T03:45", "2026-12-21T04:02:00+11:00", False, False),
    ("2026-12-28T04:03", "2026-12-28T04:04:00+11:00", False, False),
    ("2027-02-02T04:03", "2027-02-02T04:02:00+11:00", False, False),
    ("2027-02-02T04:03", "2027-02-02T04:02:00+11:00", True, True),
    ("2026-12-19T04:03", "2026-12-19T04:02:00+11:00", True, True),
    ("2026-12-19T04:03", None, True, False),
])
def test_receipt_uses_actual_sydney_collection(now, checked, manual, expected):
    now = datetime.fromisoformat(now).replace(tzinfo=SYDNEY)
    due, _ = window(now)
    assert needs_receipt(manual, now, due, checked) is expected


SNAPSHOT = b'{"version":"fixture"}'
LIVE = dict(version="fixture", hash=sha256(SNAPSHOT).hexdigest(), cutoff="2026-12-19",
            checked="2026-12-21T04:02:00+11:00", updated="2026-12-19T03:42:00+11:00",
            partial=False)
PARENT = "a" * 40


def install_fixture(monkeypatch, previous, snapshot=SNAPSHOT, conclusion="success"):
    reads, writes = [], []

    def get(path):
        reads.append(path)
        if path == "/forecast.json":
            return json.dumps(LIVE).encode()
        assert path == "/snapshots/" + LIVE["hash"] + ".json"
        return snapshot

    def api(path, body=None):
        if body is None:
            if path == "git/ref/heads/" + audit.BRANCH:
                return {"object": {"sha": PARENT}} if previous else None
            if path == "actions/runs/123":
                return {"head_sha":"d" * 40, "conclusion":conclusion}
            assert previous and path == "contents/verified.json?ref=" + PARENT
            return {"encoding": "base64", "content": encodebytes(json.dumps(previous).encode()).decode()}
        writes.append((path, body))
        return {"sha": "b" * 40}

    monkeypatch.setattr(audit, "get", get)
    monkeypatch.setattr(audit, "api", api)
    monkeypatch.setenv("GITHUB_RUN_ID", "456")
    monkeypatch.setenv("GITHUB_SHA", "c" * 40)
    return reads, writes


def test_duplicate_readback_preserves_the_collecting_run(monkeypatch):
    reads, writes = install_fixture(monkeypatch, dict(LIVE, run=123, commit="d" * 40))
    audit.audit()
    assert reads == ["/forecast.json", "/snapshots/" + LIVE["hash"] + ".json"]
    assert not writes


def test_failed_workflow_with_a_saved_receipt_can_be_reverified(monkeypatch):
    _, writes = install_fixture(monkeypatch, dict(LIVE, run=123, commit="d" * 40), conclusion="failure")
    audit.audit()
    assert json.loads(writes[0][1]["tree"][0]["content"])["run"] == 456


@pytest.mark.parametrize("change", [
    None, {"checked": "2026-12-19T04:02:00+11:00"}, {"partial": True},
    {"updated": "2026-12-19T03:30:00+11:00"}, {"cutoff": "2026-12-18"},
    {"hash": "0" * 64}, {"version": "earlier"},
])
def test_new_check_or_changed_public_fields_recorded(monkeypatch, change):
    previous = dict(LIVE, run=123, commit="d" * 40, **change) if change else None
    _, writes = install_fixture(monkeypatch, previous)
    audit.audit()
    tree, commit, ref = writes
    assert tree[0] == "git/trees" and commit[0] == "git/commits"
    assert json.loads(tree[1]["tree"][0]["content"]) == dict(LIVE, run=456, commit="c" * 40)
    assert commit[1]["parents"] == ([PARENT] if previous else [])
    if previous:
        assert ref == ("git/refs/heads/" + audit.BRANCH, {"sha": "b" * 40, "force": False})
    else:
        assert ref == ("git/refs", {"sha": "b" * 40, "ref": "refs/heads/" + audit.BRANCH})


def test_even_duplicate_receipts_require_a_valid_public_snapshot(monkeypatch):
    _, writes = install_fixture(monkeypatch, LIVE, snapshot=SNAPSHOT + b" ")
    with pytest.raises(ValueError, match="snapshot mismatch"):
        audit.audit()
    assert not writes
