"""Synthetic tests. No private checkout, returns or network required."""
from dataclasses import fields
import numpy as np
import pytest

from pass4.draws import district, survival, quantile, stream
from pass4.evidence import (AREAS, REGION, continuity, identity, personal,
                            standard, write_once)
from pass4.fields import announcements, official_field
from pass4.fit import (Parameters, fit, nomination_rates, recruitment,
                       pooling, regional_opv)
from pass4.metrics import gates, score_one


def fixture():
    cs = [dict(id=str(i), party=b, group=g, primary=p, label=b)
          for i, (b, g, p) in enumerate([("Nationals", "Coalition", .45),
                                         ("Labor", "Labor", .36),
                                         ("Greens", "Greens", .12),
                                         ("One Nation", "Rest", .07)])]
    return dict(candidates=cs, region="Hunter", flows=(1-np.eye(4)).tolist(),
                exhaustion=[.5]*4)


def simulate_test(s, mask=None, n=20000):
    return district("A", s, np.zeros((n, 4)), ["Coalition", "Labor", "Greens", "Rest"],
                    Parameters(local_scale=.08, regional_correlation=.2), 4713, mask)


def test_positive_tail_and_inverse():
    p = np.array([1e-20, 1e-10, .1, .5, .9, .999999])
    np.testing.assert_allclose(survival(-quantile(p)), p, rtol=1e-11)
    assert survival(np.array([1e8]))[0] > 0


def test_native_agrees_with_ordinary_draws():
    seat, _, _ = simulate_test(fixture())
    counts = np.sum(seat["winner_runner_counts"], axis=1)
    np.testing.assert_allclose(seat["win"], counts/20000, atol=.01)
    assert min(seat["win"]) > 0
    s = fixture()
    s["candidates"][3]["primary"] = 0
    s["candidates"][0]["primary"] += .07
    native, _, _ = simulate_test(s, n=1000)
    assert native["win"][3] > 0


def test_structural_absence():
    seat, wins, _ = simulate_test(fixture(), np.zeros(20000, bool))
    assert seat["primary"][-1] == seat["win"][-1] == 0
    assert 3 not in wins and np.sum(seat["winner_runner_counts"], axis=0)[3] == 0
    mask = np.arange(20000) % 2 == 0
    seat, wins, _ = simulate_test(fixture(), mask)
    assert (wins[~mask] != 3).all() and seat["win"][-1] > 0


def test_sole_coalition_and_name_invariance():
    s = fixture()
    before, w, m = simulate_test(s)
    s["candidates"][0].update(id="A", party="Liberal", label="LP")
    s["candidates"][2]["id"] = "new name"
    after, ww, mm = simulate_test(s)
    assert dict(before, ids=after["ids"]) == after
    assert np.array_equal(w, ww) and np.array_equal(m, mm)


def test_real_dual_field():
    s = fixture()
    s["candidates"][3].update(party="Liberal", group="Coalition")
    seat, w, _ = simulate_test(s)
    assert seat["blocs"].count("Coalition") == 2 and {0, 3} <= set(w)


def test_names_and_geography():
    assert identity("2011-11-19", "ROBINSON") != "robinson christine"
    assert identity("2012-08-25", "FARUQI Mehreen") != "faruqi osman"
    assert identity("2000-01-01", "SURNAME") is None
    assert len(REGION) == sum(len(s.split("|")) for s in AREAS.values())
    assert standard({"a": "C", "b": "L"})
    assert not standard({"a": "N", "b": "L"})


@pytest.mark.parametrize("won", [False, True])
@pytest.mark.parametrize("comparable", [False, True])
def test_same_blend_no_winner_floor(won, comparable):
    s = fixture()["candidates"]
    people = {"1": ("ALP", .46, won)}
    records = continuity(s, ["NP", "ALP", "GNS", "One Nation"], [],
                         ("day", comparable, people), {}, .3, "Hunter")
    assert records[0]["won"] == won
    assert s[1]["primary"] == pytest.approx(.39 if comparable else .36)
    assert sum(c["primary"] for c in s) == pytest.approx(1.)


def test_switch_personal_component():
    assert personal(.3, "Shooters", "IND", {"Shooters": .1}) == pytest.approx(.2)
    assert personal(.3, "Shooters", "Shooters", {}) == .3
    assert personal(.3, "IND", "Shooters", {}) == .3


