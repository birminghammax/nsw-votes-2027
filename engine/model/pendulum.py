"""Offline, fixed-cohort NSW final-pair benchmark. Never publish to the app."""
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from nsw_votes.official import results
from . import Config, normalise
from .backtest import DATES
from .simulation import Draws

ROOT = Path(".local-data")
AS_OF = date(2026, 12, 18)
BLOCS = ["Labor", "Coalition", "Others"]
BASE = {2011: 52.3, 2015: 35.8, 2019: 45.7, 2023: 48., 2027: 54.3}
PINS = {
    "reviewed-nsw.json": "485736bb55253356fffb8685a676af1090ae02026a84de5f29d8b395521e0b2c",
    "m2011.json": "9399f17ba90a1a8a6a0f2f342a16feeb0f489f397a1f97a778a42df7f772bdce",
    "m2015.json": "ce112517f3599f02d21d14df6dcb40ae92eb08b6d8cca45ea2bc3fb0ba2ac5c1",
    "m2023.json": "f8d2cf97366079c33184d2fc53702c2ac414a9b34e84b163e3432c04152b52b3",
}


def pinned(name):
    raw = (ROOT/name).read_bytes()
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"review required for {name}")
    return json.loads(raw)


def official(year):
    raw = (ROOT/f"{year}.csv").read_bytes()
    meta = json.loads((ROOT/"results-provenance.json").read_bytes())["years"][str(year)]
    rows = results(raw, str(year))
    if (sha256(raw).hexdigest() != meta["sha256"]
            or sum(v[0]["formal"] for v in rows.values()) != meta["formal"]
            or sum(map(len, rows.values())) != meta["candidates"]):
        raise ValueError("NSWEC provenance mismatch")
    return rows


def party(p):
    if p in ("ALP", "CL", "Country Labor Party", "Australian Labor Party (NSW Branch)"):
        return 0
    if p in ("LP", "NP", "LIB", "NAT") or p.startswith(
            ("The Liberal Party of Australia", "Liberal Party of Australia", "National Party of Australia")):
        return 1
    return 2 if p in ("GNS", "The Greens", "The Greens NSW") else 3


def margins(year):
    seats = {}
    if year in (2019, 2027):
        for name, rows in official(year-4).items():
            a, b = sorted((r for r in rows if r["tcp"] is not None), key=lambda r: -r["tcp"])
            m = 100*a["tcp"]/(a["tcp"]+b["tcp"]) - 50
            seats[name] = (min(2, party(a["party"])), min(2, party(b["party"])), m)
    else:
        for name, holder, m, opponent in pinned(f"m{year}.json"):
            i = min(2, party(holder))
            seats[name] = (i, min(2, party(opponent)) if opponent else 1-i, float(m))
    if len(seats) != 93 or any((i == j and i != 1) or min(i, j) < 0 or not 0 <= m <= 50
                              for i, j, m in seats.values()):
        raise ValueError("invalid pre-election pairs")
    return dict(sorted(seats.items()))


def average(rows, cutoff, simple=False):
    ages, primary, pair, seen = [], [], [], set()
    for stamp, firm, a, c, g, t, n, on in rows:
        age = (cutoff-date.fromisoformat(stamp)).days
        if age < 0 or (stamp, firm) in seen:
            raise ValueError("future or duplicate wave")
        seen.add((stamp, firm))
        if age > 120:
            continue
        shares = [a, c, g, 100-a-c-g]
        if min(shares) < 0 or (t is not None and not 0 < t < 100):
            raise ValueError("invalid poll")
        ages.append(age)
        primary.append(shares)
        pair.append(t)
    weights = np.ones(len(ages)) if simple else np.exp2(-np.array(ages)/30)
    eligible = np.isfinite(np.array(pair, dtype=float))
    if not eligible.any():
        raise ValueError("no eligible two-party poll")
    return (np.average(primary, axis=0, weights=weights),
            float(np.average(np.array(pair, dtype=float)[eligible], weights=weights[eligible])))


def run(seats, swing, days, method):
    cfg = Config()
    rng = np.random.default_rng(cfg.seed)
    common = rng.normal(0, 100*np.hypot(cfg.common_sd, cfg.drift_sd_30d*np.sqrt(days/30)), cfg.draws)
    winners = np.empty((cfg.draws, len(seats)), dtype=np.int8)
    gap = np.empty_like(winners, dtype=float)
    for col, (i, j, m) in enumerate(seats.values()):
        delta = (1-2*i)*(swing+common) if 2 not in (i, j) else np.zeros(cfg.draws)
        if method == "district":
            delta += rng.normal(0, 100*cfg.seat_sd, cfg.draws)
        winners[:, col] = np.where(m + delta >= 0, i, j)
        gap[:, col] = np.abs(m + delta)
    return Draws(method, {}, list(seats), BLOCS, winners, gap, {}).road()


