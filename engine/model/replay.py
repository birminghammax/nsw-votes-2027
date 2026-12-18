"""Private retrospective runs. No live ingestion or production tier changes."""
from collections import Counter
from dataclasses import asdict
from datetime import date, timedelta
from hashlib import sha256
import json
import platform
from pathlib import Path

import numpy as np

from . import Config, normalise, shares
from .backtest import DATES, METHODS, score
from .counts import OUT, ROOT, group, require, save
from .pendulum import AS_OF, BASE, margins, official, pinned
from .simulation import _draws

GROUPS = ["Coalition", "Greens", "Labor", "One Nation", "Rest"]
POLL_DAY = {date.fromisoformat(t).year: date.fromisoformat(t) for t in (*DATES, "2027-03-13")}
CFG = Config(region_sd=0)
HASHES = {
    "primary07": "38023c557db5633a58f22aa1d369207565797dc3500dd2960252407794eae859",
    "ballot2011": "2991e189a9a882a3ca2a005185eb14ad310c3ad418b89baa40cda3b27112eb4d",
    "ballot2015": "7265b62df8268cb0c2e80734920b4c1c7c5d061f9ca47ee181ada94a07db2eac",
    "ballot2019": "9fd664d8e1cce20dee58ebee857a493e0ee03c0d5607fc1dfe0e0165bcd70faf",
    "ballot2023": "37204b9c69f1849534eeeec9574fa6aa78a8cd0d12d9a7ca82e45e96b9e43ff8",
    "rounds2011": "191d01d63c7e819fa0007c595300aa98bd57c8600cdee378bbd7ad50d8ac3364",
    "rounds2015": "43c84716d9b82b3524ba9b3c901f36b48ca0c9f4d57fadeeddcdde8ec3d709fd",
    "rounds2019": "11cb753a52d18cf73ea9919439461ee606012965d05012c24169d94a918e43cc",
    "rounds2023": "6af8a5453ce8933c83013872c7ccd5130f577c4089df060e96d25a49a7533cf4",
}


def read(key):
    raw = ((ROOT if key == "primary07" else OUT)/f"{key}.json").read_bytes()
    require(sha256(raw).hexdigest() == HASHES[key], "unreviewed data")
    return json.loads(raw)


def flow_model(year):
    # 2007 indicative Labor/Coalition destinations and exhaustion, NSW Parliament p59.
    if year == 2011:
        counts = {"Greens": (86350, 25745, 99881), "Rest": (52897, 67808, 134502)}
        pooled = (139247, 93553, 234383)
        def estimate(source, target):
            a, c, e = counts.get(source, pooled)
            return e/(a+c+e), {"Labor": a, "Coalition": c}.get(target, (a+c)/2)
        return estimate

    totals, lost, gains, exposure = Counter(), Counter(), Counter(), Counter()
    for old in range(2011, year, 4):
        field = read(f"ballot{old}")
        for d, events in read(f"rounds{old}").items():
            for event in events:
                source = group(field[d][event["source"]])
                totals[source] += event["pile"]
                lost[source] += event["exhausted"]
                for name, gain in event["to"].items():
                    key = source, group(field[d][name])
                    gains[key] += gain
                    exposure[key] += event["pile"]-event["exhausted"]
    pooled = sum(lost.values())/sum(totals.values())
    fallback = sum(gains.values())/sum(exposure.values())
    def estimate(source, target):
        key = source, target
        # Regularise sparse and unseen directions towards a common recipient.
        return ((lost[source]+1000*pooled)/(totals[source]+1000),
                (gains[key]+1000*fallback)/(exposure[key]+1000))
    return estimate


