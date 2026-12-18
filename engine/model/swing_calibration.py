"""Second, offline NSW calibration. No publication or live database entry point."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .backtest import METHODS
from .calibration import Calibration, YEARS, MAJORS, evaluate, residuals, summary
from .counts import OUT, require, save
from .replay import CFG, bloc, official, pinned, read, simulate_fold, snapshot

CHALLENGERS = ("Independents", "Others")


def reweight(candidates, previous, labels, pair):
    """Split the pooled residual prior using returning names and notional finalists."""
    rest = [c for c in candidates if c["group"] == "Rest"]
    if not rest:
        return
    mass = sum(c["primary"] for c in rest)
    weights = []
    for c in rest:
        name = c["id"]
        label = labels[name]
        old = previous.get(name)
        w = .02
        if old:
            w = max(w, old["primary"]/old["formal"])
            if old["elected"]:
                w = max(.40, w)
        if "IND" in pair and label == "Independent":
            w = max(w, .20)
        if "SFF" in pair and label.startswith("Shooters"):
            w = max(w, .20)
        weights.append(w)
    # If the previous winner returns, retain their personal support even
    # after a party switch. Do not assign it to the party's replacement.
    for i, c in enumerate(rest):
        if previous.get(c["id"], {}).get("elected"):
            weights[i] = max(weights[i], 4*(sum(weights)-weights[i]))
    for c, w in zip(rest, weights):
        c["primary"] = mass*w/sum(weights)


def prepare(year, data):
    require(year in (*YEARS[1:], 2027) and data["baseline"] == year-4, "wrong vintage")
    result = deepcopy(data)
    field = read(f"ballot{min(year, 2023)}")
    previous = official(year-4)
    pairs = {d: (a, b) for d, a, _, b in pinned(f"m{year}.json")} if year in (2015, 2023) else {}
    national = {d for d, labels in field.items() if "Nationals" in map(bloc, labels.values())}
    total = Counter(p for labels in field.values() for p in set(labels.values()))
    rural = Counter(p for d in national for p in set(field[d].values()))
    profiles = {}
    for d, seat in result["seats"].items():
        cs = seat["candidates"]
        labels = field[d]
        if year != 2027:
            old = {r["candidate"]: r for r in previous.get(d, [])}
            reweight(cs, old, labels, pairs.get(d, ()))
        # Future slots retain ballot order, with a possible appended One Nation slot.
        names = list(labels)
        info = []
        for i, c in enumerate(cs):
            p = labels[names[i]] if i < len(names) else "One Nation"
            require(bloc(p) == c["party"], "candidate order")
            exposure = (rural[p]+2)/(total[p]+10)
            concentration = exposure/(len(national)/93) if d in national else (1-exposure)/(1-len(national)/93)
            info.append((p, concentration, c["primary"]))
        profiles[d] = info
    return result, profiles


def breakthrough_counts(run, actual):
    """Only previous low-base independents and minor candidates enter the rates."""
    counts = {b: [0, 0] for b in CHALLENGERS}
    for district, seat in run.seats.items():
        rows = {r["candidate"]: r for r in actual[district]}
        for name, b, mean in zip(seat["ids"], seat["blocs"], seat["primary"], strict=True):
            if b in counts and mean < .15:
                r = rows[name]
                counts[b][0] += int(r["primary"]/r["formal"] >= .20)
                counts[b][1] += 1
    return counts


class SwingCalibration:
    def __init__(self, year, prior, counts, profiles):
        self.base = Calibration(year, prior)
        require(sorted(prior) == sorted(counts), "rate vintage")
        self.profiles = profiles
        self.rates = {}
        rng = np.random.default_rng(CFG.seed+2)
        # Shared heavy-tailed swing, in addition to existing poll variance.
        self.wave = rng.standard_t(4, CFG.draws)*CFG.seat_sd/2
        self.party_wave = {}
        for b in CHALLENGERS:
            hits, n = np.sum([counts[y][b] for y in sorted(counts)], axis=0)
            require(0 <= hits <= n, "invalid rate")
            a, z = (1, 9) if b == "Independents" else (1, 49)
            self.rates[b] = float((hits+a)/(n+a+z))
        # One shared draw per affiliation models a party-wide good or bad campaign.
        for label in sorted({p for seat in profiles.values() for p, _, _ in seat}):
            self.party_wave[label] = rng.gamma(1, 1, CFG.draws)

    def for_seat(self, district):
        profile = self.profiles[district]
        def adjust(rng, support, parties, batch):
            out = self.base(rng, support, parties, batch)
            n = len(out)
            a, c = (np.flatnonzero(np.array(parties) == b) for b in MAJORS)
            if len(a) and len(c):
                # An occasional local departure can exceed the historical residuals.
                swing = self.wave[batch] + rng.standard_t(4, n)*CFG.seat_sd/2
                left, right = out[:, a].sum(1), out[:, c].sum(1)
                shift = np.clip(swing, -left, right)
                for idx, old, delta in ((a, left, shift), (c, right, -shift)):
                    w = out[:, idx]/np.where(old > 0, old, 1)[:, None]
                    w[old == 0] = 1/len(idx)
                    out[:, idx] = w*(old+delta)[:, None]
            # Draw an alternative primary share for a local breakthrough.
            # Competing claims on support are reconciled simultaneously.
            target = np.zeros_like(out)
            for i, (b, (label, concentration, prior)) in enumerate(zip(parties, profile, strict=True)):
                if b not in CHALLENGERS or prior >= .15:
                    continue
                rate = self.rates[b]
                if b == "Others":
                    rate = rate*concentration**2*self.party_wave[label][batch]
                chosen = (rng.random(n) < rate) & (out[:, i] < .20)
                target[chosen, i] = .20 + .40*rng.beta(2, 4, chosen.sum())
            hit = target.sum(1) > 0
            if hit.any():
                proposed = target[hit]
                weights = np.where(proposed > 0, 0, out[hit])
                rest = (1-proposed.sum(1)).clip(min=0)
                available = weights.sum(1)
                revised = proposed + weights*(rest/np.where(available > 0, available, 1))[:, None]
                out[hit] = revised/revised.sum(1)[:, None]
            require(np.isfinite(out).all() and out.min() >= 0 and
                    np.allclose(out.sum(1), 1, rtol=0, atol=1e-10), "primary conservation")
            return out
        return adjust


def large_swings(year, actual):
    """Scoring only. Compare the same district name across elections."""
    def contrast(rows):
        return sum((r["primary"]/r["formal"])*(1 if bloc(r["party"]) == "Labor" else -1)
                   for r in rows if bloc(r["party"]) in ("Liberal", "Nationals", "Labor"))/2
    if year == 2011:
        old = {d: (r[0]-r[1]-r[2])/200 for d, r in read("primary07").items()}
    else:
        old = {d: contrast(rows) for d, rows in official(year-4).items()}
    return [d for d in actual if d in old and abs(contrast(actual[d])-old[d]) >= .10-1e-12]


def diagnostics(run, actual, large):
    groups = {"large": [], "independent": [], "minor": []}
    for d, seat in run.seats.items():
        elected, = [r["candidate"] for r in actual[d] if r["elected"]]
        winner = seat["ids"].index(elected)
        b = seat["blocs"][winner]
        prob = np.array(seat["win"])
        y = np.arange(len(prob)) == winner
        row = (int(prob.argmax() == winner), float(((prob-y)**2).sum()))
        if d in large:
            groups["large"].append(row)
        if b not in MAJORS:
            groups["independent" if b == "Independents" else "minor"].append(row)
    return {g: dict(n=len(rows), correct=sum(t[0] for t in rows),
                    brier_sum=sum(t[1] for t in rows)) for g, rows in groups.items()}


def projection(prior, counts):
    raw = snapshot(2027)
    digest = save("fold2027.json", raw)
    data, profiles = prepare(2027, raw)
    model = SwingCalibration(2027, prior, counts, profiles)
    run = simulate_fold(data, METHODS[0], calibrator=model)
    path = OUT/"draws2027-calibration-v2.npz"
    if not path.exists():
        with path.open("xb") as f:
            np.savez_compressed(f, winners=run.winners, margins=run.margins)
    with np.load(path) as check:
        require(np.array_equal(check["winners"], run.winners)
                and np.array_equal(check["margins"], run.margins), "archive mismatch")
    return save("forecast2027-calibration-v2.json", dict(
        private=True, training=sorted(prior), input_sha256=digest,
        archive_sha256=sha256(path.read_bytes()).hexdigest(), average=run.average,
        blocs=run.blocs, districts=run.districts, seats=run.seats, **run.road()))


def main():
    prior, counts, folds = {}, {}, {}
    for y in YEARS:
        raw = snapshot(y)
        digest = save(f"fold{y}.json", raw)
        runs = {m: simulate_fold(raw, m) for m in METHODS}
        original = runs[METHODS[0]]
        rates = {}
        if prior:
            runs["pass1"] = simulate_fold(raw, METHODS[0], calibrator=Calibration(y, prior))
            data, profiles = prepare(y, raw)
            model = SwingCalibration(y, prior, counts, profiles)
            rates = model.rates
            runs["pass2"] = simulate_fold(data, METHODS[0], calibrator=model)
        else:
            runs["pass1"] = runs["pass2"] = original
        actual = official(y)
        large = large_swings(y, actual)
        metrics = {k: evaluate(v, actual) for k, v in runs.items()}
        diagnostics_by_method = {k: diagnostics(v, actual, large) for k,v in runs.items()}
        folds[y] = dict(training=sorted(prior), input_sha256=digest, rates=rates,
                        scores=metrics, diagnostics=diagnostics_by_method)
        prior[y] = residuals(original, actual)
        counts[y] = breakthrough_counts(original, actual)
        r = metrics["pass2"]
        print(y, round(r["accuracy"]*93), r["brier"], r["coverage95"], r["seats"], flush=True)
    reference = json.loads((OUT/"calibration-replay-v1.json").read_bytes())
    for y, fold in folds.items():
        for k in (*METHODS, "pass1"):
            old = reference["folds"][str(y)]["scores"]["adjusted" if k=="pass1" else k]
            require(old == fold["scores"][k], "reference mismatch")
    totals = {label: {m: summary([folds[y]["scores"][m] for y in years]) for m in runs}
              for label, years in [("all", YEARS), ("post_start", YEARS[1:])]}
    code = {p.name: sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob("*.py")}
    report = dict(folds=folds, totals=totals, code=code, draws=CFG.draws, seed=CFG.seed,
                  private_projection_sha256=projection(prior, counts))
    print("Replay digest", save("calibration-replay-v2.json", report))


if __name__ == "__main__":
    main()
