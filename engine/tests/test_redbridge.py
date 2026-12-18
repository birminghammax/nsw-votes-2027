"""Synthetic report fragments. No external requests or real polling records."""
import json

import pytest

from nsw_votes.ingest import load
from nsw_votes.storage import database
from scrapers.base import Document, LayoutError
from scrapers.firms import SCRAPERS


URL = "https://redbridgegroup.com.au/wp-content/uploads/2024/03/NSW-state-vote-intention-2.pdf"
ADAPTER = SCRAPERS["RedBridge"]("RedBridge", {"parser": "redbridge-nsw-v1"})
HEADER = "Labor Coalition Greens Otherparties LABOR2PP\nand\ncandidates"
TOTAL = "Allvoters 40 35 10 15 52.5"
TEXT = f"""NSW state vote intention
A RedBridge State Public Opinion Snapshot
15 March, 2024
Methodology
Conducted between Monday 4 March and Friday 8 Mar-
ch. Sample of N = 1,200 NSW voters aged 18 and older recruited over online panel.
Rim weighting was used. Effective sample size of 900.
Undecided respondents were asked a leaner question.
Nonresponses after leaner made up six per cent of the sample, and were
excluded from published vote intention figures.
State vote intention
Table1: VoteintentionfortheNSWLegislativeAssembly,bylocation
{HEADER}
{TOTAL}
Urban 41 34 10 15 54.0
Table 2: Vote intention for the NSW Legislative Assembly, by demographic characteristics.
{HEADER}
{TOTAL}
Age
Table 3: Unrelated approval
All voters 60 40"""


def extract(text=TEXT, url=URL, mime="application/pdf"):
    row, = ADAPTER.extract(Document(url, b"", mime, text))
    return row


def test_statewide_only():
    row = extract()
    assert row["field_start"] == "2024-03-04" and row["field_end"] == "2024-03-08"
    assert (row["sample_size"], row["effective_size"]) == (1200, 900)
    tier, _, p = ADAPTER.validate(row)
    assert tier == "PROVISIONAL" and p["published_at"] is None
    assert p["house"] == "ASSEMBLY" and p["district"] is None
    assert p["estimates"] == {
        "primary": {"Labor": .4, "Coalition": .35, "Greens": .1, "Others": .15},
        "2pp": {"Labor": .525, "Coalition": .475},
        "undecided": {"Undecided": .06},
    }


@pytest.mark.parametrize("before,after", [
    ("NSW state vote", "Federal vote"),
    ("LegislativeAssembly", "LegislativeCouncil"),
    ("Monday", "Thursday"),
    ("15 March", "1 March"),
    ("900", "1300"),
    ("online panel", "telephone"),
    ("excluded", "included"),
    ("six per cent", "unknown"),
    ("Labor Coalition", "Coalition Labor"),
    ("LABOR2PP", "COALITION2PP"),
    (TOTAL, "Allvoters 39 36 10 15 52.5"),
    (TOTAL, "Allvoters 40 35 10 15 52"),
    (TOTAL, "Regional 40 35 10 15 52.5"),
    (TOTAL, TOTAL + "\n" + TOTAL),
    (TOTAL, TOTAL + " 0"),
])
def test_changed_layout(before, after):
    with pytest.raises(LayoutError):
        extract(TEXT.replace(before, after, 1))


def test_untrusted_input_and_impossible_totals():
    with pytest.raises(LayoutError):
        extract(url=URL.replace("redbridgegroup.com.au", "example.invalid"))
    with pytest.raises(LayoutError):
        extract(mime="text/html")
    for replacement in ["All voters 45 35 10 15 52.5", "All voters 40 35 10 15 101"]:
        with pytest.raises(LayoutError):
            extract(TEXT.replace(TOTAL, replacement))


def test_intake_replay_and_conflict():
    row = extract()
    with database(memory=True) as query:
        def submit(record):
            return load(query, "poll", json.dumps(record).encode(), "RedBridge")
        assert submit(row)[0] == "PROVISIONAL"
        assert submit(row) == ("PROVISIONAL", "supporting report")
        assert submit(dict(row, sample_size=1201))[0] == "QUARANTINED"
        assert query("SELECT count(*)::int FROM poll_revisions") == [[1]]
        assert query("SELECT tier FROM reviews") == [["PROVISIONAL"]]
