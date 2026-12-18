from copy import deepcopy

import numpy as np
import pytest

from model.swing_calibration import SwingCalibration, reweight, large_swings, breakthrough_counts
from model import swing_calibration as sc


def test_switching_winner_keeps_personal_vote_without_changing_group_prior():
    candidates = [dict(id=name, primary=.15, group="Rest") for name in ("A","B","C")]
    previous = {"A": dict(elected=True, primary=300, formal=1000)}
    labels = {"A": "Independent", "B": "Shooters, Fishers and Farmers", "C": ""}
    reweight(candidates, previous, labels, ("SFF", "NAT"))
    assert sum(c["primary"] for c in candidates) == pytest.approx(.45)
    assert candidates[0]["primary"] >= .36-1e-12
    assert candidates[1]["primary"] > candidates[2]["primary"]


def fixture():
    prior = {2011: {"contrast": [-.2, .2], "Others": [-.1, .1]}}
    counts = {2011: {"Others": [1, 5], "Independents": [1, 3]}}
    profiles = {"D": [("ALP", 1, .4), ("LP", 1, .4), ("Independent", 1, .05),
                      ("X", 3, .05), ("Y", 3, .05), ("Z", 3, .05)]}
    return prior, counts, profiles


def test_rate_training_requires_same_historical_folds():
    prior, counts, profiles = fixture()
    counts[2015] = deepcopy(counts[2011])
    with pytest.raises(ValueError, match="vintage"):
        SwingCalibration(2015, prior, counts, profiles)


def test_multiple_disruptions_are_deterministic_and_conserve_votes():
    args = fixture()
    parties = ["Labor", "Coalition", "Independents", "Others", "Others", "Others"]
    support = np.tile([.4, .4, .05, .05, .05, .05], (500, 1))
    def run():
        model = SwingCalibration(2015, *args)
        model.rates = dict(Independents=1., Others=1.)
        for wave in model.party_wave.values():
            wave.fill(1)
        return model.for_seat("D")(np.random.default_rng(13), support, parties, slice(0,500))
    out = run()
    np.testing.assert_array_equal(out, run())
    assert np.all(out >= 0)
    np.testing.assert_allclose(out.sum(1), 1)
    assert np.any(out[:, :2].sum(1) == 0)


def test_large_swing_threshold_and_name_change(monkeypatch):
    def rows(a, c):
        return [dict(party=b, primary=v, formal=1000) for b,v in [("ALP",a), ("LP",c)]]
    def previous(year):
        assert year == 2015
        return {"A": rows(400,400), "B": rows(400,400)}
    monkeypatch.setattr(sc, "official", previous)
    assert large_swings(2019, {"A": rows(500,300), "B": rows(499,301),
                               "New": rows(900,0)}) == ["A"]


def test_breakthrough_rates_exclude_established_candidates():
    class Run:
        seats = {"D": dict(ids=["A","B","C"], blocs=["Independents","Others","Others"],
                           primary=[.03,.15,.02])}
    actual = {"D": [dict(candidate=k, primary=v, formal=100) for k,v in zip("ABC",[20,25,10])]}
    assert breakthrough_counts(Run(), actual) == {"Independents": [1,1], "Others": [0,1]}
