"""Walk-forward calibration experiment on private, pinned NSW replay inputs."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .backtest import METHODS, score
from .counts import OUT, require, save
from .replay import CFG, POLL_DAY, official, simulate_fold, snapshot

YEARS = tuple(y for y in POLL_DAY if y < 2027)
MAJORS = ("Labor", "Coalition")


def residuals(run, actual):
    """Separate local two-party contrasts from shared statewide misses."""
    pools = defaultdict(list)
    for name, seat in run.seats.items():
        rows = {r["candidate"]: r for r in actual[name]}
        major = dict.fromkeys(MAJORS, 0.)
        for key, party, mean in zip(seat["ids"], seat["blocs"], seat["primary"], strict=True):
            row = rows[key]
            err = row["primary"]/row["formal"] - mean
            if party in major:
                major[party] += err
            else:
                pools[party].append(err)
        if all(b in seat["blocs"] for b in MAJORS):
            pools["contrast"].append((major["Labor"]-major["Coalition"])/2)
    return pools


class Calibration:
    def __init__(self, year, prior):
        require(year in POLL_DAY and sorted(prior) == [y for y in YEARS if y < year]
                and prior, "expected strictly earlier elections")
        pools = defaultdict(list)
        shifts = []
        for y in sorted(prior):
            for key, errors in prior[y].items():
                values = np.asarray(errors)
                require(len(values) and np.isfinite(values).all(), "invalid residuals")
                if key == "contrast":
                    shifts.append(values.mean())
                pools[key].extend(values-values.mean())
        require(len(shifts) == len(prior), "missing major contrasts")
        self.pools = {k: np.asarray(v) for k, v in pools.items()}
        # Two prior elections of shrinkage towards existing shared poll variance.
        # Add only excess variance, since the poll simulation already adds noise.
        extra = max(0., sum(v*v-CFG.common_sd**2 for v in shifts)/(2+len(shifts)))
        self.extra_sd = float(np.sqrt(extra))
        self.shared = np.random.default_rng(CFG.seed+1).normal(0, self.extra_sd, CFG.draws)

    def __call__(self, rng, support, parties, batch):
        n = len(support)
        out = support.copy()
        masks = [np.array(parties) == b for b in MAJORS]
        for i, b in enumerate(parties):
            if b not in MAJORS:
                # A statewide One Nation breakout has no equivalent in these folds.
                pool = self.pools.get(b) if b != "One Nation" else None
                noise = rng.choice(pool, n) if pool is not None else rng.normal(0, CFG.seat_sd, n)
                out[:, i] = np.maximum(0, support[:, i]+noise)
        if all(m.any() for m in masks):
            minor = ~(masks[0] | masks[1])
            total = out[:, minor].sum(axis=1)
            out[:, minor] /= np.maximum(1, total)[:, None]
            remaining = np.maximum(0, 1-total)
            a, c = (support[:, m].sum(axis=1) for m in masks)
            shock = rng.choice(self.pools["contrast"], n)+self.shared[batch]
            labor = np.clip((remaining+a-c)/2+shock, 0, remaining)
            for mask, original, target in zip(masks, (a, c), (labor, remaining-labor)):
                weights = support[:, mask]/np.where(original > 0, original, 1)[:, None]
                weights[original == 0] = 1/mask.sum()
                out[:, mask] = weights*target[:, None]
        else:
            for mask in masks:
                if mask.any():
                    out[:, mask] = np.maximum(0, out[:, mask]+rng.normal(0, CFG.seat_sd, (n, mask.sum())))
            total = out.sum(axis=1)
            out[total == 0] = support[total == 0]
            out /= out.sum(axis=1, keepdims=True)
        return out


def evaluate(run, actual):
    result = score(run, actual)
    intervals = {}
    for b, dist in run.road()["seat_distribution"].items():
        observed = round(dist["mean"]-result["seats"][b])
        q = dist["quantiles"]
        intervals[b] = dict(actual=observed, quantiles=q)
    result["intervals"] = intervals
    return result


def summary(records):
    rows = [v for r in records for v in r["intervals"].values()]
    total = len(records)*93
    result = dict(correct=sum(round(r["accuracy"]*93) for r in records), seats=total,
                  brier=float(np.mean([r["brier"] for r in records])), blocs=len(rows))
    for i, level in enumerate((95, 80)):
        widths, penalties = [], []
        for row in rows:
            q, actual = row["quantiles"], row["actual"]
            lo, hi = q[i], q[-1-i]
            widths.append(hi-lo)
            penalties.append(max(lo-actual, actual-hi, 0))
        result[str(level)] = dict(covered=penalties.count(0), width=float(np.mean(widths)),
            interval_score=float(np.mean(widths)+200/(100-level)*np.mean(penalties)))
    return result


def private_projection(prior):
    data = snapshot(2027)
    digest = save("fold2027.json", data)
    run = simulate_fold(data, METHODS[0], calibrator=Calibration(2027, prior))
    summary = dict(average=run.average, blocs=run.blocs, districts=run.districts,
                   seats=run.seats, input_sha256=digest, training=sorted(prior),
                   private=True, **run.road())
    path = OUT/"draws2027-calibration-v1.npz"
    if not path.exists():
        with path.open("xb") as f:
            np.savez_compressed(f, winners=run.winners, margins=run.margins)
    with np.load(path) as check:
        require(np.array_equal(check["winners"], run.winners)
                and np.array_equal(check["margins"], run.margins), "archive mismatch")
    summary["archive_sha256"] = sha256(path.read_bytes()).hexdigest()
    return save("forecast2027-calibration-v1.json", summary)


def main():
    prior, folds = {}, {}
    for year in YEARS:
        data = snapshot(year)
        digest = save(f"fold{year}.json", data)
        model = Calibration(year, prior) if prior else None
        baseline = {m: simulate_fold(data, m) for m in METHODS}
        original = baseline[METHODS[0]]
        adjusted = simulate_fold(data, METHODS[0], calibrator=model) if model else original
        actual = official(year)
        metrics = {m: evaluate(v, actual) for m, v in baseline.items()}
        save(f"scores{year}.json", {m: {k:v for k,v in r.items() if k != "intervals"}
                                   for m,r in metrics.items()})
        metrics["adjusted"] = evaluate(adjusted, actual)
        folds[year] = dict(input_sha256=digest, training=sorted(prior), scores=metrics,
                           extra_sd=model.extra_sd if model else 0.)
        prior[year] = residuals(original, actual)
        r = metrics["adjusted"]
        print(year, round(93*r["accuracy"]), r["brier"], r["coverage95"], r["seats"], flush=True)
    totals = {label: {m: summary([folds[y]["scores"][m] for y in years])
                     for m in (*METHODS, "adjusted")}
              for label, years in [("all", YEARS), ("post_start", YEARS[1:])]}
    print(totals["post_start"]["adjusted"], flush=True)
    code = {p.name: sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob("*.py")}
    # Preserve the original scored experiment independently of forward runs.
    report = dict(folds=folds, totals=totals, code=code, draws=CFG.draws, seed=CFG.seed,
                  private_projection_sha256=private_projection(prior))
    name = "calibration-replay-v1.json"
    if (OUT/name).exists():
        old = json.loads((OUT/name).read_bytes())
        if old["code"] != code:
            require(dict(old, code=code) == report, "first pass changed")
            name = f"calibration-replay-v1-{sha256(json.dumps(code, sort_keys=True).encode()).hexdigest()}.json"
    print("Replay digest", save(name, report))


if __name__ == "__main__":
    main()