def aggregate(rows, cutoff, groups, simple):
    values, ages, keys = [], [], set()
    for stamp, firm, a, c, g, _, _, on in rows:
        age = (cutoff-date.fromisoformat(stamp)).days
        require(age >= 0 and (firm, stamp) not in keys, "future or duplicate poll")
        keys.add((firm, stamp))
        if age > 120:
            continue
        x = {"Labor": a, "Coalition": c, "Greens": g, "Rest": 100-a-c-g}
        if "One Nation" in groups:
            require(on is not None, "missing split")
            x["One Nation"] = on
            x["Rest"] -= on
        values.append(shares([x[k]/100 for k in groups]))
        ages.append(age)
    require(values, "no observations")
    w = np.ones(len(values)) if simple else np.exp2(-np.array(ages)/CFG.half_life)
    w /= w.sum()
    mean = w @ values
    scatter = w @ ((np.array(values)-mean)**2)
    sd = np.sqrt(CFG.common_sd**2 + (CFG.pollster_sd**2 + scatter)*(w @ w))
    return dict(mean=mean.tolist(), sd=sd.tolist(), groups=groups, weights=w.tolist())


def bloc(label):
    g = group(label)
    if g == "Coalition":
        return "Nationals" if label == "NP" or label.startswith("National Party") else "Liberal"
    if g == "Rest":
        return "Independents" if label in ("Independent", "IND", "") else "Others"
    return g


def transfer_group(b):
    if b in ("Liberal", "Nationals"):
        return "Coalition"
    return b if b in GROUPS else "Rest"


def snapshot(year):
    day = POLL_DAY[year]
    cutoff = min(AS_OF, day-timedelta(days=1))
    current = year == 2027
    groups = GROUPS if current else [g for g in GROUPS if g != "One Nation"]
    field = read(f"ballot{2023 if current else year}")
    prior = official(year-4) if year != 2011 else None
    old07 = read("primary07") if year == 2011 else None
    adjusted = margins(year) if year in (2015, 2023) else None
    cross_party = {d: "Greens" if "GRN" in (holder, opponent) else "Rest"
                   for d, holder, _, opponent in pinned(f"m{year}.json")} if adjusted else {}
    estimate = flow_model(year)
    seats = {}
    # Statewide prior for districts whose boundaries changed.
    state = Counter()
    if prior:
        for rows in prior.values():
            for r in rows:
                g = group(r["party"])
                state[g if g in groups else "Rest"] += r["primary"]
        state = {g: state[g]/sum(state.values()) for g in groups}
    totals = Counter()
    for d, labels in field.items():
        # Party slots only in the forward projection. Retain the previous local field.
        entrants = [(name, bloc(label)) for name, label in labels.items()]
        if current:
            entrants = [(f"{b} slot {i}", b) for i, (_, b) in enumerate(entrants, 1)]
            if not any(b == "One Nation" for _, b in entrants):
                entrants.append(("One Nation slot", "One Nation"))
        buckets = [transfer_group(b) for _, b in entrants]
        buckets = [k if k in groups else "Rest" for k in buckets]
        base = Counter()
        previous = {}
        if old07:
            a, l, n, g, cd, rest = old07[d]
            base.update(Labor=a/100, Coalition=(l+n)/100, Greens=g/100, Rest=(cd+rest)/100)
        elif adjusted:
            i, j, margin = adjusted[d]
            base.update(state)
            names = ["Labor", "Coalition", "Rest"]
            if 2 not in (i, j):
                shift = (.5+(1-2*i)*margin/100) - BASE[year]/100
                base["Labor"] += shift
                base["Coalition"] -= shift
            else:
                # Convert the notional pair to a prior, reserving support for other groups.
                names[2] = cross_party[d]
                base[names[i]] = .75*(.5+margin/100)
                base[names[j]] = .75*(.5-margin/100)
                other = [k for k in groups if k not in (names[i], names[j])]
                for k in other:
                    base[k] = .25*state[k]/sum(state[x] for x in other)
        else:
            for r in prior[d]:
                g = group(r["party"])
                share = r["primary"]/r["formal"]
                base[g if g in groups else "Rest"] += share
                previous[r["candidate"]] = share
        # Allocate pooled votes by exact previous identity where available, otherwise equally.
        weights = np.array([previous.get(name, .02) for name in labels])
        if len(weights) < len(entrants):
            weights = np.append(weights, .02)
        support = normalise(np.array([
            max(.005, base[k])*weights[i]/weights[np.array(buckets) == k].sum()
            for i, k in enumerate(buckets)]))
        candidates, flows, exhaustion = [], [], []
        for i, (name, b) in enumerate(entrants):
            k = buckets[i]
            totals[k] += support[i]
            candidates.append(dict(id=name, party=b, group=k, primary=float(support[i])))
            source = transfer_group(b)
            params = [estimate(source, transfer_group(t)) for _, t in entrants]
            exhaustion.append(params[0][0])
            flows.append([w if j != i else 0 for j, (_, w) in enumerate(params)])
        seats[d] = dict(candidates=candidates, region="NSW", flows=flows, exhaustion=exhaustion)
    require(len(seats) == 93, "seat count")
    return dict(seats=seats, groups=groups, prior=[totals[k]/93 for k in groups],
                cutoff=str(cutoff), day=str(day), baseline=year-4,
                polls=pinned("reviewed-nsw.json")[str(year)], config=asdict(CFG))


