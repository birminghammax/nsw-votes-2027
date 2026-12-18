"""Offline checks for synthetic Freshwater disclosures."""
import pytest

from scrapers.base import Document, LayoutError
from scrapers.firms import SCRAPERS


def test_state_methodology_alone_cannot_create_a_poll():
    text = ("Pollster: Freshwater Strategy\nScope: NSW_STATE\nHouse: Assembly\n"
            "Sample size: 900\nEffective size: 700\nMode: online")
    document = Document("https://example.invalid/method.pdf", b"", "application/pdf", text)
    with pytest.raises(LayoutError, match="missing contest or estimates"):
        SCRAPERS["Freshwater"]("Freshwater", {}).extract(document)


def test_restricted_transcription_yields_no_evidence():
    text = "Pollster: Freshwater Strategy\nRestricted: true"
    document = Document("https://example.invalid/notice", text.encode(), "text/plain", text)
    firm = SCRAPERS["Freshwater"]("Freshwater", {})
    row, = firm.extract(document)
    tier, _, evidence = firm.validate(row)
    assert tier == "RESTRICTED"
    assert evidence is None
