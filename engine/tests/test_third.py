from copy import deepcopy
from types import SimpleNamespace

import numpy as np
import pytest

from model.third import candidates, regional, scenarios


def test_register_separates_status_and_upper_house():
    rows = [(b, d, name) for b, _, mapping in candidates.SOURCES for d, name in mapping.items()]
    assert len(rows) == len(set(rows)) == 76
    assert len({d for _,d,_ in rows}) == 60
    assert {d for b,d,_ in rows if b == "One Nation"} == {
        "Cessnock", "Bathurst", "Dubbo", "Penrith", "Camden"}
    assert all("Council" not in d for _,d,_ in rows)


def test_announcements_cannot_leak_into_past_or_replace_another_party():
    slot = dict(party="One Nation", id="One Nation slot", primary=.09)
    data = dict(day="2027-03-13", cutoff="2026-12-18", seats={"Camden": {"candidates":[slot]}})
    sources = [("One Nation", "https://example.org", {"Camden":"Example"})]
    for bad in (dict(day="2023-03-25"), dict(cutoff="2026-12-17")):
        with pytest.raises(ValueError):
            candidates.apply(dict(data, **bad), {}, sources)
    with pytest.raises(ValueError):
        candidates.apply(deepcopy(data), {}, sources*2)
    with pytest.raises(ValueError):
        candidates.apply(deepcopy(data), {}, [("Greens", *sources[0][1:])])
    record, = candidates.apply(data, {}, sources)
    assert record["status"] == "party_announced" and slot["primary"] == .09
    assert slot["id"] == "Example"


def test_prior_results_and_proportional_changes():
    for year, evidence in regional.EVIDENCE.items():
        assert all(year-4 < old < year and 0 < v < n for old,_,_,v,n,_ in evidence)
    cs = [dict(primary=x) for x in (.3, .1, .6)]
    regional.replace_shares(cs, {1:.4})
    np.testing.assert_allclose([c["primary"] for c in cs], [.2, .4, .4])
    with pytest.raises(ValueError):
        regional.replace_shares(cs, {0:.5,1:.6})


def test_conditional_swing_preserves_weighted_state_and_changes_location(monkeypatch):
    monkeypatch.setattr(scenarios, "CFG", SimpleNamespace(seed=22, draws=500, drift_sd_30d=.01, seat_sd=.025))
    monkeypatch.setattr(scenarios, "aggregate", lambda *args: dict(mean=[.75,.25], sd=[.01,.01]))
    def prior(y):
        assert y == 2023
        return {k:[dict(formal=v, primary=v//10, party="One Nation")] for k,v in zip("AB",[100,200])}
    monkeypatch.setattr(scenarios, "official", prior)
    data = dict(day="2027-03-13", cutoff="2026-12-18", groups=["Rest","One Nation"], polls=[],
                seats={k:dict(candidates=[dict(party=b)]) for k,b in zip("AB",["Nationals","Labor"])})
    x,w,t = scenarios.targets(data, ["A","B"], 0, 0)
    y,_,u = scenarios.targets(data, ["A","B"], .05, .1)
    np.testing.assert_allclose(y@w, u)
    np.testing.assert_allclose(y@w-x@w, .05)
    np.testing.assert_allclose(u-t, .05)
    assert y[:,0].mean()-x[:,0].mean() > .05
    assert y.min() >= 0 and y.max() <= 1


def test_regional_stress_does_not_change_protected_share():
    out = np.array([[.4,.2,.4],[0.,1.,0.]])
    scenarios.redistribute(out, 1, np.array([.3,.25]))
    scenarios.redistribute(out, 0, np.array([.6,.2]), 1)
    np.testing.assert_allclose(out, [[.6,.3,.1],[.2,.25,.55]])
    with pytest.raises(ValueError):
        scenarios.redistribute(out, 0, np.array([.95,1]), 1)
