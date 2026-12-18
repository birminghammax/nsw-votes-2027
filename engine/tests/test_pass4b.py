"""Offline checks for the Stage C research freeze, using synthetic ballots."""
from dataclasses import asdict, fields
from datetime import date
import json

import pytest

from audit_pass4 import release_score
import pass4b
from pass4.evidence import REGION, write_once
from pass4.fit import fit
from pass4.metrics import gates


def test_earlier_only_parameters_and_no_opv(monkeypatch):
    # Nonempty regional evidence must have no bearing on Stage C.
    cells = {"x": {"a": (8, 10), "b": (1, 10)}}
    monkeypatch.setattr(pass4b, "inputs", lambda y: (cells, cells, []))
    train = {2011: ([("a", "Labor", False, .1), ("b", "Labor", False, -.1)],
                    [(.1, .07)])}
    params, _ = pass4b.calibrate(2015, train)
    ref = asdict(fit(2015, train, cells, cells))
    assert ref.pop("opv_shrinkage") is not None
    assert asdict(params) == ref
    assert len(fields(params)) == 5 and params.opv_shrinkage is None
    with pytest.raises(ValueError):
        pass4b.calibrate(2011, train)
    with pytest.raises(TypeError):
        pass4b.Parameters(**ref, opv_shrinkage=1)


def test_no_regional_cells_reach_historical_or_forward(monkeypatch):
    def check(year, params, flows, stage, sources):
        assert stage == "C" and not flows
        return year
    monkeypatch.setattr(pass4b.fields, "prepare", check)
    for year in (2011, 2015, 2019, 2023, 2027):
        assert pass4b.prepare(year, None) == year


def test_score_before_reconcile_and_keep_statewide_opv(tmp_path, monkeypatch):
    day = date(2027, 2, 25)
    seats = list(REGION)[:93]
    ballot = {d: {"a": "ALP", "b": "LP"} for d in seats}
    ballot[seats[0]].update(c="NP", d="One Nation")
    params = pass4b.Parameters(.5, .04, .1, .8, 5)
    initial = dict(cutoff="2026-12-18", rates=dict.fromkeys(seats, .2),
                   last=dict.fromkeys(seats, 0), params=asdict(params))
    pin = write_once(tmp_path/"pre-nomination.json", initial)
    with pytest.raises(FileNotFoundError):
        pass4b.nominated_field(tmp_path, ballot, day, day, pin)
    release_score(tmp_path, ballot, day, day, pin)
    monkeypatch.setattr(pass4b, "prepare",
                        lambda y, p: (dict(seats={d: {} for d in seats}), {}, set()))
    monkeypatch.setattr(pass4b, "official", lambda y: {d: [] for d in seats})
    monkeypatch.setattr(pass4b.fields, "register", lambda *args: {})
    monkeypatch.setattr(pass4b.fields, "flow_model", lambda y: lambda a, b: (.42, .61))
    data, deploy = pass4b.nominated_field(tmp_path, ballot, day, day, pin)
    assert deploy == params
    dual = data["seats"][seats[0]]
    assert dual["exhaustion"] == [.42]*4 and dual["flows"][1][2] == .61
    assert len(data["seats"][seats[1]]["candidates"]) == 2
    ballot[seats[0]].pop("c")
    with pytest.raises(ValueError, match="score official ballot"):
        pass4b.nominated_field(tmp_path, ballot, day, day, pin)


def test_same_three_mandatory_failures():
    frozen = json.loads('{"80":{"covered":18},"95":{"covered":20,"interval_score":11}}')
    frozen.update(correct=331, brier=.166971, raw=.35143, half=.35095, minimum=1e-8,
                  outside=.148303)
    decision = gates([frozen]*3, {"outside": .147419})
    assert {k for k, passed in decision.items() if not passed} == {"brier", "outside", "coverage95"}
