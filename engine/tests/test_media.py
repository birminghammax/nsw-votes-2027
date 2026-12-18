"""Offline secondary-source fixtures. No real releases or results."""
import json

import pytest

from scrapers.base import Document, LayoutError
from scrapers.media import COLUMNS, SCRAPERS

COMMISSION = "NSW Electoral Commission"


def extract(text, mime="text/html", name="ABC", **config):
    return SCRAPERS[name](name, config).extract(
        Document("https://news.example/index", text.encode(), mime, text)
    )


@pytest.mark.parametrize("name", SCRAPERS)
def test_feed(name):
    rss = """<rss><channel><item><title>NSW state poll</title><link>/release#top</link></item>
             <item><title>NSW state poll</title><link>/release</link></item></channel></rss>"""
    assert extract(rss, "application/rss+xml", name) == [
        dict(kind="lead", url="https://news.example/release", title="NSW state poll")]


def test_atom_alternate_and_jurisdiction():
    template = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>{}</title>
        <link rel="self" href="/feed"/><link href="/report"/></entry></feed>"""
    assert extract(template.format("NSW federal poll"), "application/atom+xml") == []
    assert extract(template.format("New South Wales election polling"), "application/atom+xml")[0]["url"].endswith("/report")


@pytest.mark.parametrize("name,html", [
    ("Kevin Bonham", '<h3 class="post-title"><a href="/a">NSW poll</a></h3>'),
    ("Poll Bludger", '<h2 class="entry-title"><a href="/a">NSW poll</a></h2>'),
    ("ABC", '<main><h3><a href="/a">NSW poll</a></h3></main>'),
    ("Tally Room", '<h2 class="custom"><a href="/a">NSW poll</a></h2>'),
])
def test_article_links(name, html):
    config = {"selector": ".custom a"} if "custom" in html else {}
    assert extract(html, name=name, **config)[0]["url"] == "https://news.example/a"


@pytest.mark.parametrize("text,mime", [
    ("<main><a>Missing headline</a></main>", "text/html"),
    ('<!DOCTYPE x [<!ENTITY test "a">]><rss/>', "application/xml"),
    ("<rss><channel><item/></channel></rss>", "text/xml"),
    ('{"items":[{"url":"javascript:void(0)","title":"NSW poll"}]}', "application/json"),
    ("", "application/pdf"),
])
def test_layout_errors(text, mime):
    with pytest.raises(LayoutError):
        extract(text, mime)


def test_syndication_requires_pollster():
    text = "pollster,scope,house,primary.Labor,primary.Coalition\nResolve Strategic,NSW_STATE,ASSEMBLY,50,50"
    assert extract(text, "text/csv", parser="syndicated")[0]["pollster"] == "Resolve"
    with pytest.raises(LayoutError):
        extract(text.replace("pollster", "missing"), "text/csv", parser="syndicated")


def test_preliminary_and_final_are_separate():
    rows = [dict(zip(COLUMNS, [2027, f"District {i}", "Test", "", 1, None, 1, 1, 0, None]))
            for i in range(93)]
    config = dict(name=COMMISSION, year=2027)
    final = extract(json.dumps(rows), "application/json", parser="results", **config)[0]
    assert final["kind"] == "results" and final["year"] == "2027"
    assert extract(final["csv"].decode(), "text/csv", parser="results", **config) == [final]
    rows[0]["elected"] = None
    partial = json.dumps(rows[:1]).replace('"primary"', '"votes"')
    config["field_map"] = {"votes": "primary"}
    assert extract(partial, "application/json", parser="partial", **config)[0]["kind"] == "partial"
    with pytest.raises(LayoutError):
        extract(partial, "application/json", parser="results", **config)
    with pytest.raises(LayoutError):
        extract(partial.replace("2027", "2023"), "application/json", parser="partial", **config)
