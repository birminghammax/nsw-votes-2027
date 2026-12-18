"""Synthetic Essential material, without real observations."""
import pytest

from scrapers.base import Document, LayoutError
from scrapers.firms import SCRAPERS


def test_nsw_questionnaire_does_not_supply_vote_shares():
    text = "Essential Research\nNSW respondents only\nWho do you expect to win?"
    document = Document("https://example.invalid/questions.pdf", b"", "application/pdf", text)
    with pytest.raises(LayoutError):
        SCRAPERS["Essential"]("Essential", {}).extract(document)


def test_voting_intention_breakdown_does_not_establish_contest():
    text = ("<h2>NSW preferred premier</h2><table>"
            "<tr><th>primary.Labor</th><th>primary.Coalition</th></tr>"
            "<tr><td>50</td><td>50</td></tr></table>")
    document = Document("https://example.invalid/report", text.encode(), "text/html", text)
    with pytest.raises(LayoutError, match="missing contest"):
        SCRAPERS["Essential"]("Essential", {}).extract(document)
