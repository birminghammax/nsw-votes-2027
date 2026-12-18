"""Only synthetic inputs, offline transport and a temporary SQLite directory."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import socket
import sqlite3
from unittest.mock import Mock

import pytest

from readiness import intake as i

BASE = datetime(2026, 12, 21, 4, tzinfo=i.SYDNEY)
BODY = i._fixture("2026-11-01", "2026-11-06", "2026-11-09", 30, 30)


def update(changes):
    return json.dumps({**json.loads(BODY), **changes}).encode()


def records(folder):
    with closing(sqlite3.connect(folder / i.DATABASE)) as db:
        return i._log(db)[0]


def test_scheduled_synthetic_rehearsal(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("network or database access attempted")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr("nsw_votes.storage.database", forbidden)
    monkeypatch.setattr("nsw_votes.ingest.database", forbidden)
    model = Mock(side_effect=lambda rows, stamp: {"v": rows[-1][2]})
    checks = i.rehearse(tmp_path, model)
    assert checks == {"initial": "VERIFIED", "slot": "DUPLICATE_SLOT",
                      "unchanged": "UNCHANGED", "copy": "DUPLICATE",
                      "additional": "VERIFIED", "layout": "QUARANTINED",
                      "unreviewed": "PROVISIONAL", "failure": "ROLLED_BACK",
                      "correction": "VERIFIED"}
    assert model.call_count == 3
    batches = i.snapshots(tmp_path)
    assert [product["v"] for rows, at, product in batches] == [30, 35, 32]
    assert all(call.args == (rows, at) for call, (rows, at, _) in
               zip(model.call_args_list, batches, strict=True))
    logs = records(tmp_path)
    assert len(logs) == 7
    assert logs[2]["supports"] == logs[0]["slot"] and logs[2]["url"] == i.COPY
    assert logs[0]["poll"]["field_end"] == "2026-11-06"
    assert logs[0]["poll"]["effective_size"] is None
    assert logs[0]["poll"]["sponsor"] is None
    assert logs[-1]["poll"]["published_at"] == "2026-12-09T23:00:00+00:00"
    assert logs[-1]["revision"] == 2 and logs[-1]["monthly_audit_due"]
    assert batches[-1][0][-1][0] == "2026-12-08"
    assert batches[-1][0][-1][5:7] == [None, None]
    assert set(p.name for p in tmp_path.iterdir()) == {i.DATABASE}
    with closing(sqlite3.connect(tmp_path / i.DATABASE)) as db:
        tables = db.execute("SELECT name FROM sqlite_schema WHERE type='table'").fetchall()
        assert set(tables) == {("scans",), ("batches",)}
    with pytest.raises(FileExistsError):
        i.rehearse(tmp_path, model)


@pytest.mark.parametrize("change,expected", [
    ({"house": "COUNCIL"}, "EXCLUDED"),
    ({"scope": "FEDERAL"}, "EXCLUDED"),
    ({"scope": "VIC_STATE"}, "EXCLUDED"),
    ({"district": "Albury"}, "EXCLUDED"),
    ({"restricted": True}, "RESTRICTED"),
    ({"sample_size": None}, "PROVISIONAL"),
    ({"field_end": None}, "PROVISIONAL"),
    ({"published_at": None}, "PROVISIONAL"),
    ({"partial": True}, "PROVISIONAL"),
    ({"published_at": "2026-11-03T12:00+11:00"}, "QUARANTINED"),
    ({"field_start": "2026-11-07"}, "QUARANTINED"),
    ({"correction": True}, "QUARANTINED"),
    ({"approved_by": "remote"}, "QUARANTINED"),
    ({"url": i.COPY}, "QUARANTINED"),
    ({"estimates": {"primary": {"Labor": 40, "Coalition": 60}}}, "QUARANTINED"),
    ({"estimates": {"primary": {"Labor": 40, "Coalition": 90}}}, "QUARANTINED"),
])
def test_only_eligible_waves_reach_model(tmp_path, change, expected):
    body = update(change)
    assert i.scan(tmp_path, BASE, body, pytest.fail, approval=i.fingerprint(body)) == expected
    assert not i.snapshots(tmp_path)


def test_sydney_release_time_and_reviewer_bound_to_body(tmp_path):
    stamp = datetime(2026, 11, 9, 4, tzinfo=i.SYDNEY)
    assert i.scan(tmp_path, stamp, BODY, pytest.fail, approval=i.fingerprint(BODY)) == "QUARANTINED"
    assert i.scan(tmp_path, BASE, BODY, pytest.fail, approval="wrong") == "PROVISIONAL"
    assert i.scan(tmp_path, BASE + timedelta(weeks=1), BODY, pytest.fail, syndicated=True,
                  approval=i.fingerprint(BODY)) == "PROVISIONAL"
    when = (BASE + timedelta(weeks=2)).astimezone(timezone.utc)
    assert i.scan(tmp_path, when, BODY, lambda *_: {}, approval=i.fingerprint(BODY)) == "VERIFIED"
    assert i.snapshots(tmp_path)[0][1].hour == 4
    with pytest.raises(ValueError, match="out of order"):
        i.scan(tmp_path, BASE - timedelta(weeks=1), BODY, pytest.fail)
    for wrong in (BASE.replace(hour=7), BASE.replace(tzinfo=None),
                  datetime(2027, 2, 25, 4, tzinfo=i.SYDNEY)):
        with pytest.raises(ValueError):
            i.scan(tmp_path, wrong, BODY, pytest.fail)


def test_refuse_public_storage_and_challenges(tmp_path):
    with pytest.raises(ValueError, match="ignored private"):
        i._database(i.Path(i.__file__).resolve().parents[2] / "frontend" / "public")
    assert i.scan(tmp_path, BASE, b"captcha", pytest.fail) == "RESTRICTED"
    assert i.scan(tmp_path, BASE + timedelta(weeks=1), b"", pytest.fail) == "QUARANTINED"
    assert all(r["http"] == 200 for r in records(tmp_path))
    assert not i.snapshots(tmp_path)


def test_conflicts_and_stale_errors_preserve_good_snapshot(tmp_path):
    i.scan(tmp_path, BASE, BODY, lambda *_: {"good": True}, approval=i.fingerprint(BODY))
    first = i.snapshots(tmp_path)
    for week, changes in enumerate([
        {"sample_size": 1001}, {"wave_id": "alias"},
        {"sample_size": 1001, "correction": True},
        {"sample_size": 1001, "correction": True, "field_start": "2026-10-31",
         "published_at": "2026-11-10T10:00+11:00"},
    ], 1):
        body = update(changes)
        assert i.scan(tmp_path, BASE + timedelta(weeks=week), body, pytest.fail,
                      approval=i.fingerprint(body)) == "QUARANTINED"
    assert i.snapshots(tmp_path) == first


def test_expired_wave_is_retained_for_audit_only(tmp_path):
    old = i._fixture("2026-08-01", "2026-08-06", "2026-08-09", 30, 30)
    assert i.scan(tmp_path, BASE, old, pytest.fail, approval=i.fingerprint(old)) == "VERIFIED"
    assert not i.snapshots(tmp_path)
    i.scan(tmp_path, BASE + timedelta(weeks=1), BODY, lambda *_: {}, approval=i.fingerprint(BODY))
    assert len(i.snapshots(tmp_path)[0][0]) == 1


@pytest.mark.parametrize("sql", ["UPDATE scans SET sha='drift'", "UPDATE batches SET payload='{}'",
                                 "DELETE FROM batches"])
def test_replay_rejects_change_to_inputs_or_output(tmp_path, sql):
    i.scan(tmp_path, BASE, BODY, lambda *_: {}, approval=i.fingerprint(BODY))
    with closing(sqlite3.connect(tmp_path / i.DATABASE)) as db, db:
        db.execute(sql)
    with pytest.raises(ValueError, match="changed private"):
        i.snapshots(tmp_path)
