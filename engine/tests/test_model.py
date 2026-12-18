"""Artificial election inputs only. Never import into the evidence store."""
import copy
import json
import time

import numpy as np
import pytest

from model import Config, instant, polling_average
from model.simulation import simulate, opv
from model.backtest import DATES, METHODS, evaluate, report, score
from model.__main__ import save


def fixture():
    poll = dict(scope="NSW_STATE", house="ASSEMBLY", tier="VERIFIED", wave="a",
                revision=1, review_id=1, published_at="2023-03-01T10:00+11:00",
                reviewed_at="2023-03-01T11:00+11:00", field_end="2023-03-01",
                mode="test", pollster="A", sample_size=1000,
                estimates={"primary": {"Labor": .4, "Coalition": .4, "Others": .2}})
    seat = dict(region="a", candidates=[
        dict(id="a", party="Labor", primary=.4, incumbent=True),
        dict(id="b", party="Liberal", primary=.3),
        dict(id="c", party="Nationals", primary=.1),
        dict(id="d", party="Independents", group="Others", primary=.2)],
        exhaustion=[.5]*4, flows=[[0,1,1,2],[1,0,3,1],[1,3,0,1],[2,1,1,0]])
    return dict(as_of="2023-03-02T13:00+11:00", election_day="2023-03-25",
                baseline_year=2019, available_at=poll["reviewed_at"], tier="VERIFIED",
                prior=poll["estimates"]["primary"].copy(), polls=[poll],
                seats={str(i): copy.deepcopy(seat) for i in range(93)})


@pytest.fixture(scope="module")
def run():
    start = time.perf_counter()
    result = simulate(fixture())
    summary = result.road()
    elapsed = time.perf_counter()-start
    print(f"50,000 x 93 x 4, including summary: {elapsed:.2f}s")
    assert elapsed < 180
    return result, summary


def test_engine(run):
    r, s = run
    assert r.winners.shape == (50000,93)
    assert sum(s["counts"].values()) == 50000
    assert sum(s["probabilities"].values()) == pytest.approx(1)
    assert sum(sum(x) for x in s["tipping_counts"].values()) == 50000-s["counts"]["Hung"]
    assert all(sum(x["counts"]) == 50000 for x in s["seat_distribution"].values())
    assert all(sum(x) == pytest.approx(1) for x in zip(*s["win"].values()))
    assert all(np.sum(x["winner_runner_counts"]) == 50000 for x in r.seats.values())
    cond = r.road({"1": ("Labor", True), "2": ("Labor", False)})
    assert 0 < cond["draws"] < 50000
    assert cond["win"]["Labor"][r.districts.index("1")] == 1
    assert cond["win"]["Labor"][r.districts.index("2")] == 0
    replay = simulate(fixture())
    assert np.array_equal(replay.winners, r.winners)
    assert np.array_equal(replay.margins, r.margins)
    assert replay.road() == s
    now = simulate(fixture(), "NOWCAST")
    assert now.average == r.average
    assert not np.array_equal(now.winners, r.winners)


def test_opv():
    primary = np.array([[.36,.24,.1,.3],[.36,.1,.24,.3]])
    flows = np.array([[0,1,1,1],[0,0,1,1],[1,0,0,0],[1,1,1,0]])
    w, r, m, e = opv(primary, flows, np.array([0.,0.,1.,0.]))
    assert w.tolist() == [3, 0]
    assert r.tolist() == [0, 3]
    assert e == pytest.approx([.1,.29])
    assert m == pytest.approx([.18/.9,.01/.71])


def test_asof_and_weights():
    d = fixture()
    p = d["polls"][0]
    q = dict(p, wave="b", pollster="B", review_id=2, effective_size=500, mode="B",
             field_end="2023-01-30", estimates={"primary": {
                 "Labor": .45, "Coalition": .27, "Others": .18, "Undecided": .1}})
    future = dict(p, revision=2, tier="EXCLUDED", reviewed_at="2023-03-03T10:00+11:00")
    cfg = Config(mode_precision={"B": 2}, house_bias={"A": {"Labor": .1, "Coalition": -.1}})
    def avg(*rows):
        return polling_average(rows, list(d["prior"]), instant(d["as_of"]), cfg)

    a = avg(p, p, q, future, dict(q, wave="z", scope="FEDERAL"))
    assert a["weights"]["2"] == pytest.approx(450/1450)
    assert a["mean"][0] == pytest.approx((300+225)/1450)
    assert avg(dict(p, overlap_group="x"), dict(q, overlap_group="x"))["sd"][0] > a["sd"][0]
    with pytest.raises(ValueError):
        avg(p, dict(future, reviewed_at=p["reviewed_at"]))