def test_budget_cold_start_and_guard():
    assert len(fields(Parameters)) == 6
    assert fit(2011, {}, {}, {}) == Parameters()
    with pytest.raises(ValueError):
        fit(2015, {2015: ([], [])}, {}, {})
    p = fit(2015, {2011: ([], [(.1, .07)])}, {}, {})
    assert p.continuity_weight == pytest.approx(.7)


def test_exposure_and_exhaustion_shrinkage():
    s = fixture()
    regional_opv(s, {("Greens", None): {"Hunter": (20, 100)},
                     ("Greens", "Labor"): {"Hunter": (20, 80)}}, 100)
    assert s["exhaustion"][2] == pytest.approx(.35)
    assert s["flows"][2][1] == pytest.approx(120/180)
    assert s["flows"][2][0] == 1 and s["flows"][2][2] == 0
    assert pooling({}) is None
    assert pooling({"g": {"r1": (20, 100), "r2": (70, 100)}}) > 0


def test_common_nomination_draw_and_assumptions():
    ds = ["Sydney", "Balmain", "Newtown", "Coogee"]
    slates = [dict(zip(ds, z)) for z in ((1, 0, 0, 0), (1, 1, 1, 0))]
    rates = nomination_rates(ds, slates, 2)
    masks = {mode: recruitment(rates, {"Sydney"}, stream(1), 10000, mode, slates)
             for mode in ("historical", "announced", "expanded", "full")}
    assert masks["announced"]["Sydney"].all() and not masks["historical"]["Sydney"].all()
    assert masks["full"]["Coogee"].all()
    assert masks["announced"]["Coogee"].mean() < masks["expanded"]["Coogee"].mean()
    assert np.corrcoef(*[masks["historical"][d] for d in ds[1:3]])[0, 1] > 0


def test_freeze_conflicts(tmp_path):
    p = tmp_path/"record.json"
    assert write_once(p, [1]) == write_once(p, [1])
    with pytest.raises(ValueError):
        write_once(p, [2])


def test_prospective_guard():
    from datetime import date
    with pytest.raises(ValueError):
        official_field({}, {}, date(2027, 2, 25), date(2027, 2, 24), {}, Parameters(), {})
    with pytest.raises(ValueError):
        announcements({"cutoff": "2026-12-17"}, {}, [])


def test_native_not_half_count():
    s = dict(ids=["a", "b"], win=[.999, .001], primary=[.8, .2],
             winner_runner_counts=[[0, 50000], [0, 0]])
    row = score_one(s, "b", {"a": .4, "b": .6})
    assert row["zero"] == 1 and row["raw"] == -np.log(.001)
    assert row["half"] > row["raw"]


def test_gate_endpoints():
    item = dict(correct=330, brier=.165, outside=.2, raw=.4, minimum=1e-9, half=.365,
                **{"80": dict(covered=18), "95": dict(covered=21, interval_score=11.41)})
    assert all(gates([item]*3, item).values())
    assert not gates([item, dict(item, correct=334)], item)["seeds"]


def test_score_then_reconcile_official_nominations(tmp_path, monkeypatch):
    from datetime import date
    from audit_pass4 import release_score
    from pass4 import fields as ballots
    ds = list(REGION)[:93]
    before = dict(cutoff="2026-12-18", rates=dict.fromkeys(ds, .2), last=dict.fromkeys(ds, 0))
    pin = write_once(tmp_path/"pre-nomination.json", before)
    day = date(2027, 2, 25)
    field = {d: {"a": "ALP", "b": "LP"} for d in ds}
    field[ds[0]].update(c="NP", d="One Nation")
    with pytest.raises(ValueError):
        release_score(tmp_path, field, day, day, "wrong")
    scores = release_score(tmp_path, field, day, day, pin)
    assert scores["persistence"] == pytest.approx(1/93)
    monkeypatch.setattr(ballots, "flow_model", lambda y: lambda a, b: (.5, .5))
    monkeypatch.setattr(ballots, "register", lambda *args: {})
    data = dict(seats={d: fixture() for d in ds})
    past = {d: [dict(candidate="a", party="ALP", primary=5, formal=10),
                dict(candidate="b", party="LP", primary=5, formal=10)] for d in ds}
    new = official_field(data, field, day, day, past, Parameters(), {})
    cs = new["seats"][ds[0]]["candidates"]
    assert [c["party"] for c in cs] == ["Labor", "Liberal", "Nationals", "One Nation"]
    assert cs[1]["primary"] == cs[2]["primary"]
    assert len(new["seats"][ds[1]]["candidates"]) == 2
    assert len(data["seats"][ds[1]]["candidates"]) == 4
