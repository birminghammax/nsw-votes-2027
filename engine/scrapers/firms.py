"""Primary releases. Bind a reviewed endpoint to its register identity.

No jurisdiction or vote share is inferred from narrative. Use field_map for
source-specific headings, e.g. {"ALP FP": "primary.Labor"}. Unmapped
columns must be recognised fields. RSS items and index links are leads only.
"""
import csv
from io import StringIO
import json
import re

from bs4 import BeautifulSoup

from nsw_votes.ingest import unique_keys
from nsw_votes.polls import FIELDS, METRICS
from .base import Document, LayoutError, Scraper
from .media import News


def _rows(matrix):
    headers = next(matrix, [])
    return [unique_keys(list(zip(headers, row, strict=True))) for row in matrix if row]


def _labels(text):
    pairs = []
    for line in text.splitlines():
        if line.strip():
            name, value = line.split(":", 1)
            pairs.append((name.strip(), value.strip()))
    return unique_keys(pairs)


def _selected(element, selectors):
    """Extract explicit text disclosures mixed with prose. Never guess a column."""
    row = {}
    for key, selector in selectors.items():
        matches = element.select(selector)
        if len(matches) != 1:
            raise LayoutError("expected one match for each disclosure field")
        node = matches[0]
        row[key] = (node.get("datetime") if node.name == "time" else None) or node.get_text(" ", strip=True)
    return row


class Firm(Scraper):
    aliases = ()
    generic_parsers = (None, "leads")

    def extract(self, document: Document):
        # A missing or mismatched NSW reader must never fall through to
        # generic structured intake, even for a valid-looking disclosure.
        parser = self.config.get("parser")
        if parser not in self.generic_parsers:
            raise LayoutError("unsupported parser for this pollster")
        mime = document.media_type
        text = document.text.removeprefix("\ufeff")
        if parser == "leads" or mime in {
            "application/rss+xml", "application/atom+xml", "application/feed+json",
            "application/xml", "text/xml"
        }:
            return News(self.name, {**self.config, "parser": "leads"}).extract(document)
        try:
            if mime == "application/json" or mime.endswith("+json"):
                data = json.loads(text, object_pairs_hook=unique_keys)
                if self.config.get("rows_key"):
                    data = data[self.config["rows_key"]]
                rows = data if isinstance(data, list) else [data]
            elif mime in {"text/csv", "application/csv"}:
                rows = _rows(csv.reader(StringIO(text), strict=True))
            elif mime in {"text/html", "application/xhtml+xml"}:
                elements = BeautifulSoup(text, "html.parser").select(
                    self.config.get("selector") or "table")
                if elements and all(e.name == "a" for e in elements):
                    return News(self.name, {**self.config, "parser": "leads"}).extract(document)
                if len(elements) != 1:
                    raise LayoutError("expected one disclosure")
                element = elements[0]
                if self.config.get("field_selectors"):
                    rows = [_selected(element, self.config["field_selectors"])]
                elif element.name == "table":
                    if element.select("table, [colspan], [rowspan]"):
                        raise LayoutError("ambiguous cell boundaries")
                    rows = _rows([cell.get_text(" ", strip=True)
                                  for cell in row.find_all(["td", "th"])]
                                 for row in element.find_all("tr"))
                elif element.name == "dl":
                    nodes = element.find_all(["dt", "dd"])
                    terms, values = nodes[::2], nodes[1::2]
                    if any(t.name != "dt" for t in terms) or any(v.name != "dd" for v in values):
                        raise LayoutError("ambiguous definition list")
                    rows = [unique_keys([(term.get_text(" ", strip=True), value.get_text(" ", strip=True))
                                         for term, value in zip(terms, values, strict=True)])]
                else:
                    for br in element.find_all("br"):
                        br.replace_with("\n")
                    for block in element.find_all(["p", "li", "div"]):
                        block.insert_after("\n")
                    rows = [_labels(element.get_text())]
            elif mime in {"application/pdf", "text/plain"}:
                rows = [_labels(text)]
            else:
                raise LayoutError("unknown release format")
            if not rows:
                raise LayoutError("no disclosures")
            return [self._poll(row, document.url) for row in rows]
        except LayoutError:
            raise
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError,
                SyntaxError, csv.Error) as exc:
            raise LayoutError("invalid release layout") from exc

    def _poll(self, row, url):
        mapping = self.config.get("field_map", {})
        if not mapping.keys() <= row.keys():
            raise LayoutError("mapped heading missing")
        result, series = {}, {}
        for heading, raw in row.items():
            key = mapping.get(heading, heading.strip() if "." in heading
                              else heading.strip().lower().replace(" ", "_"))
            value = raw.strip() if isinstance(raw, str) else raw
            if value in ("", "-", "–", "—"):
                value = None
            if "." in key:
                metric, label = key.split(".", 1)
                if metric not in METRICS or not label or label in series.get(metric, {}):
                    raise LayoutError("invalid estimate heading")
                series.setdefault(metric, {})[label] = value
                continue
            if key not in FIELDS or key in result:
                raise LayoutError("unexpected or repeated heading")
            if isinstance(value, str):
                if key == "scope":
                    value = value.upper().replace("NEW SOUTH WALES", "NSW").replace(" ", "_")
                elif key == "house":
                    value = value.upper().removeprefix("LEGISLATIVE ")
                elif key == "sample_size" and re.fullmatch(r"\d+|\d{1,3}(,\d{3})+", value):
                    value = int(value.replace(",", ""))
                elif key == "effective_size" and re.fullmatch(r"\d+(\.\d+)?", value):
                    value = float(value)
                elif key in {"correction", "restricted", "partial"}:
                    value = {"true": True, "false": False}[value.lower()]
            result[key] = value
        if series:
            if "estimates" in result:
                raise LayoutError("mixed estimate layouts")
            result["estimates"] = series
        result["pollster"] = self._pollster(result)
        result.setdefault("url", url)
        if not result.get("restricted") and not {"scope", "house", "estimates"} <= result.keys():
            raise LayoutError("missing contest or estimates")
        return result

    def _pollster(self, result):
        attribution = result.get("pollster", self.name)
        if attribution.casefold() not in {n.casefold() for n in (self.name, *self.aliases)}:
            raise LayoutError("unexpected polling firm")
        return self.name


