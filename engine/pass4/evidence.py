"""Dated by-election register, stable geography and candidate continuity."""
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json

import numpy as np

from model import normalise
from model.counts import ROOT, require
from model.replay import POLL_DAY, bloc, transfer_group

LOCAL = ROOT / "pass4"
DATES_HASH = "fc30b233315f31b8ef816235b43c8974954cca86aa312982651a017956e3ece7"
PINS = {
    "fields": "deea69c3b9809b7165e09c07a98eb23073109866a622af5e8e390c30a67fa3b9",
    "outcomes": "4faf1266382d66fd378be7f7cbf7cc8ab703988fd40d4ef9c9672fee41085610",
    "waves": "35f5e196ce075a8ac66ad91bec1af543753bfd81b278749fcb501583a29ea924",
}

# Fixed broad physical areas. Same-named districts retain the same area across
# redistributions. No affiliations, local voting data or target results.
AREAS = {
    "North coast": "Ballina|Clarence|Coffs Harbour|Lismore|Myall Lakes|Oxley|Port Macquarie|Tweed",
    "Hunter": "Cessnock|Charlestown|Lake Macquarie|Maitland|Newcastle|Port Stephens|Swansea|Upper Hunter|Wallsend",
    "Central coast": "Gosford|Terrigal|The Entrance|Wyong",
    "South coast": "Bega|Heathcote|Keira|Kiama|Shellharbour|South Coast|Wollongong",
    "Inland": "Albury|Barwon|Bathurst|Burrinjuck|Cootamundra|Dubbo|Goulburn|Monaro|Murray|Murray-Darling|Murrumbidgee|Northern Tablelands|Orange|Tamworth|Wagga Wagga",
    "Sydney north": "Baulkham Hills|Castle Hill|Davidson|Epping|Hornsby|Kellyville|Ku-ring-gai|Lane Cove|Manly|North Shore|Pittwater|Ryde|Wahroonga|Wakehurst|Willoughby",
    "Sydney inner": "Balmain|Canterbury|Coogee|Drummoyne|Heffron|Maroubra|Marrickville|Newtown|Strathfield|Summer Hill|Sydney|Vaucluse",
    "Sydney south": "Bankstown|Cronulla|East Hills|Kogarah|Lakemba|Menai|Miranda|Oatley|Rockdale",
    "Sydney west": "Auburn|Badgerys Creek|Blacktown|Blue Mountains|Cabramatta|Camden|Campbelltown|Fairfield|Granville|Hawkesbury|Holsworthy|Leppington|Liverpool|Londonderry|Macquarie Fields|Mount Druitt|Mulgoa|Parramatta|Penrith|Prospect|Riverstone|Seven Hills|Smithfield|Toongabbie|Winston Hills|Wollondilly",
}
REGION = {d: r for r, names in AREAS.items() for d in names.split("|")}

# Identity expansions for abbreviated NSWEC records. No scores or vote figures.
# Full names only. Leave unresolved differences (e.g. Jeff/Jeffrey) unmatched.
EXPAND = {
    "2011-11-19": "GULAPTIS Chris|ROBINSON David",
    "2012-08-25": "HOENIG Ron",
    "2012-10-27": "GREENWICH Alex",
    "2013-05-25": "MARSHALL Adam",
    "2014-10-25": "HARRISON Jodie|CRAKANTHORP Tim",
    "2016-11-12": "COTSIS Sophie|SCULLY Paul|DONATO Philip",
    "2017-04-08": "FREEMAN Larry|TESCH Liesl|GRIFFIN James|WILSON Felicity",
    "2017-10-14": "COOKE Steph|PASSLOW Jeffrey|SALEAM Jim|STADTMILLER Matthew|EVANS Austin|BALI Stephen",
    "2018-09-08": "GOODLASS Ray|MCDONAGH Seb|McGIRR Joe",
    "2021-05-22": "LAYZELL Dave|McNAMARA Dale",
    "2022-02-12": "HOLGATE James|OVERALL Nichole|GEISELHART Karin|HAWKINS Jeff|HOLLAND Michael|BUCKLEY Courtney|LI Jason Yat-Sen|JAMES Tim",
}
LABELS = {"A": "ALP", "C": "CL", "G": "GNS", "N": "NP", "L": "LP",
          "I": "IND", "-": "", "S": "Shooters", "ON": "One Nation",
          "SP": "Sustainable Australia", "J": "Animal Justice", "D": "Christian Democratic"}


def source(key):
    raw = (ROOT/"pass3-audit"/(key+".json")).read_bytes()
    require(sha256(raw).hexdigest() == PINS[key], "changed by-election source")
    return json.loads(raw)


