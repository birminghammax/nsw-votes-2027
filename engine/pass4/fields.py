"""As-of inputs for fixed ballots, by-elections and conditional future slates."""
from collections import Counter
from copy import deepcopy
from datetime import date, timedelta
import numpy as np

from model import normalise
from model.counts import require
from model.replay import (bloc, flow_model, official, read, snapshot, transfer_group,
                          POLL_DAY)
from model.third.candidates import CHECKED, SOURCES
from .evidence import (REGION, LABELS, continuity, register, history, identity)
from .fit import regional_opv


def announcements(data, labels, sources):
    """Change labels on existing slots only. A dual nomination needs two slots."""
    require(date.fromisoformat(data["cutoff"]) >= CHECKED and data["day"] == str(POLL_DAY[2027]),
            "announcement vintage")
    seen, announced = set(), set()
    for b, url, records in sources:
        for d, name in records.items():
            require(name not in seen and url.startswith("https://"), "duplicate announcement")
            cs = data["seats"][d]["candidates"]
            slots = [c for c in cs if c["party"] == b]
            if b in ("Liberal", "Nationals") and not slots:
                slots = [c for c in cs if c["group"] == "Coalition"]
            if b == "Independents":
                first, last = name.casefold().rsplit(" ", 1)
                slots = [c for c, old in zip(cs, labels[d]) if c in slots
                         and old.casefold().startswith(last+" "+first)]
            require(len(slots) == 1 and " slot" in slots[0]["id"], "ambiguous announcement")
            c = slots[0]
            if b == "Independents":
                c["identity"] = list(labels[d])[cs.index(c)].casefold()
            c.update(id=name, party=b)
            if b == "One Nation":
                announced.add(d)
            seen.add(name)
    return announced


def enrich(data, labels, previous, params, flows, stage, register_rows):
    medians, matches = history(previous), {}
    for d, seat in data["seats"].items():
        cs = seat["candidates"]
        require(len(cs) == len(labels[d]), "identity alignment")
        seat["region"] = REGION[d]
        for c, label in zip(cs, labels[d].values(), strict=True):
            c["label"] = label
        matches[d] = []
        if stage != "A":
            matches[d] = continuity(cs, list(labels[d].values()), previous.get(d, []),
                                    register_rows.get(d), medians, params.continuity_weight,
                                    REGION[d])
        if stage == "D":
            regional_opv(seat, flows, params.opv_shrinkage)
    return matches


def prepare(year, params, flows, stage="D", sources=SOURCES):
    require(stage in "ABCD" and year in POLL_DAY, "invalid replay")
    data = snapshot(year)
    require(data["baseline"] == year-4 and date.fromisoformat(data["cutoff"]) < POLL_DAY[year],
            "invalid vintage")
    labels = read(f"ballot{min(year, 2023)}")
    previous = official(year-4) if year > 2011 else {}
    announced = set()
    if year == 2027:
        for d, cs in data["seats"].items():
            if len(cs["candidates"]) > len(labels[d]):
                labels[d]["One Nation slot"] = "One Nation"
            for c in cs["candidates"]:
                c["identity"] = None
        announced = announcements(data, labels, sources)
    rows = register(year-4, date.fromisoformat(data["cutoff"])) if previous else {}
    matches = enrich(data, labels, previous, params, flows, stage, rows)
    return data, matches, announced


def by_field(day, fields, year, params, flows):
    """Replace only the dated districts. Rebuild the previous-election swing anchor."""
    when = date.fromisoformat(day)
    require(POLL_DAY[year] < when < POLL_DAY[year+4], "invalid term")
    cutoff = when-timedelta(days=1)
    labels = read(f"ballot{year}")
    for d, f in fields.items():
        labels[d] = {k: LABELS.get(v, v) for k, v in sorted(f.items())}
    previous = official(year)
    groups = ["Coalition", "Greens", "Labor", "Rest"]
    estimate = flow_model(year+4)
    totals, seats = Counter(), {}
    for d, field in labels.items():
        def bucket(p):
            g = transfer_group(bloc(p))
            return g if g in groups else "Rest"
        base, old = Counter(), {}
        for r in previous[d]:
            fraction = r["primary"]/r["formal"]
            base[bucket(r["party"])] += fraction
            old[r["candidate"]] = fraction
        buckets = np.array([bucket(p) for p in field.values()])
        weights = np.array([old.get(name, .02) for name in field])
        values = normalise(np.array([max(.005, base[g])*weights[i]/weights[buckets == g].sum()
                                     for i, g in enumerate(buckets)]))
        cs, f, e = [], [], []
        for i, (name, label) in enumerate(field.items()):
            totals[buckets[i]] += values[i]
            cs.append(dict(id=name, party=bloc(label), group=str(buckets[i]), primary=float(values[i]),
                           identity=identity(day, name) if d in fields else name.casefold()))
            rates = [estimate(transfer_group(bloc(label)), transfer_group(bloc(p)))
                     for p in field.values()]
            f.append([v if i != j else 0 for j, (_, v) in enumerate(rates)])
            e.append(rates[0][0])
        seats[d] = dict(candidates=cs, flows=f, exhaustion=e)
    data = dict(day=day, cutoff=str(cutoff), seats=seats, baseline=year,
                prior=[totals[g]/93 for g in groups], groups=groups)
    enrich(data, labels, previous, params, flows, "D", register(year, cutoff))
    return data


def official_field(data, ballot, released, cutoff, previous, params, flows):
    """Switch all slots to verified nominations, rebuilding priors and OPV arrays."""
    require(date(2027, 2, 25) <= released <= cutoff < POLL_DAY[2027]
            and set(ballot) == set(previous) == set(data["seats"]) and len(ballot) == 93,
            "incomplete or unavailable nomination file")
    new = deepcopy(data)
    new["cutoff"] = str(cutoff)
    estimate = flow_model(2027)
    for d, f in ballot.items():
        require(len(f) >= 2 and all(f), "invalid ballot")
        seat = new["seats"][d]
        base = Counter()
        for r in previous[d]:
            base[transfer_group(bloc(r["party"]))] += r["primary"]/r["formal"]
        gs = [transfer_group(bloc(p)) for p in f.values()]
        probs = normalise(np.array([max(.005, base[g])/gs.count(g) for g in gs]))
        seat["candidates"] = [dict(id=name, party=bloc(label), group=gs[i], primary=float(probs[i]))
                              for i, (name, label) in enumerate(f.items())]
        seat["flows"] = [[estimate(a, b)[1] if i != j else 0 for j, b in enumerate(gs)]
                         for i, a in enumerate(gs)]
        seat["exhaustion"] = [estimate(a, a)[0] for a in gs]
    enrich(new, ballot, previous, params, flows, "D", register(2023, cutoff))
    return new
