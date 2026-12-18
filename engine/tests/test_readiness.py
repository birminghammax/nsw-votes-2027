"""No election outcomes, network or persistent writes required."""
from datetime import datetime
import json
from pathlib import Path

import numpy as np
import pytest

import pass4b
from pass4 import draws, review
from readiness import diagnostics, experiment as e, intake, lock, scenarios, update
from private_update import isolation


def seat():
    parties = ["Labor", "Liberal", "Independents", "One Nation"]
    cs = [dict(id=str(i), party=p, label=p, group=g, primary=v)
          for i, (p, g, v) in enumerate(zip(parties, ["Labor", "Coalition", "Rest", "Rest"],
                                            [.42, .33, .15, .1]))]
    return dict(candidates=cs, region="Sydney west", flows=(1-np.eye(4)).tolist(),
                exhaustion=[.6]*4)


def test_boundary_fallback_and_absent_party():
    data = dict(seats={d: seat() for d in ("Camden", "Penrith", "Parramatta")})
    old = {"Camden": [dict(primary=10, formal=100, party="One Nation")],
           "Penrith": [dict(primary=20, formal=100, party="One Nation")],
           "Parramatta": [dict(primary=50, formal=100, party="ALP")]}
    profiles = e.geography(data, old, True)
    assert profiles["Camden"]["local"] == pytest.approx(6216/46492)
    assert profiles["Penrith"]["kind"] == "uncertain"
    assert profiles["Penrith"]["local"] is None
    assert profiles["Parramatta"]["kind"] == "new"
    assert profiles["Parramatta"]["flat"] == pytest.approx(.15)
    assert e.geography(data, old)["Penrith"]["local"] == .20
    source = seat()
    changed = e.change(source, profiles["Penrith"])
    p = [c["primary"] for c in changed["candidates"]]
    assert p[-1] == pytest.approx(.15) and sum(p) == pytest.approx(1)
    assert p[0]/p[1] == pytest.approx(.42/.33)
    assert source == seat() and e.change(source, e.geography(data, {})["Camden"]) is source


def test_centred_errors_use_full_territory():
    rows = [{"kind": "new", "actual": .05, "flat": .1},
            {"kind": "repeat", "actual": .15, "flat": .1, "local": .15}]
    stats = diagnostics.evaluate(rows)
    assert stats["new"]["flat"]["centred_mae"] == pytest.approx(.05)
    assert stats["repeat"]["flat"]["rank_correlation"] is None
    assert "local" not in stats["new"]


def test_scale_is_pooled_and_cold_start_is_frozen():
    assert e.dispersion({}) is None and e.dispersion({2011: [.1, .1]}) is None
    assert e.dispersion({2011: [-.1, .1], 2015: [.5, .5]}) == pytest.approx(.1/np.sqrt(2))
    with pytest.raises(ValueError, match="vintage"):
        e.fold(2011, {}, {2011: [.1]})
    assert e.classify("IND", True) == "incumbent"
    assert e.classify("LP", True) == "former"
    assert e.classify("IND", False) == e.classify("LP", False) == "challenger"


def test_control_matches_frozen_joint_and_conditional_estimator():
    params = pass4b.Parameters(.5, .05, .4, .8, None)
    args = ("Example", seat(), np.zeros((5000, 3)), ["Labor", "Coalition", "Rest"], params, 4713)
    reference = draws.district(*args)
    result = e.district(*args)
    assert result[0] == reference[0]
    for arr, expected in zip(result[1:], reference[1:]):
        np.testing.assert_array_equal(arr, expected)
    altered = e.district(*args, independent_sd=.1)
    assert not np.array_equal(result[1], altered[1])
    assert min(altered[0]["win"]) > 0 and sum(altered[0]["win"]) == pytest.approx(1)
    raw0, _, _, _ = e.raw_votes(*args, None)
    raw1, _, _, _ = e.raw_votes(*args, .1)
    np.testing.assert_array_equal(raw0[:, [0, 1, 3]], raw1[:, [0, 1, 3]])


def test_reassignment_dual_field_and_majority():
    full = np.array([[.1, .3, .4, .2]])
    codes = np.array([0, 0, 1, 2])
    np.testing.assert_allclose(scenarios.remove(full, 3, codes, 0), [[.15, .45, .4]])
    np.testing.assert_allclose(scenarios.remove(full, 3, codes), [[.125, .375, .5]])
    with pytest.raises(ValueError, match="missing alternative"):
        scenarios.remove(full, 3, codes, 8)
    totals = np.array([[47, 46, 0, 0, 0, 0], [46, 46, 0, 0, 1, 0], [0, 0, 0, 0, 93, 0]])
    assert scenarios.outcome(totals).tolist() == [0, 4, 4]
    with pytest.raises(ValueError, match="seat totals"):
        scenarios.outcome(totals + 1)


def test_protocol_and_input_drift(monkeypatch, tmp_path):
    monkeypatch.setattr(lock.frozen, "OUT", tmp_path)
    with pytest.raises(FileNotFoundError):
        lock.verify()
    assert not list(tmp_path.iterdir())
    (tmp_path / "freeze.json").write_text("{}")
    with pytest.raises(ValueError, match="freeze changed"):
        lock.verify()
    pins = tmp_path / "pins.json"
    pins.write_text(json.dumps({"engine/readiness/intake.py": "changed"}))
    monkeypatch.setattr(update, "PINS", pins)
    with pytest.raises(ValueError, match="adapter source drift"):
        update.check_sources()


def test_scope_and_input_guard(monkeypatch):
    stamp = datetime(2026, 12, 21, 4, tzinfo=intake.SYDNEY)
    rows = [["2026-11-09", intake.FIRM, 30, 30, 10, None, None, 20]]
    for kwargs in ({"model": "v1"}, {"products": ("PUBLIC",)}):
        with pytest.raises(ValueError, match="unsupported"):
            update.forecast(rows, stamp, **kwargs)
    with pytest.raises(ValueError, match="pre-nomination"):
        update.forecast(rows, stamp.replace(year=2027))
    with pytest.raises(ValueError, match="invalid mock"):
        update.forecast([["2026-12-22", *rows[0][1:]]], stamp)
    monkeypatch.setattr(update, "check_sources", lambda: {})
    monkeypatch.setattr(update, "field", lambda: (dict(config={}), None, {}))
    with pytest.raises(ValueError, match="manifest mismatch"):
        update.forecast(rows, stamp, expected={"data": "tampered"})


def test_private_only_and_future_data_guard():
    for event, args in [("socket.connect", ()), ("sqlite3.connect", ("public.sqlite",)),
                        ("open", ("frontend/public/foo", "wb", 0)),
                        ("open", ("frontend/app/api/example.ts", "a", 0))]:
        with pytest.raises(PermissionError):
            isolation(event, args)
    with review.prediction(2019, "2019-03-23"):
        with pytest.raises(ValueError, match="forbidden"):
            review.guard("open", (".local-data/2019.csv",))
    assert "pipeline.publish" not in Path(update.__file__).read_text()
    assert "pipeline.publish" not in Path(intake.__file__).read_text()