def score(pred, primary, actual):
    if pred["draws"] != Config().draws:
        raise ValueError("unexpected draw count")
    votes = np.zeros(4)
    truth = []
    for name in sorted(actual):
        for r in actual[name]:
            code = party(r["party"])
            votes[code] += r["primary"]
            if r["elected"]:
                truth.append(min(2, code))
    y = np.eye(3)[truth]
    p = np.array([pred["win"][b] for b in BLOCS]).T
    dist = [pred["seat_distribution"][b] for b in BLOCS]
    totals = y.sum(axis=0)
    error = primary - 100*votes/votes.sum()
    def coverage(k):
        return sum(int(d["quantiles"][k] <= count <= d["quantiles"][-1-k])
                   for count, d in zip(totals, dist))
    bins = np.minimum((p*10).astype(int), 9)
    return dict(mae=np.abs(error).mean(), rmse=np.sqrt((error**2).mean()),
                correct=int((p.argmax(axis=1) == truth).sum()), brier=((p-y)**2).sum(axis=1).mean(),
                errors=[d["mean"]-count for d, count in zip(dist, totals)],
                actual=totals.tolist(), coverage=[coverage(1), coverage(0)],
                calibration=[[int(i), int((bins == i).sum()), p[bins == i].mean(), y[bins == i].mean()]
                             for i in np.unique(bins)])


def current_primaries(rows, days):
    """Keep One Nation separate for the current review window."""
    sample, weights = [], []
    for stamp, _, a, c, g, _, _, on in rows:
        age = (AS_OF-date.fromisoformat(stamp)).days
        if 0 <= age <= 120:
            if on is None or min(on, 100-a-c-g-on) < 0:
                raise ValueError("missing or invalid One Nation split")
            sample.append([a, c, g, on, 100-a-c-g-on])
            weights.append(2**(-age/30))
    mean = np.average(sample, axis=0, weights=weights)
    cfg = Config()
    rng = np.random.default_rng(np.random.SeedSequence([cfg.seed, 1]))
    sd = np.hypot(cfg.common_sd, cfg.drift_sd_30d*np.sqrt(days/30))
    draws = 100*normalise(rng.normal(mean/100, sd, (cfg.draws, 5)))
    return {bloc: dict(average_pct=mean[i], forecast_pct=draws[:, i].mean(),
                       interval80=np.quantile(draws[:, i], [.1, .9]).tolist())
            for i, bloc in enumerate(["Labor", "Coalition", "Greens", "One Nation", "Rest"])}


def main():
    polls = pinned("reviewed-nsw.json")
    for target in (*DATES, "2027-03-13"):
        day = date.fromisoformat(target)
        year = day.year
        cutoff = min(AS_OF, day-timedelta(days=1))
        seats = margins(year)
        forecasts = {}
        for method in ("district", "uniform", "simple"):
            primary, t = average(polls[str(year)], cutoff, method == "simple")
            pred = run(seats, t-BASE[year], (day-cutoff).days, method)
            forecasts[method] = (primary, pred)
            if year == 2027:
                out = dict(as_of=str(cutoff), target=target, seed=Config().seed, inputs=PINS,
                           districts=list(seats), primary_pct=dict(zip([*BLOCS[:2], "Greens", "Rest"], primary)),
                           labor_2pp_pct=t, model="Fixed pairs, no new challengers", **pred)
                out["statewide"] = current_primaries(polls[str(year)], (day-cutoff).days)
                path = ROOT/"nsw-review-2026-12-18.json"
                payload = json.dumps(out, indent=2, allow_nan=False)
                if not path.exists():
                    with path.open("x", encoding="utf8") as f:
                        f.write(payload)
                elif path.read_text(encoding="utf8") != payload:
                    raise ValueError("archive conflict")
                return
        actual = official(year)
        if seats.keys() != actual.keys():
            raise ValueError("district mismatch")
        print(f"## {year}\n")
        print(f"Evidence through {cutoff} Sydney time. Fixed-pair benchmark, 93 districts.\n")
        for method, (primary, pred) in forecasts.items():
            metrics = score(pred, primary, actual)
            metrics["accuracy"] = metrics["correct"]/93
            metrics["calibration"] = [[i, n, round(p, 5), round(y, 5)]
                                      for i, n, p, y in metrics["calibration"]]
            for k in ("accuracy", "brier", "mae", "rmse"):
                metrics[k] = round(metrics[k], 5)
            metrics["errors"] = [round(v, 5) for v in metrics["errors"]]
            print(f"### {method}\n\n```json")
            print("{")
            fields = [f'  "{k}": {json.dumps(v, allow_nan=False)}'
                      for k, v in metrics.items() if k != "calibration"]
            print(",\n".join(fields) + ",")
            print('  "calibration": [')
            print(",\n".join("    " + json.dumps(row) for row in metrics["calibration"]))
            print("  ]\n}")
            print("```\n")


if __name__ == "__main__":
    main()
