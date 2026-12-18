"""Reconstruct identity-only ballot fields and verified NSWEC exclusion events offline."""
import csv
from collections import defaultdict
from hashlib import sha256
import json
import re

from bs4 import BeautifulSoup
import pdfplumber

from .pendulum import ROOT, official, party

OUT = ROOT/"opv-review"
YEARS = {2011: 498, 2015: 540, 2019: 568, 2023: 562}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def save(name, obj):
    OUT.mkdir(exist_ok=True)
    path = OUT/name
    data = json.dumps(obj, sort_keys=True, allow_nan=False, indent=2).encode()
    if path.exists():
        require(path.read_bytes() == data, f"archive conflict: {path}")
    else:
        with path.open("xb") as f:
            f.write(data)
    return sha256(data).hexdigest()


def ballots(year):
    # Explicit allowlist. Discard row order as well as all numerical fields.
    fields = defaultdict(dict)
    with (ROOT/f"{year}.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = row["candidate"].strip()
            district = fields[row["district"].strip()]
            require(name and name not in district, "duplicate candidate")
            district[name] = row["party"].strip()
    require(len(fields) == 93 and sum(map(len, fields.values())) == YEARS[year], "ballot size")
    return fields


def group(label):
    if "One Nation" in label:
        return "One Nation"
    return ["Labor", "Coalition", "Greens", "Rest"][party(label)]


def check_rounds(rows, series, exhausted):
    require(len(rows) == len(series) and len(exhausted) % 2 == 0, "layout")
    live = {i: r["primary"] for i, r in enumerate(rows)}
    require([s[0] for s in series] == list(live.values()), "first preferences")
    events = []
    lost = 0
    for col in range(1, len(exhausted)+1, 2):
        excluded = [i for i in live if len(series[i]) == col]
        require(len(excluded) == 1, "not a single exclusion")
        i = excluded[0]
        require(live[i] == min(live.values()), "non-minimum exclusion")
        pile = live.pop(i)
        loss = exhausted[col-1]
        lost += loss
        require(lost == exhausted[col], "exhaustion mismatch")
        gains = {}
        for j in live:
            gain, total = series[j][col:col+2]
            require(gain >= 0 and live[j]+gain == total, "progressive count")
            gains[rows[j]["candidate"]] = gain
            live[j] = total
        require(loss >= 0 and sum(gains.values())+loss == pile, "unbalanced transfer")
        events.append(dict(source=rows[i]["candidate"], pile=pile, exhausted=loss, to=gains))
    require(all(len(series[i]) == len(exhausted)+1 for i in live), "missing rounds")
    if len(live) == 2:
        require(all(rows[i]["tcp"] == total for i, total in live.items())
                and lost == rows[0]["exhausted"], "final counts")
    return events


def extract(year, district, rows, path):
    if year == 2011:
        with pdfplumber.open(path) as pdf:
            text = "\n".join(x.extract_text() for x in pdf.pages[1:])
        require(district in text, "wrong district")
        body = text.split("TOTALS\n", 1)[1].split("Total Formal Votes")[0]
        pairs = re.findall(r"^([^\n\d(][^\n]*)\n(?:\([^\n]+\)\n)?([\d,]+[^\n]*)", body, re.M)
        require([p[0].strip() for p in pairs] == [r["candidate"] for r in rows], "names")
        series = [[int(t.replace(",", "")) for t in line.split() if t != "ELECTED"]
                  for _, line in pairs]
        loss = re.search(r"Exhausted Votes([^\n]*)", text)[1]
        exhausted = [int(t.replace(",", "")) for t in loss.split()]
    else:
        table = BeautifulSoup(path.read_bytes(), "html.parser").find("table")
        cells = [[c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
                 for tr in table.find_all("tr")]
        def numbers(values):
            return [int(v.replace("ELECTED", "").replace(",", "").strip() or 0)
                    if v != "-" else 0 for v in values if v and v != "EXCLUDED"]
        n = len(rows)
        end = 2*n-2
        series = [numbers(row[1:end]) for row in cells[3:n+3]]
        require(cells[n+4][0] == "Exhausted Votes", "unexpected counts")
        exhausted = numbers(cells[n+4][2:end])
        require(len(exhausted) == 2*(n-2), "incomplete distribution")
    return check_rounds(rows, series, exhausted)


def prepare():
    meta = json.loads((ROOT/"results-provenance.json").read_bytes())
    for y in YEARS:
        print(y, save(f"ballot{y}.json", ballots(y)), flush=True)
    for y in YEARS:
        events = {}
        excluded = []
        for i, (district, rows) in enumerate(official(y).items(), 1):
            if y == 2011 and district == "Penrith":
                continue
            path = ROOT/"returns"/(f"{y}-{i:02}" + (".pdf" if y == 2011 else "-dop.html"))
            digest = sha256(path.read_bytes()).hexdigest()
            require(digest == meta["sha256"][str(path.relative_to(ROOT)).replace("/", chr(92))], "hash")
            try:
                events[district] = extract(y, district, rows, path)
            except ValueError as e:
                if y != 2011 or str(e) != "final counts":
                    raise
                excluded.append(district)
        if y == 2011:
            save("excluded2011.json", dict(missing=["Penrith"], inconsistent=excluded))
        print(y, sum(map(len, events.values())), save(f"rounds{y}.json", events), flush=True)


if __name__ == "__main__":
    prepare()
