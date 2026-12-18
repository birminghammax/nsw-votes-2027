"""R1 district priors and paired t(4) errors. The five frozen estimates stay intact."""
from copy import deepcopy
from datetime import date
import numpy as np

import pass4b
from model import normalise
from model.counts import require
from model.replay import CFG, POLL_DAY, bloc, official
from model.simulation import BLOC, Draws, opv
from model.third.regional import replace_shares
from pass4.draws import (baseline, challenger, integrate, poll, positive, regional_key,
                         stream)
from pass4.evidence import REGION, register
from pass4.fit import residuals

# Parliament of NSW, 2020/21 Final Redistribution. Whole incoming enrolment
# exposed to a candidate in 2019. Other partially exposed seats are not repeats.
REDISTRIBUTED = {"Camden": 6216 / 46492, "Wollondilly": 5432 / 48970}
MIXED = {"Maitland", "Hornsby", "Holsworthy", "Penrith", "Badgerys Creek",
         "Campbelltown", "Leppington", "Londonderry"}
ON, IND = "One Nation", "Independents"


def geography(data, previous, redistribution=False):
    old = {d: r["primary"] / r["formal"] for d, rows in previous.items()
           for r in rows if bloc(r["party"]) == ON}
    flat = float(np.mean(list(old.values()))) if old else None
    profiles = {}
    for d, seat in data["seats"].items():
        if not any(c["party"] == ON for c in seat["candidates"]):
            continue
        local = (REDISTRIBUTED if redistribution else old).get(d)
        regional = None
        if old:
            same = [p for k, p in old.items() if REGION[k] == seat["region"]]
            regional = (sum(same) + flat) / (len(same) + 1)
        kind = "repeat" if local is not None else (
            "uncertain" if redistribution and d in MIXED else "new")
        profiles[d] = dict(kind=kind, flat=flat, local=local, regional=regional)
    return profiles


def change(seat, profile):
    if not profile or profile["flat"] is None:
        return seat
    result = deepcopy(seat)
    cs = result["candidates"]
    i, = [i for i, c in enumerate(cs) if c["party"] == ON]
    value = profile["local"] if profile["local"] is not None else profile["regional"]
    replace_shares(cs, {i: value})
    return result


def identities(data, previous, year):
    if year == 2011:
        from .identity07 import MATCHES
    recent = register(year - 4, date.fromisoformat(data["cutoff"])) if previous else {}
    records = {}
    for d, seat in data["seats"].items():
        old = {r["candidate"].casefold(): (r["party"], r["elected"]) for r in previous.get(d, [])}
        for c in seat["candidates"]:
            if c["party"] != IND:
                continue
            name = c["id"]
            key = name.casefold()
            role, when = "unknown", None
            if year == 2011:
                role, when = MATCHES.get((d, name), (role, when))
            elif d in recent and key in recent[d][2]:
                when, _, people = recent[d]
                label, _, won = people[key]
                role = classify(label, won)
            elif key in old:
                label, won = old[key]
                # An intervening ballot can end tenure even if the person did not stand.
                if not won or d not in recent:
                    role, when = classify(label, won), str(POLL_DAY[year - 4])
            require(when is None or when <= data["cutoff"], "identity vintage")
            records.setdefault(d, {})[name] = [role, when]
    return records


def classify(label, won):
    return ("incumbent" if bloc(label) == IND else "former") if won else "challenger"


def dispersion(errors):
    # One degree of freedom in the model, no fitted class means or cut points.
    residual = [v - np.mean(v) for v in errors.values() if len(v)]
    if not residual:
        return None
    return float(np.sqrt(np.mean(np.square(np.concatenate(residual))))) or None


def fold(year, training, errors):
    require(sorted(training) == sorted(errors), "independent vintage")
    params, _ = pass4b.calibrate(year, training)
    data, matches, _ = pass4b.prepare(year, params)
    avg, _ = poll(data, CFG.seed, 1)
    swing = np.array(avg["mean"]) - data["prior"]
    centres = {d: baseline(s["candidates"], data["groups"], swing)
               for d, s in data["seats"].items()}
    previous = official(year - 4) if year > 2011 else {}
    return (params, data, matches, centres, dispersion(errors),
            geography(data, previous, year == 2023), identities(data, previous, year))


