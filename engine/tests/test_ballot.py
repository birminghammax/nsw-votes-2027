import numpy as np
import pytest

from ballot.experiment import paired, redirect, seat_counts, validate
from ballot.controls import numeric


def test_directed_share_includes_proportional_part_and_preserves_ratios():
    # 40 points missing. Direct 10 to the first two candidates in a 2:1 ratio.
    # The remaining 30 split 10, 5, 15. Recipient gets 25 of the missing 40.
    source = np.array([[.20, .10, .30]])
    v, share, empty = redirect(source, np.array([.4]), np.array([True, True, False]), .25)
    np.testing.assert_allclose(v, [[.30+.1*2/3, .15+.1/3, .45]])
    np.testing.assert_allclose(share, [.25])
    assert not empty.any()
    np.testing.assert_allclose(source, [[.2, .1, .3]])


def test_fallback_and_errors():
    x = np.array([[0., 0., .6], [0., 0., 1.]])
    flag = np.array([True, True, False])
    vote, _, empty = redirect(x, np.array([.4, 0.]), flag, 1)
    np.testing.assert_allclose(vote, [[.2, .2, .6], [0., 0., 1.]])
    assert empty.tolist() == [True, False]
    with pytest.raises(ValueError, match="recipient"):
        redirect(x, np.ones(2), np.zeros(3, bool), .5)
    with pytest.raises(ValueError, match="invalid ballot"):
        validate(np.array([[-.1, 1.1]]))
    with pytest.raises(ValueError):
        redirect(np.zeros((1, 3)), np.ones(1), flag, .5)


def test_paired_majories_and_unrelated_candidates():
    a = np.full((93, 3), 4, dtype=np.int8)
    a[:47, 0] = 0
    a[:46, 1] = 1
    a[:47, 2] = 3
    b = a.copy()
    b[46] = [4, 1, 3]
    x, y = (a, *seat_counts(a)), (b, *seat_counts(b))
    assert x[-1].tolist() == [0, 4, 3] and y[-1].tolist() == [4, 1, 3]
    check = paired(x, y, list(range(93)))
    assert check["changed"] == 2 and check["transitions"][0][4] == 1
    assert check["districts"][46] == pytest.approx(2/3)
    with pytest.raises(ValueError):
        seat_counts(b[:-1])


def test_display_changes_only():
    def scenario(party, value):
        return {"seats": {"X": {"candidates": [{"id": party, "party": party, "primary": value}]}}}
    assert numeric(scenario("Liberal", .2)) == numeric(scenario("Nationals", .2))
    assert numeric(scenario("Liberal", .2)) != numeric(scenario("Liberal", .3))


def test_toy_recount_distinguishes_first_choice_from_transfers(monkeypatch):
    from ballot import experiment as e

    # Four deterministic draws per district. With One Nation absent the two remaining
    # candidates start at 30:20. Proportional gives 60:40, half directed to the
    # Coalition gives 45:55. With all three, exhaustion leaves One Nation ahead.
    n = 4
    monkeypatch.setattr(e, "N", n)
    ids = np.array([0, 1, 3])
    votes = np.tile([.3, .2, .5], (n, 1))
    matrix = np.tile(votes[:, None], (1, 93, 1))
    records = [(votes, np.arange(3), ids)] * 93
    monkeypatch.setattr(e, "district_shares", lambda *args: (records, matrix, 0.))
    ds = list(range(93))
    seat = dict(flows=np.ones((3, 3)), exhaustion=np.ones(3))
    data = {"seats": dict.fromkeys(ds, seat)}
    masks = {m: dict.fromkeys(ds, np.arange(n) < k)
             for m, k in zip(e.MODES, [0, 1, 2, 4])}
    wins, shares, extra, fallback, _ = e.count_field(
        data, None, ds, np.full(93, 1/93), None, None, masks)
    j = e.POLICIES.index("Coalition50")
    assert not fallback.any() and (wins[1, 0] == 0).all()
    assert (wins[j, 0] == 1).all() and (wins[:, 3] == 3).all()
    np.testing.assert_allclose(shares[j, 0], [.45, .55, 0., 0., 0., 0.])
    np.testing.assert_allclose(shares[j, 2], [.375, .375, 0., .25, 0., 0.])
    assert extra[j, 0] == pytest.approx(.35)
    assert (shares[:, 0, 3] == 0.).all()


def test_modal_path_keeps_ties_and_reversals():
    from ballot.report import path_changes

    rows = {"proportional": {"modal": ["Labor"]}}
    changes = [["Labor"], ["Labor", "Hung"], ["Hung"], ["Labor"]]
    for k, value in enumerate(changes, 1):
        rows["Coalition"+str(k*25)] = dict(modal=value, recipient=k/4)
    path = path_changes(rows, "Coalition")
    assert "25%" not in path and "Labor / Hung" in path
    assert path.index("50%") < path.index("75%") < path.index("100%")
