"""No private archive, credential, persistent database or public writer in these tests."""
from copy import deepcopy
from dataclasses import asdict
import gzip
from hashlib import sha256

import numpy as np
import pytest

import auto_model as model
import path_a


def poll(day="2026-12-18", firm="Synthetic A"):
    return [day, firm, 31, 25, 12, 55, 1200, 21]


def test_fixed_window_half_life_and_original_report_date_after_correction():
    first = poll("2026-11-18")
    second = poll(firm="Synthetic B")
    second[2] = 34
    old = model.polling_average([first, second], "2026-12-18")
    assert old["groups"] == ["Coalition", "Greens", "Labor", "One Nation", "Rest"]
    np.testing.assert_allclose(old["weights"], [1 / 3, 2 / 3])
    np.testing.assert_allclose(old["mean"], [.25, .12, .33, .21, .09])
    first[2] = 28
    first[5:7] = [52, 750]
    revised = model.polling_average([first, second], "2026-12-19")
    np.testing.assert_allclose(revised["weights"], old["weights"])
    np.testing.assert_allclose(revised["mean"], [.25, .12, .32, .21, .10])
    assert model.polling_average([poll("2026-08-20")], "2026-12-18")["weights"] == [1]


@pytest.mark.parametrize("rows", [
    [], [poll(), poll(firm=" synthetic a ")], [poll("2026-12-19")], [poll("2026-08-19")],
    [poll()[:-1]], [[*poll()[:-1], None]], [[*poll()[:-1], True]], [[*poll()[:-1], 45]],
    [[*poll()[:-1], float("nan")]], [[*poll()[:2], .3, .4, .1, None, 1000, .2]],
])
def test_bad_cohort_rejected_before_private_inputs(rows):
    with pytest.raises(ValueError):
        model.forecast(None, rows, "2026-12-18")


def test_no_polling_before_benchmark_or_after_election():
    for stamp in ("2026-12-17", "2027-03-14"):
        with pytest.raises(ValueError, match="invalid cutoff"):
            model.polling_average([poll(stamp)], stamp)


def test_model_and_recovery_artifacts_are_distinct_and_pinned(tmp_path):
    invalid = tmp_path / "bad"
    invalid.write_bytes(gzip.compress(b"{}"))
    with pytest.raises(ValueError, match="changed Path A model inputs"):
        model.forecast(invalid, [poll()], "2026-12-18")
    with pytest.raises(ValueError, match="benchmark"):
        model.benchmark(invalid)


def fixture():
    labels = ["Labor", "Liberal", "Greens", "One Nation", "Independents", "Others"]
    groups = ["Labor", "Coalition", "Greens", "One Nation", "Rest", "Rest"]
    primary = [.31, .25, .12, .21, .06, .05]
    seat = dict(region="Example", exhaustion=[.45] * 6, flows=(1 - np.eye(6)).tolist(),
                candidates=[dict(id=str(i), label=b, party=b, group=groups[i], primary=primary[i])
                            for i, b in enumerate(labels)])
    seats = {f"Test {i:02}": deepcopy(seat) for i in range(93)}
    data = dict(seats=seats, prior=[.25, .12, .31, .21, .11], groups=model.GROUPS, baseline=2023,
                day="2027-03-13", cutoff="2026-12-18", config=asdict(model.CFG))
    five = deepcopy(data)
    for i in range(5):
        slots = five["seats"][f"Test {i:02}"]["candidates"]
        slots[0]["primary"] -= .20
        slots[4]["primary"] += .20
    return dict(fields={"4b": data, "five": five}, weights=[1 / 93] * 93, rates=dict.fromkeys(seats, .5),
                announced=["Test 09"], slates=[dict.fromkeys(seats, 1)],
                params=asdict(model.Parameters(.9, .065, .11, .8, 5.2)))


def test_recount_including_final_day_preserves_every_pair(monkeypatch, tmp_path):
    # Tiny artificial draw count to exercise all production code paths in an
    # ordinary checkout. The production reader always requires 50,000.
    for module in (model, path_a, model.exp):
        monkeypatch.setattr(module, "N", 500)
    src = fixture()
    monkeypatch.setattr(model, "_inputs", lambda _: deepcopy(src))
    day = "2027-03-13"
    study, receipt = model.forecast(tmp_path / "unused", [poll(day)], day)
    assert len(study["settings"]) == 72 and len(study["districts"]) == 93
    assert len(study["matrices"]) == 56 and len(study["pairs"]) == 1540
    assert all(len(p) == 94 for p in study["pairs"])
    assert study["version"].startswith("20270313-") and study["cutoff"] == day
    raw = path_a.encode(study)
    assert receipt["aggregate"] == sha256(raw).hexdigest()
    assert b"Synthetic" not in raw and b'"candidates"' not in raw and b'"winners"' not in raw
    for k, setting in study["settings"].items():
        m = study["matrices"][setting["matrix"]]
        assert sum(m["outcomes"]) == 500 and sum(m["seats"]) == pytest.approx(93)
        assert all(sum(w) == 500 for w in m["wins"])
        if k.startswith("full"):
            assert set(m["entry"]) == {500} and setting["displaced"] == 0
        if k.startswith("announced"):
            assert m["entry"][9] == 500
    assert not list(tmp_path.iterdir())