def write_once(path, obj):
    raw = json.dumps(obj, sort_keys=True, allow_nan=False, indent=2).encode()
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.exists():
        require(path.read_bytes() == raw, f"freeze conflict {path}")
    else:
        with path.open("xb") as f:
            f.write(raw)
    return sha256(raw).hexdigest()


def split():
    """Preparation only. Split scoring labels by date outside prediction."""
    fields, outcomes = source("fields"), source("outcomes")
    require(fields.keys() == outcomes.keys() and sum(map(len, fields.values())) == 28,
            "incomplete register")
    pins = {}
    for day, records in fields.items():
        require(records.keys() == outcomes[day].keys(), "district mismatch")
        for d, field in records.items():
            row = outcomes[day][d]
            votes = row["observations"]
            require(field.keys() == votes.keys() and row["winner"] in field and
                    sum(votes.values()) == row["formal"] and min(votes.values()) >= 0,
                    "invalid by-election")
        pins[day] = write_once(LOCAL/"returns"/(day+".json"), outcomes[day])
    return write_once(LOCAL/"dates.json", pins)


def result(day):
    raw = (LOCAL/"dates.json").read_bytes()
    require(sha256(raw).hexdigest() == DATES_HASH, "unreviewed date register")
    data = (LOCAL/"returns"/(day+".json")).read_bytes()
    require(sha256(data).hexdigest() == json.loads(raw)[day], "changed return")
    return json.loads(data)


def identity(day, name):
    full = next((s for s in EXPAND.get(day, "").split("|") if s.startswith(name+" ")), name)
    return full.casefold() if " " in full else None


def standard(field):
    return bool({"A", "C"} & set(field.values()) and {"N", "L"} & set(field.values()))


def register(previous, cutoff):
    records = {}
    for day, fields in sorted(source("fields").items()):
        if POLL_DAY[previous] < date.fromisoformat(day) <= cutoff:
            rows = result(day)
            for d, field in fields.items():
                row = rows[d]
                people = {identity(day, name): (LABELS.get(p, p), row["observations"][name] /
                          row["formal"], name == row["winner"]) for name, p in field.items()
                          if identity(day, name)}
                records[d] = (day, standard(field), people)
    return records


def affiliation(label):
    b = bloc(label)
    if b == "Others":
        return next((p for p in LABELS.values() if len(p) > 5 and label.startswith(p)), label)
    return transfer_group(b) if b != "Independents" else b


def history(previous):
    """Earlier contested-seat samples. Never give a party an absent-seat zero."""
    rates = defaultdict(list)
    for d, rows in previous.items():
        for r in rows:
            rates[affiliation(r["party"])].append(r["primary"]/r["formal"])
            if bloc(r["party"]) == "One Nation":
                rates[REGION[d], "One Nation"].append(r["primary"]/r["formal"])
    return {p: float(np.median(v)) for p, v in rates.items()}


def personal(share, old, new, medians):
    party = affiliation(old)
    if party == affiliation(new) or party == "Independents":
        return share
    return max(0., share-medians.get(party, share))


def continuity(cs, labels, prior, evidence, medians, w, region):
    """Reserve observed personal support once, then balance the unreserved field."""
    old = {r["candidate"].casefold(): r for r in prior}
    ids = [c.get("identity", c["id"].casefold()) for c in cs]
    base = np.array([c["primary"] for c in cs])
    changes, matches = {}, []
    for i, (c, name, label) in enumerate(zip(cs, ids, labels, strict=True)):
        if name in old and c["party"] in ("Independents", "Others"):
            r = old[name]
            changes[i] = personal(r["primary"]/r["formal"], r["party"], label, medians)
        if c["party"] == "One Nation" and "One Nation" in medians:
            changes[i] = medians.get((region, "One Nation"), medians["One Nation"])
    # A departed independent's personal vote is unavailable to unrelated entrants.
    if any(bloc(r["party"]) == "Independents" and r["candidate"].casefold() not in ids
           for r in prior):
        for i, c in enumerate(cs):
            if c["party"] == "Independents" and ids[i] not in old:
                changes[i] = medians.get("Independents", base[i])
    if evidence:
        day, comparable, people = evidence
        for i, name in enumerate(ids):
            if name is None or name not in people:
                continue
            label, share, won = people[name]
            x = changes.get(i, base[i])
            z = personal(share, label, labels[i], medians)
            matches.append(dict(day=day, index=i, won=won, comparable=comparable, x=float(x), z=z))
            if comparable:
                changes[i] = x+w*(z-x)
    if changes:
        mask = np.array([i in changes for i in range(len(cs))])
        for i, value in changes.items():
            base[i] = value
        if base[~mask].sum() > 0 and base[mask].sum() < 1:
            base[~mask] *= (1-base[mask].sum())/base[~mask].sum()
        for c, v in zip(cs, normalise(base), strict=True):
            c["primary"] = float(v)
    return matches


if __name__ == "__main__":
    print(split())
