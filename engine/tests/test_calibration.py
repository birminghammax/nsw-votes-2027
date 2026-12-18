import numpy as np
import pytest

from model.calibration import Calibration, summary

SAMPLE = {"contrast": [-.04, .10], "Independents": [-.10, .30]}


@pytest.mark.parametrize("years", [[], [2011], [2011, 2015, 2019], [2015, 2023]])
def test_calibration_rejects_missing_or_future_results(years):
    with pytest.raises(ValueError, match="strictly earlier"):
        Calibration(2019, dict.fromkeys(years, SAMPLE))


@pytest.mark.parametrize("parties", [
    ["Labor", "Coalition", "Independents", "One Nation", "Others"],
    ["Coalition", "Coalition", "Labor", "Independents"],
    ["Labor", "Greens"], ["Independents", "Others"],
])
def test_calibration_conserves_primary_support(parties):
    model = Calibration(2015, {2011: SAMPLE})
    x = np.zeros((100, len(parties)))
    x[:, -1] = 1.
    def draw():
        return model(np.random.default_rng(42), x, parties, slice(0, 100))
    y = draw()
    assert (y >= 0).all()
    np.testing.assert_allclose(y.sum(axis=1), 1)
    np.testing.assert_array_equal(y, draw())
    np.testing.assert_allclose(model.pools["contrast"].mean(), 0, atol=1e-12)


def test_interval_score_penalises_width_and_misses():
    r = summary([dict(accuracy=1, brier=0, intervals={
        "Labor": dict(actual=4, quantiles=[1, 2, 3, 4, 5]),
        "Coalition": dict(actual=6, quantiles=[1, 2, 3, 4, 5]),
    })])
    assert r["95"] == dict(covered=1, width=4, interval_score=24)
    assert r["80"] == dict(covered=1, width=2, interval_score=12)
