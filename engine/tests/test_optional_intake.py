"""Synthetic HTTP and in-memory SQL only. No real releases, keys or model calls."""
import json
import re

import httpx
import pytest

from nsw_votes.storage import database
from pipeline.collection import collect
from scrapers import gemini, wikimedia as wiki
from scrapers.base import Document, LayoutError, fingerprint
from scrapers.http import FetchError
from test_pipeline import server, enable, URL, WAVE

HTML = """
<h4 id="Legislative_Assembly">Legislative Assembly</h4>
<table class="wikitable"><tr><th>Date<th>Polling firm<th>Client<th>Sample<br>size
<th>Margin<br>of error<th>Primary vote<th>2PP vote</tr>
<tr><th>ALP<th>L/NP<th>GRN<th>ONP<th>IND<th>Others<th>ALP<th>L/NP<th>ONP</tr>
<tr><td rowspan="2">30 Nov–2 Dec 2024<td>Demos AU<sup><a href="./Test#cite_note-1">1</a></sup>
<td>Client<td>1,001<td>—<td>35%<td>30%<td>10%<td>15%<td colspan="2">10%
<td>51%<td>49%<td>—</tr>
<tr><td>60%<td>—<td>40%</tr></table>
<h4>Legislative Council</h4><table><tr><td>Wrong area</td></tr></table>
<li id="cite_note-1"><a class="external text" href="https://example.org/poll.pdf">release</a>
<a class="external" href="https://example.org/report">report</a>
<a class="external" href="javascript:void(0)">bad</a></li>
<a href="/w/index.php?oldid=123">other</a>
<li id="t-permalink"><a href="/w/index.php?oldid=456">permalink</a></li>
"""
# Explicit end tags, as emitted by MediaWiki.
HTML = re.sub(r"(<(td|th)\b.*?)(?=<(?:th|td|/tr))", r"\1</\2>", HTML, flags=re.S)
PAGE = dict(key=wiki.TITLE, latest={"id": 456}, html=HTML)
POLL = dict(WAVE, pollster="DemosAU")


def test_wikimedia_provenance_and_no_citation_fetch():
    with database(memory=True) as q, server([httpx.Response(200, text="User-agent: *\nAllow: /"),
                                            httpx.Response(200, json=PAGE)]) as (client, calls, _):
        q("""INSERT INTO sources(name,category,enabled,access_tier,access_method,homepage,
             min_interval_seconds,extraction_config) VALUES ('Wikipedia','analysis',true,
             'VERIFIED','PUBLIC_WEB',%s,1,'{"parser":"wikimedia","approved_by":"test"}')""", wiki.API)
        assert not collect(q, client)
        assert not collect(q, client)
        assert len(calls) == 2 and str(calls[-1].url) == wiki.API
        assert all("NSWVotesBot/1.0 (https://" in r.headers["user-agent"] for r in calls)
        assert q("SELECT tier FROM reviews") == [["PROVISIONAL"]]
        assert set(r[0] for r in q("SELECT url FROM poll_links")) == {
            "https://example.org/poll.pdf", "https://example.org/report",
            wiki.ARTICLE + "?oldid=456", wiki.LICENSE}
        start, size, estimates, reason = q(
            "SELECT field_start::text,sample_size,estimates,change_reason FROM poll_revisions")[0]
        assert start == "2024-11-30" and size == 1001
        assert estimates["2pp"]["Labor"] == .51 and wiki.CREDIT in reason
        assert estimates["primary"]["Independents and others"] == .1


def test_article_unknown_firm_and_changed_layout():
    def read(html):
        return wiki.Wikipedia("Wikipedia", {}).extract(
            Document(wiki.ARTICLE, html.encode(), "text/html", html))
    assert read(HTML)[0]["_references"][-2].endswith("oldid=456")
    assert all(r["kind"] == "lead" for r in read(HTML.replace("Demos AU", "New firm")))
    for missing in ("Legislative_Assembly", "Polling firm", "cite_note-1\"", "t-permalink"):
        with pytest.raises(LayoutError):
            read(HTML.replace(missing, "changed", 1))


def test_api_robots_denied_and_no_retries():
    for replies in ([httpx.Response(200, text="User-agent: *\nDisallow: /w/")],
                    [httpx.Response(404), httpx.Response(503)]):
        with server(replies) as (client, calls, _), pytest.raises(FetchError):
            client.fetch(wiki.API, 1)


@pytest.fixture
def llm(monkeypatch):
    monkeypatch.setenv("ENABLE_LLM_EXTRACTION", "true")
    monkeypatch.setenv("GEMINI_UNBILLED_PROJECT", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic")
    sent = []
    monkeypatch.setattr(gemini, "generate", lambda content: sent.append(content) or json.dumps([POLL]))
    return sent


def extract(body=b"%PDF-1.4", mime="application/pdf", approved=b"%PDF-1.4"):
    return gemini.Gemini("DemosAU", dict(approved_sha256=fingerprint(approved), approved_by="test")
                         ).extract(Document(URL, body, mime, body.decode()))


@pytest.mark.parametrize("key", ["ENABLE_LLM_EXTRACTION", "GEMINI_UNBILLED_PROJECT", "GEMINI_API_KEY"])
def test_disabled(llm, monkeypatch, key):
    monkeypatch.delenv(key)
    with pytest.raises(LayoutError):
        extract()
    assert not llm


def test_pdf_and_changed_content(llm):
    assert extract()[0]["url"] == URL
    with pytest.raises(LayoutError):
        extract(body=b"%PDF-other")
    assert llm == [b"%PDF-1.4"]


@pytest.mark.parametrize("bad", [dict(kind="results"), dict(correction=True), dict(scope="FEDERAL"),
                                 dict(url="https://bad.invalid"), dict(estimates={"2pp":{"ALP":110}})])
def test_untrusted_model_output(llm, monkeypatch, bad):
    monkeypatch.setattr(gemini, "generate", lambda _: json.dumps([POLL | bad]))
    with pytest.raises(LayoutError, match="Gemini extraction failed"):
        extract()


def test_complete_gemini_disclosure_never_autoapproved(llm):
    html = b"<nav>ignore</nav><article>Evidence</article>"
    with database(memory=True) as q, server([httpx.Response(404), httpx.Response(
            200, content=html, headers={"Content-Type":"text/html"})]) as (client, calls, _):
        enable(q, "DemosAU", parser="gemini", approved_sha256=fingerprint(html), approved_by="reviewer")
        assert not collect(q, client)
        assert llm == ["Evidence"]
        assert q("SELECT tier FROM reviews") == [["PROVISIONAL"]]
        assert q("SELECT tier FROM intake") == [["PROVISIONAL"]]
        assert q("SELECT parser_version FROM poll_revisions") == [[gemini.MODEL]]