def simulate_fold(data, method, *, calibrator=None):
    day = date.fromisoformat(data["day"])
    cutoff = date.fromisoformat(data["cutoff"])
    require(day == POLL_DAY[day.year] and cutoff < day and data["baseline"] == day.year-4,
            "invalid fold")
    groups = data["groups"]
    avg = aggregate(data["polls"], cutoff, groups, method == "SIMPLE_AVERAGE")
    return _draws(data, method, CFG, (day-cutoff).days, sorted(data["seats"]), groups,
                  shares(data["prior"]), avg, calibrator=calibrator)


def main():
    for year in POLL_DAY:
        data = snapshot(year)
        digest = save(f"fold{year}.json", data)
        print(year, digest, flush=True)
        if year == 2027:
            run = simulate_fold(data, METHODS[0])
            summary = dict(average=run.average, blocs=run.blocs, districts=run.districts,
                           seats=run.seats, input_sha256=digest, **run.road())
            save("forecast2027.json", summary)
            path = OUT/"draws2027.npz"
            if not path.exists():
                with path.open("xb") as f:
                    np.savez_compressed(f, winners=run.winners, margins=run.margins)
            with np.load(path) as check:
                require(np.array_equal(check["winners"], run.winners)
                        and np.array_equal(check["margins"], run.margins), "archive mismatch")
            break
        predictions = {}
        for method in METHODS:
            run = simulate_fold(data, method)
            run.road()
            predictions[method] = run
        actual = official(year)
        metrics = {k: score(v, actual) for k, v in predictions.items()}
        save(f"scores{year}.json", metrics)
        print(year, metrics[METHODS[0]]["accuracy"], flush=True)
    files = [f"{prefix}{year}.json" for year in POLL_DAY if year < 2027
             for prefix in ("ballot", "rounds", "scores", "fold")]
    files += ["draws2027.npz", "forecast2027.json", "fold2027.json", "excluded2011.json"]
    manifest = dict(python=platform.python_version(), numpy=np.__version__,
                    code={p.name: sha256(p.read_bytes()).hexdigest()
                          for p in Path(__file__).parent.glob("*.py")},
                    files={p.name: sha256(p.read_bytes()).hexdigest()
                           for p in (OUT/name for name in files)})
    original = OUT/"replay-manifest.json"
    if original.exists():
        require(json.loads(original.read_bytes())["files"] == manifest["files"], "archive mismatch")
        digest = sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
        save(f"replay-manifest-{digest}.json", manifest)
    else:
        save(original.name, manifest)


if __name__ == "__main__":
    main()
