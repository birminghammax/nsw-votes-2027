from math import log

import pytest

from research_checks import check_demosau, fit_weight, independent_counts, local_prior, loss


def test_local_review_detects_changed_duplicate_and_missing_waves():
    august = ["2026-08-30", "DemosAU", 32, 25, 13, 57, 1028, 23]
    november = ["2026-11-16", "DemosAU", 30, 24, 15, 57, 1023, 22]
    check_demosau([november, august])
    for rows in ([august], [august, november, november], [august, november[:-1] + [23]]):
        with pytest.raises(ValueError):
            check_demosau(rows)


def test_local_prior_discriminates_repeat_new_and_unobserved_regions():
    previous = {"A": dict(actual=.1, region="East"), "B": dict(actual=.3, region="West")}
    assert local_prior(previous, "A", "East") == .1
    assert local_prior(previous, "C", "East") == pytest.approx(.15)
    assert local_prior(previous, "D", "North") == pytest.approx(.2)


def test_one_winner_per_district():
    rows = [dict(district=d, probability=p) for d, p in (("A", .2), ("A", .3), ("B", .6))]
    assert independent_counts(rows) == pytest.approx([.2, .5, .3])
    with pytest.raises(ValueError):
        independent_counts(rows + [dict(district="A", probability=.6)])


def test_brier_reconstruction_and_training():
    votes = [.6, .3, .1]
    truth = [0, 1, 0]
    row = dict(raw=-log(votes[1]), errors=[0]*3,
               brier=sum((p-y)**2 for p, y in zip(votes, truth)))
    for w in (0, .1, .7, 1):
        mixed = [(1-w)*p + w/3 for p in votes]
        assert loss(row, w) == pytest.approx((
            sum((p-y)**2 for p, y in zip(mixed, truth)), -log(mixed[1])))
    assert fit_weight([]) == 0
    assert fit_weight([row]) == 1
    assert fit_weight([dict(row, raw=-log(.99), brier=.0002)]) == 0
