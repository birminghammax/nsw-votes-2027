"""Offline checks for non-poll content on the public Focaldata site."""
import pytest

from scrapers.base import Document, LayoutError
from scrapers.firms import Focaldata


@pytest.mark.parametrize("path,heading", [
    ("solutions/polling-mrp", "Polling and MRP services"),
    ("insights/bi-focal-9-australia-and-the-voice-referendum", "Voice referendum in NSW"),
])
def test_no_assembly_disclosure(path, heading):
    text = f"<article><h1>{heading}</h1><p>New South Wales</p></article>"
    document = Document("https://www.focaldata.com/" + path, text.encode(), "text/html", text)
    with pytest.raises(LayoutError):
        Focaldata("Focaldata", {}).extract(document)