class Syndicated(Firm):
    generic_parsers = (*Firm.generic_parsers, "syndicated")

    def _pollster(self, result):
        attribution = result["pollster"].casefold()
        for name, adapter in SCRAPERS.items():
            if attribution in {n.casefold() for n in (name, *adapter.aliases)}:
                return name
        return result["pollster"]  # poll_plan checks the editable register


class YouGov(Firm):
    aliases = ("YouGov Australia",)


class Essential(Firm):
    aliases = ("Essential Research", "Essential Report")


class RoyMorgan(Firm):
    aliases = ("Roy Morgan Research",)


class RedBridge(Firm):
    aliases = ("RedBridge Group",)

    def extract(self, document):
        if self.config.get("parser") == "redbridge-nsw-v1":
            from .redbridge import read_snapshot
            return [read_snapshot(document)]
        return super().extract(document)


class DemosAU(Firm):
    aliases = ("Demos AU",)

    def extract(self, document):
        if self.config.get("parser") == "demosau-nsw-v1":
            from .demosau import read_chart
            return [read_chart(document)]
        return super().extract(document)


class Resolve(Firm):
    aliases = ("Resolve Strategic",)

    def extract(self, document):
        if self.config.get("parser") == "resolve-nsw-v1":
            from .resolve import read_snapshot
            return [read_snapshot(document)]
        return super().extract(document)


class Freshwater(Firm):
    aliases = ("Freshwater Strategy",)


class Focaldata(Firm):
    aliases = ("Focal Data",)


SCRAPERS = {
    "YouGov": YouGov, "Essential": Essential, "Roy Morgan": RoyMorgan,
    "RedBridge": RedBridge, "DemosAU": DemosAU, "Resolve": Resolve,
    "Freshwater": Freshwater, "Focaldata": Focaldata,
}
