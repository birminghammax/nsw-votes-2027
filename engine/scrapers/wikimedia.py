"""Read only the statewide Assembly table. Links are evidence, never fetch targets."""
from datetime import date
import json
import re
from urllib.parse import unquote

from bs4 import BeautifulSoup

from nsw_votes.polls import assess
from .base import LayoutError, Scraper
from .firms import SCRAPERS
from .media import lead

TITLE = "Opinion_polling_for_the_2027_New_South_Wales_state_election"
SITE = "https://en.wikipedia.org"
API = f"{SITE}/w/rest.php/v1/page/{TITLE}/with_html"
ARTICLE = f"{SITE}/wiki/{TITLE}"
LICENSE = "https://creativecommons.org/licenses/by-sa/4.0/"
CREDIT = "Adapted polling table by Wikipedia contributors (CC BY-SA 4.0)"
PARTIES = ("ALP", "L/NP", "GRN", "ONP", "IND", "Others")
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def dates(label):
    # A single reported date need not be the first day of fieldwork.
    m = re.fullmatch(r"(?:(\d{1,2})(?: ([A-Za-z]+))?\s*[-–]\s*)?(\d{1,2}) ([A-Za-z]+) (\d{4})", label)
    if not m:
        raise ValueError("unknown date")
    first, month, last, end, year = m.groups()
    finish = MONTHS.index(end[:3].lower()) + 1
    start = MONTHS.index((month or end)[:3].lower()) + 1
    return (date(int(year) - (start > finish), start, int(first)).isoformat() if first else None,
            date(int(year), finish, int(last)).isoformat())


def page(doc):
    if doc.url == API and doc.media_type == "application/json":
        data = json.loads(doc.text)
        if data["key"] != TITLE:
            raise LayoutError("wrong page")
        rev = data["latest"]["id"]
        soup = BeautifulSoup(data["html"], "html.parser")
    elif doc.url == ARTICLE and doc.media_type == "text/html":
        soup = BeautifulSoup(doc.text, "html.parser")
        link = soup.select_one("#t-permalink a[href]")
        match = re.search(r"[?&]oldid=(\d+)", link["href"] if link else "")
        rev = match[1] if match else None
    else:
        raise LayoutError("unexpected Wikipedia document")
    if not re.fullmatch(r"[1-9]\d{0,15}", str(rev)):
        raise LayoutError("missing revision")
    return soup, f"{ARTICLE}?oldid={rev}"


def citations(row, notes):
    urls = {}
    for ref in row.select('sup a[href*="#cite_note-"]'):
        note = notes.get(unquote(ref["href"].split("#")[-1]))
        if note:
            for a in note.select('a.external[href]'):
                item = lead(a["href"], "NSW Assembly poll")
                if item:
                    urls[item["url"]] = None
    return list(urls)


def label(cell):
    return " ".join(cell.get_text(" ", strip=True).split())


def poll(cells, urls):
    start, end = dates(cells[0][0])
    firm = cells[1][0]
    name = next((n for n, cls in SCRAPERS.items()
                 if firm.casefold() in {s.casefold() for s in (n, *cls.aliases)}), None)
    if not name:
        return None
    sample = cells[3][0].replace(",", "")
    primary = {}
    for i, party in enumerate(PARTIES, 5):
        value, span = cells[i]
        if span == 2 and i in (9, 10):
            party = "Independents and others"
        elif span != 1:
            raise ValueError("unknown grouped party")
        if re.fullmatch(r"\d+(?:\.\d+)?\s*%?", value):
            primary["Coalition" if party == "L/NP" else party] = value
        elif value not in ("", "-", "–", "—", "N/a", "—N/a", "— N/a"):
            raise ValueError("unknown share")
    if len(primary) < 2:
        return None
    series = {"primary": primary}
    pair = [v for v, span in cells[11:14] if span == 1]
    if (len(pair) == 3 and all(re.fullmatch(r"\d+(?:\.\d+)?\s*%?", v) for v in pair[:2])
            and not re.search(r"\d", pair[2])):
        series["2pp"] = {"Labor": pair[0], "Coalition": pair[1]}
    item = dict(scope="NSW_STATE", house="ASSEMBLY", pollster=name, url=urls[0],
                wave_id=f"wikipedia-assembly-{end}", field_start=start, field_end=end,
                sample_size=int(sample) if sample.isdecimal() else None,
                partial=True, estimates=series)
    return item if assess(item)[2] else None


class Wikipedia(Scraper):
    def extract(self, document):
        soup, revision = page(document)
        heading = soup.find(id="Legislative_Assembly")
        table = heading and heading.find_next(["table", "h3", "h4"])
        if not table or table.name != "table" or "wikitable" not in table.get("class", []):
            raise LayoutError("missing Assembly table")
        rows = table.find_all("tr")
        headers = [[label(c) for c in row.find_all("th")] for row in rows[:2]]
        if (len(headers) != 2 or headers[0][:6] != ["Date", "Polling firm", "Client",
                "Sample size", "Margin of error", "Primary vote"]
                or headers[1] != [*PARTIES, "ALP", "L/NP", "ONP"]):
            raise LayoutError("changed Assembly columns")
        notes = {n["id"]: n for n in soup.select('li[id^="cite_note-"]')}
        records = []
        for row in rows[2:]:
            cells = row.find_all(["td", "th"], recursive=False)
            # Ignore event banners and continuation rows with alternative finalist pairs.
            if len(cells) < 10:
                continue
            urls = citations(row, notes)
            if not urls:
                continue
            for tag in row.select("sup, .sortkey, [style*='display:none'], [style*='display: none']"):
                tag.decompose()
            try:
                expanded = []
                for cell in cells:
                    span = int(cell.get("colspan", 1))
                    if not 1 <= span <= 14:
                        raise ValueError("invalid span")
                    expanded.extend([(label(cell), span)] * span)
                item = poll(expanded, urls) if len(expanded) == 14 else None
            except ValueError:
                item = None
            if item:
                item["_references"] = [*urls, revision, LICENSE]
                records.append(item)
            else:
                records.extend(lead(u, f"{CREDIT} {revision} {LICENSE} {label(row)}") for u in urls)
        if not records:
            raise LayoutError("no cited rows")
        return records