def learn(training, errors, year, data, matches, centres, actual):
    training[year] = residuals(data, actual, centres, matches)
    errors[year] = []
    for d, seat in data["seats"].items():
        truth = {r["candidate"]: r["primary"] / r["formal"] for r in actual[d]}
        errors[year].extend(truth[c["id"]] - centres[d][i]
                            for i, c in enumerate(seat["candidates"]) if c["party"] == IND)


def raw_votes(d, seat, swing, groups, params, seed, independent_sd):
    cs = seat["candidates"]
    parties = [BLOC.get(c["party"], c["party"]) for c in cs]
    centre = baseline(cs, groups, swing)
    rho = params.regional_correlation
    sd = np.array([independent_sd if b == IND and independent_sd is not None else
                   params.local_scale * (params.challenger_scale if challenger(b) else 1.)
                   for b in parties])
    n = len(swing)
    if rho:
        for i, c in enumerate(cs):
            shared = stream(seed, seat["region"], regional_key(c)).standard_t(4, n) / np.sqrt(2)
            centre[:, i] += sd[i] * np.sqrt(rho) * shared
    scales = sd * np.sqrt(1 - rho)
    raw = centre + scales * np.column_stack([
        stream(seed, "local", d, i).standard_t(4, n) for i in range(len(cs))]) / np.sqrt(2)
    return raw, centre, scales, parties


def district(d, seat, swing, groups, params, seed, independent_sd=None):
    raw, centre, scales, parties = raw_votes(d, seat, swing, groups, params, seed, independent_sd)
    n, k = raw.shape
    votes = normalise(positive(raw))
    flows, exhaust = np.array(seat["flows"]), np.array(seat["exhaustion"])
    win, second, margins, lost = opv(votes, flows, exhaust)
    native = integrate(raw, centre, scales, win, flows, exhaust, stream(seed, "tail", d, k))
    counts = np.bincount(k * win + second, minlength=k*k).reshape(k, k)
    require(np.all(native > 0) and abs(native.sum()/n - 1) < 1e-10
            and np.isfinite(margins).all() and counts.sum() == n, "invalid native probabilities")
    result = dict(ids=[c["id"] for c in seat["candidates"]], blocs=parties,
                  primary=(votes.sum(axis=0)/n).tolist(), win=(native/n).tolist(),
                  winner_runner_counts=counts.tolist(), exhaustion=float(lost.mean()))
    return result, win, margins


ARMS = ("4b", "G", "I", "GI")


def paired(d, data, swing, params, seed, sd, profiles):
    seat = data["seats"][d]
    alt = change(seat, profiles.get(d))
    cache = {}
    for arm in ARMS:
        use_g = "G" in arm and alt is not seat
        use_i = "I" in arm and sd is not None and any(
            c["party"] == IND for c in seat["candidates"])
        key = use_g, use_i
        if key not in cache:
            cache[key] = district(d, alt if use_g else seat, swing, data["groups"],
                                  params, seed, sd if use_i else None)
        yield arm, cache[key]


def simulate(data, params, seed, sd, profiles):
    avg, swing = poll(data, seed, CFG.draws)
    ds = sorted(data["seats"])
    blocs = sorted({BLOC.get(c["party"], c["party"]) for s in data["seats"].values()
                    for c in s["candidates"]})
    shape = (CFG.draws, 93)
    runs = {name: Draws(name, avg, ds, blocs, np.full(shape, -1, np.int16),
                        np.empty(shape), {}) for name in ARMS}
    for j, d in enumerate(ds):
        for name, (record, idx, margin) in paired(d, data, swing, params, seed, sd, profiles):
            run = runs[name]
            run.seats[d] = record
            run.margins[:, j] = margin
            run.winners[:, j] = np.array([blocs.index(b) for b in record["blocs"]])[idx]
    return runs
