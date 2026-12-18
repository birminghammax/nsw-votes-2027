from datetime import timedelta
from hashlib import sha256
import json

import pytest
import path_a_handover as guard


def test_review_before_scoring_and_same_order_before_adoption(tmp_path, monkeypatch):
    districts = [str(i) for i in range(93)]
    before = dict(cutoff="2026-12-18", rates=dict.fromkeys(districts,.3), last=dict.fromkeys(districts,0))
    monkeypatch.setattr(guard, "ENTRY", guard.write_once(tmp_path/"pre-nomination.json", before))
    field = {d: {"a":"ALP", "b":"One Nation"} for d in districts}
    raw = json.dumps(field).encode()
    monkeypatch.setattr(guard, "REVIEWS", tmp_path.parent)
    now = guard.EARLIEST
    record = dict(source="https://elections.nsw.gov.au/fixture", field=sha256(raw).hexdigest(),
                  released=now.isoformat(), verified=True, reviewer="fixture")
    for changed in [dict(verified=False), dict(reviewer=""), dict(field="other"),
                    dict(released=(now-timedelta(minutes=1)).isoformat())]:
        with pytest.raises(ValueError):
            guard.handover(tmp_path, raw, dict(record, **changed), now)
    with pytest.raises(FileNotFoundError):
        guard.handover(tmp_path, raw, record, now, adopt=True)
    assert not (tmp_path/"nomination-score.json").exists()
    scores = guard.handover(tmp_path, raw, record, now)
    assert scores["universal"] == 0
    monkeypatch.setattr(guard, "nominated_field", lambda root, ballot, *args: ballot)
    assert guard.handover(tmp_path, raw, record, now, adopt=True) == field
    field["0"] = {"b":"One Nation", "a":"ALP"}
    changed = json.dumps(field).encode()
    with pytest.raises(ValueError, match="different review"):
        guard.handover(tmp_path, changed, dict(record, field=sha256(changed).hexdigest()), now, adopt=True)
    with pytest.raises(ValueError, match="duplicate"):
        guard.pairs([("A","One Nation"), ("A","ALP")])
