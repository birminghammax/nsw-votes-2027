"""Synthetic percentages and samples in the historical comparison layout."""
import pytest

from nsw_votes.polls import assess
from scrapers.base import Document, LayoutError
from scrapers.firms import Resolve
from scrapers.resolve import URL, read_snapshot


TEXT = """NSW 2023 Vote & Polling Results
Essential” Roy Morgan Resolve~ Freshwater Newspoll-YouGov Election 2023*
PRIMARY VOTE
(12 Sep) (10-14 Mar) (14-19 Mar) (19-21 Mar) (18-23 Mar) (25 Mar)
Coalition 33% 33% 30.4% (30%) 33% 33% 33.0% (33%)
Labor 40% 40% 39.6% (40%) 40% 40% 40.0% (40%)
Greens 10% 10% 12.0% (12%) 10% 10% 10.0% (10%)
Independents 11.0% (11%) 8.0% (8%) 17.0%
17% 17% 17% 17%
Others 7.0% (7%) 9.0% (9%) (17%)
Essential” Roy Morgan Resolve Freshwater Newspoll-YouGov Election 2023*
TPP VOTE (Optional Preferences)
(12 Sep) (10-14 Mar) (14-19 Mar) (19-21 Mar) (18-23 Mar) (25 Mar)
Coalition 44.0% 43.2% 44.0% 44.0% 44.0%
Labor N/A 56.0% 56.8% 56.0% 56.0% 56.0%
Swing since 2019 -1 -2 -1 -1 -1
Published Sample Size (n) 700 800 1,234 900 901
Max. Margin of Error^ (+/-) 4.0% 4.0% 3.0% 4.0% 4.0%
Collection Method On-line SMS On-line / CATI On-line On-line
* With 88% counted."""


def test_only_resolve_column():
    firm = Resolve("Resolve", {"parser": "resolve-nsw-v1"})
    row, = firm.extract(Document(URL + "?dl=1", b"", "application/pdf", TEXT))
    assert row["pollster"] == "Resolve"
    assert row["sample_size"] == 1234
    assert (row["field_start"], row["field_end"]) == ("2023-03-14", "2023-03-19")
    assert row["estimates"] == {
        "primary": {"Coalition": 30.4, "Labor": 39.6, "Greens": 12,
                    "Independents": 11, "Others": 7},
        "2pp": {"Coalition": 43.2, "Labor": 56.8},
    }
    tier, _, evidence = assess(row)
    assert tier == "PROVISIONAL" and evidence["published_at"] is None


@pytest.mark.parametrize("old,new", [
    ("NSW", "Federal"), ("Resolve~ Freshwater", "Freshwater Resolve~"),
    ("14-19", "15-19"), ("30.4%", "30.8%"), ("12.0% (12%)", "15.0% (15%)"),
    ("56.8%", "55.8%"), ("N/A", ""), ("1,234", "1,23"), (" / CATI", ""),
    ("PRIMARY VOTE", "PRIMARY VOTE\nPRIMARY VOTE"), ("17% 17% 17% 17%", ""),
])
def test_changed_comparison(old, new):
    with pytest.raises(LayoutError):
        read_snapshot(Document(URL, b"", "application/pdf", TEXT.replace(old, new, 1)))


@pytest.mark.parametrize("url,mime", [(URL + ".html", "application/pdf"), (URL, "text/html")])
def test_unexpected_source(url, mime):
    with pytest.raises(LayoutError):
        read_snapshot(Document(url, b"", mime, TEXT))