def test_guards():
    with pytest.raises(ValueError):
        Config(draws=49999)
    d = fixture()
    with pytest.raises(ValueError):
        simulate(dict(d, available_at="2023-03-03T10:00+11:00"))
    d["seats"].pop("0")
    with pytest.raises(ValueError):
        simulate(d)


def test_unrelated(run):
    r, _ = run
    fake = copy.copy(r)
    fake.winners = np.full((1,93), r.blocs.index("Independents"))
    fake.margins = r.margins[:1]
    assert fake.road()["counts"]["Hung"] == 1
    fake.blocs = ["Greens"]
    fake.winners[:] = 0
    assert fake.road()["counts"]["Other"] == 1


def test_walk_forward(tmp_path):
    header = "year,district,candidate,party,primary,tcp,elected,formal,informal,exhausted"
    for target in DATES:
        year = target[:4]
        d = json.loads(json.dumps(fixture()).replace("2023-", year+"-"))
        d.update(election_day=target, baseline_year=int(year)-4)
        (tmp_path/f"{year}.json").write_text(json.dumps(d))
        lines = [header]
        for name, seat in d["seats"].items():
            for c in seat["candidates"]:
                lines.append(f"{year},{name},{c['id']},{c['party']},{round(c['primary']*100)},,"
                             f"{int(c['id']=='a')},100,,")
        (tmp_path/f"{year}.csv").write_text("\n".join(lines))
    output = report(tmp_path)
    for method in METHODS:
        assert output.count(f"### {method}") == 4
    assert output.count('"calibration"') == 12
    with pytest.raises(ValueError, match="pre-election"):
        evaluate(dict(d, as_of=target+"T00:00+11:00"), target, b"")
    d["seats"]["1"]["local"] = {"available_at": target+"T00:00+11:00"}
    with pytest.raises(ValueError, match="future evidence"):
        simulate(d)


def test_manifest(tmp_path):
    path = tmp_path/"test.json"
    d = fixture()
    del d["election_day"]
    d["config"] = {"seed": 17}
    path.write_text(json.dumps(d))
    output = tmp_path/"run"
    save(path, output, "NOWCAST")
    manifest = json.loads((output/"manifest.json").read_text())
    assert manifest["config"]["seed"] == 17
    assert (output/"inputs.json").read_bytes() == path.read_bytes()
    with np.load(output/"draws.npz") as draws:
        assert draws["winners"].shape == (50000,93)
    with pytest.raises(FileExistsError):
        save(path, output, "POLLING_AVERAGE")


def test_scoring_and_effects():
    d = fixture()
    d["config"] = dict(common_sd=0, pollster_sd=0, region_sd=0, seat_sd=0,
                       drift_sd_30d=0, incumbency=.6)
    for seat in d["seats"].values():
        seat["local"] = dict(weight=1, shares={"a": .6, "b": .2, "c": .1, "d": .1})
    run = simulate(d)
    actual = {name: [dict(candidate=c["id"], elected=c["id"] == "a",
                          primary=round(c["primary"]*100), formal=100)
                     for c in seat["candidates"]] for name, seat in d["seats"].items()}
    metrics = score(run, actual)
    assert metrics["mae"] == pytest.approx(10)
    assert metrics["rmse"] == pytest.approx(np.sqrt(150))
    assert metrics["accuracy"] == metrics["coverage80"] == metrics["coverage95"] == 1
    assert metrics["brier"] == 0 and not any(metrics["seats"].values())
    assert metrics["calibration"] == [[0,279,0,0], [9,93,1,1]]
    assert run.road()["tipping_probability"]["Labor"][46] == 1


def test_returns_available_without_snapshot(tmp_path):
    from model.backtest import report

    (tmp_path / "2023.csv").write_text(
        "year,district,candidate,party,primary,tcp,elected,formal,informal,exhausted\n"
        + "".join(f"2023,Seat {i},Candidate,Independent,100,,1,100,,\n" for i in range(93))
    )
    text = report(tmp_path)
    assert "Final returns available for 93 districts." in text
    assert "Missing pre-election snapshot 2023.json" in text
    assert "2023.csv" not in text
    assert "2019.csv is missing" in text
