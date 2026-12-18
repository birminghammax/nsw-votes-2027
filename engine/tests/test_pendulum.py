from datetime import date

import numpy as np
import pytest

from model.pendulum import average, current_primaries, run


def test_poll_cutoff_and_separate_denominators():
    day = date(2026, 12, 18)
    row = ["2026-12-18", "A", 30, 20, 10, None, None, 25]
    older = ["2026-11-18", "B", 36, 24, 10, 53, None, 20]
    primary, t = average([row, older], day)
    assert primary[0] == 32 and t == 53
    assert average([row, older], day, True)[0][0] == 33
    for invalid in ([row], [row, row, older], [older, ["2026-12-19", *row[1:]]]):
        with pytest.raises(ValueError):
            average(invalid, day)
    p = current_primaries([row, older], 85)
    assert np.isclose(sum(d["forecast_pct"] for d in p.values()), 100)


def test_coalition_pair_and_unrelated_winners():
    seats = {str(i): (2, 1, 25) for i in range(93)}
    seats["0"] = (1, 1, 0.1)
    pred = run(seats, 10, 1, "district")
    assert pred["win"]["Coalition"][0] == 1
    assert pred["counts"]["Hung"] == pred["draws"] == 50000
