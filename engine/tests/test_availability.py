import numpy as np
import pytest

from availability import balance, split_candidates


def test_weighted_draws_are_independent_and_preserve_local_odds_ratios():
    x = np.array([[[.8, .2], [.4, .6]], [[.1, .9], [.7, .3]]])
    target = [[.45, .55], [1., 0.]]
    y = balance(x, [.25, .75], target)
    np.testing.assert_allclose(.25*y[:, 0] + .75*y[:, 1], target, atol=1e-10)
    np.testing.assert_allclose(y.sum(axis=-1), 1)
    assert y[0, 0, 0]*y[0, 1, 1]/(y[0, 0, 1]*y[0, 1, 0]) == pytest.approx(6)
    assert np.all(y[1, :, 1] == 0)
    assert x[0, 0, 0] == .8


def test_zeros_and_infeasible_draws():
    x = [[[1, 0], [.5, .5]]]
    assert balance(x, [.5, .5], [[.8, .2]])[0, 0, 1] == 0
    with pytest.raises(ValueError, match="support"):
        balance(x, [.5, .5], [[.3, .7]])
    with pytest.raises(ValueError, match="converge"):
        balance(x, [.5, .5], [[.8, .2]], limit=1)
    with pytest.raises(ValueError, match="normalised"):
        balance(x, [.5, .5], [[.7, .2]])


def test_relative_support_inside_rest_and_missing_group():
    p = np.array([[.5, .2, .3, 0.]])
    np.testing.assert_allclose(split_candidates(p, [0, 1, 1, 2], np.array([[.25, .75, 0]])),
                               [[.25, .30, .45, 0]])
    with pytest.raises(ValueError, match="absent"):
        split_candidates(p, [0, 1, 1, 2], np.array([[.25, .7, .05]]))
