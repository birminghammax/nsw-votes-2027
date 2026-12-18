import pytest

from audit_geography import compare, ranks


def test_rank_ties_and_flat_prediction():
    assert ranks([3, 1, 1, 2]) == [4, 1.5, 1.5, 3]
    result = compare([.1, .2, .3], [.5]*3)
    assert result["rank_correlation"] is None
    assert result["centred_mae"] == pytest.approx(result["flat_centred_mae"])


def test_offset_is_distinct_from_geography():
    result = compare([.1, .2, .3], [.3, .4, .5])
    assert result["mae"] == pytest.approx(.2)
    assert result["centred_mae"] == pytest.approx(0)
    assert result["rank_correlation"] == pytest.approx(1)
    assert compare([.1, .2], [.3, .2])["rank_correlation"] == pytest.approx(-1)
    with pytest.raises(ValueError):
        compare([.1], [.1, .2])
