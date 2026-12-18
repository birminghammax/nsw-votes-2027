"""Secondary reports are leads unless an explicit disclosure layout is approved."""
import csv
from io import StringIO
import json
import re
from urllib.parse import urldefrag, urljoin, urlsplit

from bs4 import BeautifulSoup
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from nsw_votes.ingest import unique_keys
from nsw_votes.official import results
from .base import LayoutError, Scraper

NSW = re.compile(r"\b(?:NSW|New South Wales)\b", re.I)
TOPIC = re.compile(r"\b(?:polls?|polling|survey|elections?|voting intention|2PP|MRP|preferred premier|primary vote)\b", re.I)
OTHER = re.compile(r"\b(?:federal|commonwealth|local government|council election)\b", re.I)


def relevant(text):
    return bool(NSW.search(text) and TOPIC.search(text) and not OTHER.search(text))


def lead(url, title, base=""):
    """Untrusted metadata only. Never follow a discovered URL."""
    if not isinstance(url, str) or not isinstance(title, str):
        return None
    title = " ".join(title.split())
    if not title or not url.strip() or "\x00" in title or re.search(r"[\s\\\x00-\x1f]", url):
        return None
    try:
        url = urldefrag(urljoin(base, url)).url
        parsed = urlsplit(url)
        if (len(url) > 2048 or parsed.scheme != "https" or not parsed.hostname
                or "." not in parsed.hostname or parsed.username is not None
                or parsed.port not in {None, 443}):
            return None
        url.encode("utf8")
        title.encode("utf8")
    except ValueError:
        return None
    return {"kind": "lead", "url": url, "title": title[:300]}


def feed_items(doc, selector):
    if doc.media_type in {"application/xml", "text/xml", "application/rss+xml", "application/atom+xml"}:
        root = ElementTree.fromstring(doc.body, forbid_dtd=True)
        if root.tag == "rss" and root.find("channel") is not None:
            entries = root.findall("channel/item")
        elif root.tag == "{http://www.w3.org/2005/Atom}feed":
            entries = root.findall("{*}entry")
        else:
            raise LayoutError("Unknown news feed")
        if not entries:
            raise LayoutError("No recognisable news entries")
        for item in entries:
            link = next((node for node in item.findall("{*}link")
                         if node.get("rel", "alternate") == "alternate"), None)
            url = link.get("href") or link.text if link is not None else None
            yield url, item.findtext("{*}title"), item.findtext("{*}description") or item.findtext("{*}summary")
    elif doc.media_type in {"application/json", "application/feed+json"}:
        items = json.loads(doc.text, object_pairs_hook=unique_keys)["items"]
        if not isinstance(items, list) or not items:
            raise LayoutError("Expected JSON Feed items")
        for item in items:
            yield item.get("url"), item.get("title"), item.get("summary")
    elif doc.media_type == "text/html":
        nodes = BeautifulSoup(doc.text, "html.parser").select(selector)
        if not nodes:
            raise LayoutError("Missing news headlines")
        for node in nodes:
            anchor = node if node.name == "a" else node.find("a")
            url = anchor.get("href") if anchor else doc.url
            yield url, node.get_text(" ", strip=True), ""
    elif doc.media_type == "application/pdf":
        yield doc.url, doc.text.strip().partition("\n")[0], doc.text[:2000]
    else:
        raise LayoutError("Unsupported news format")


class News(Scraper):
    selector = "article h2 a, article h3 a, article h1"
    official = False

    def extract(self, document):
        parser = self.config.get("parser")
        if parser == "syndicated" and not self.official:
            from .firms import Syndicated
            return Syndicated(self.name, self.config).extract(document)
        if parser not in (None, "leads"):
            raise LayoutError("Unknown media parser")
        found = {}
        try:
            for url, title, summary in feed_items(document, self.config.get("selector") or self.selector):
                candidate = lead(url, title, document.url)
                if not candidate:
                    raise LayoutError("Invalid news item")
                if self.official or relevant(f"{title} {summary or ''}"):
                    found.setdefault(candidate["url"], candidate)
        except (ElementTree.ParseError, DefusedXmlException, AttributeError, KeyError,
                TypeError, ValueError, RecursionError, SyntaxError) as error:
            raise LayoutError("Changed news layout") from error
        return list(found.values())


class Blog(News):
    selector = ".entry-title a, .post-title a, article h1, h1.entry-title, h3.post-title"


class Broadcaster(News):
    selector = "main h2 a, main h3 a, main a:has(h3), main article h1"


COLUMNS = "year district candidate party primary tcp elected formal informal exhausted".split()


def returns_csv(doc, year, mapping):
    if doc.media_type == "application/json":
        rows = json.loads(doc.text, object_pairs_hook=unique_keys)
        if not isinstance(rows, list):
            raise LayoutError("Expected a candidate array")
    elif doc.media_type in {"text/csv", "application/csv"}:
        rows = csv.DictReader(StringIO(doc.text.lstrip("\ufeff")), strict=True)
        if not rows.fieldnames or len(set(rows.fieldnames)) != len(rows.fieldnames):
            raise LayoutError("Invalid results header")
    else:
        raise LayoutError("Expected CSV or JSON returns")
    data = StringIO()
    writer = csv.DictWriter(data, fieldnames=COLUMNS)
    writer.writeheader()
    count = 0
    for source in rows:
        if not isinstance(source, dict) or len(source) != len(COLUMNS):
            raise LayoutError("Unexpected candidate fields")
        if doc.media_type != "application/json" and None in source.values():
            raise LayoutError("Short CSV row")
        row = {mapping.get(k, k): "" if v is None else str(v).strip() for k, v in source.items()}
        if set(row) != set(COLUMNS) or row["year"] != year or not row["district"] or not row["candidate"]:
            raise LayoutError("Unknown return layout or election")
        if row["elected"] not in {"", "0", "1"} or any(
            row[k] and not row[k].isdecimal() for k in COLUMNS[4:]
        ):
            raise LayoutError("Invalid return counts")
        writer.writerow(row)
        count += 1
    if not count:
        raise LayoutError("Empty returns")
    return data.getvalue().encode()


class Commission(News):
    official = True
    selector = "main a[href]"

    def extract(self, document):
        kind = self.config.get("parser")
        if kind not in ("partial", "results"):
            return super().extract(document)
        year = str(self.config.get("year"))
        if year not in {"2011", "2015", "2019", "2023", "2027"}:
            raise LayoutError("Missing or unsupported election")
        try:
            raw = returns_csv(document, year, self.config.get("field_map", {}))
            if kind == "results":
                results(raw, year)
        except (ValueError, AttributeError, TypeError, csv.Error, RecursionError) as error:
            raise LayoutError("Invalid Assembly returns") from error
        return [{"kind": kind, "csv": raw, "year": year}]


SCRAPERS = {
    "Poll Bludger": Blog, "Kevin Bonham": Blog, "Antony Green": Blog, "Tally Room": Blog,
    "ABC": Broadcaster, "Guardian Australia": Broadcaster, "NSW Electoral Commission": Commission,
}
