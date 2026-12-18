from datetime import date

import pytest

from model import counts, replay


def test_ballot_projection_invariant_to_votes_order_and_outcomes(tmp_path, monkeypatch):
    monkeypatch.setattr(counts, "ROOT", tmp_path)
    monkeypatch.setitem(counts.YEARS, 2011, 93)
    rows = [f"d{i},name{i},IND,{i},0" for i in range(93)]
    path = tmp_path/"2011.csv"
    header = "district,candidate,party,primary,elected\n"
    path.write_text(header+"\n".join(rows))
    original = counts.ballots(2011)
    path.write_text(header+"\n".join(r.rsplit(",", 2)[0]+",999,1" for r in reversed(rows)))
    assert counts.ballots(2011) == original
    assert original["d0"] == {"name0": "IND"}


def test_exclusion_balance_and_tcp():
    rows = [dict(candidate=k, primary=p, tcp=t, exhausted=2)
            for k, p, t in [("A", 10, None), ("B", 20, 23), ("C", 30, 35)]]
    series = [[10], [20, 3, 23], [30, 5, 35]]
    assert counts.check_rounds(rows, series, [2, 2])[0]["to"] == {"B": 3, "C": 5}
    with pytest.raises(ValueError, match="unbalanced"):
        counts.check_rounds(rows, series, [3, 3])
    rows[1]["tcp"] = 22
    with pytest.raises(ValueError, match="final counts"):
        counts.check_rounds(rows, series, [2, 2])


@pytest.mark.parametrize("year", [2011, 2015, 2019, 2023, 2027])
def test_transfer_training_strictly_earlier(year, monkeypatch):
    seen = []
    def load(key):
        seen.append(key)
        if key.startswith("ballot"):
            return {"D": {"A": "ALP", "B": "LP"}}
        return {"D": [dict(source="A", pile=4, exhausted=2, to={"B": 2})]}
    monkeypatch.setattr(replay, "read", load)
    estimate = replay.flow_model(year)
    assert seen == [f"{prefix}{y}" for y in range(2011, year, 4) for prefix in ("ballot", "rounds")]
    assert 0 < estimate("One Nation", "Labor")[0] < 1


def test_poll_date_and_split_guards():
    row = ["2026-12-01", "A", 30, 25, 10, None, None, 25]
    with pytest.raises(ValueError, match="future"):
        replay.aggregate([row], date(2026, 11, 30), replay.GROUPS, False)
    row[-1] = None
    with pytest.raises(ValueError, match="missing"):
        replay.aggregate([row], replay.AS_OF, replay.GROUPS, False)
