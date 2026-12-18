"""Score native marginals separately from raw joint counts."""
from collections import defaultdict
import math
import numpy as np

from model.counts import require
from model.calibration import summary

# Audit strata only. Never exposed to estimation or simulation.
SELECTED = {2015: {"Sydney"}, 2019: {"Orange", "Wagga Wagga", "Cootamundra", "Murray"},
            2023: {"Upper Hunter", "Willoughby"}}


def score_one(seat, winner, shares):
    p = np.array(seat["win"])
    counts = np.sum(seat["winner_runner_counts"], axis=1)
    n = int(counts.sum())
    w = seat["ids"].index(winner)
    require(np.isclose(p.sum(), 1) and min(p) >= 0 and set(shares) == set(seat["ids"]),
            "field or mass mismatch")
    err = [100*(q-shares[k]) for q, k in zip(seat["primary"], seat["ids"], strict=True)]
    return dict(correct=int(p.argmax() == w), brier=float(np.sum((p-(np.arange(len(p)) == w))**2)),
                raw=float(-math.log(p[w])) if p[w] > 0 else None,
                half=-math.log((counts[w]+.5)/(n+.5*len(p))), zero=int(counts[w] == 0),
                zero_candidates=int((counts == 0).sum()), errors=err, minimum=float(p.min()),
                max_delta=float(np.max(np.abs(p-counts/n))))


def reduce_rows(rows):
    err = np.array([e for row in rows for e in row["errors"]])
    return dict(n=len(rows), correct=sum(r["correct"] for r in rows),
                brier=float(np.mean([r["brier"] for r in rows])),
                raw=None if any(r["raw"] is None for r in rows) else float(np.mean([r["raw"] for r in rows])),
                half=float(np.mean([r["half"] for r in rows])), zero=sum(r["zero"] for r in rows),
                zero_candidates=sum(r["zero_candidates"] for r in rows),
                minimum=min(r["minimum"] for r in rows), max_delta=max(r["max_delta"] for r in rows),
                mae=float(np.abs(err).mean()), rmse=float(np.sqrt(np.mean(err**2))))


def reliability(rows):
    bins = defaultdict(list)
    for label, p, won in rows:
        bins[label, min(int(p*10), 9)].append((p, won))
    return [[label, i, len(v), *map(float, np.mean(v, axis=0))]
            for (label, i), v in sorted(bins.items())]


def score(run, actual, road):
    bins, rows = [], {}
    obs = dict.fromkeys(run.blocs, 0)
    for d, seat in run.seats.items():
        winner, = [r["candidate"] for r in actual[d] if r["elected"]]
        truth = {r["candidate"]: r["primary"]/r["formal"] for r in actual[d]}
        rows[d] = score_one(seat, winner, truth)
        for name, party, p in zip(seat["ids"], seat["blocs"], seat["win"], strict=True):
            bins.append((party, p, int(name == winner)))
            obs[party] += int(name == winner)
    intervals, errors = {}, {}
    for b, v in road["seat_distribution"].items():
        intervals[b] = dict(actual=obs[b], quantiles=v["quantiles"])
        errors[b] = v["mean"]-obs[b]
    stats = reduce_rows(list(rows.values()))
    return dict(**stats, accuracy=stats["correct"]/93, seats=errors, intervals=intervals,
                calibration=reliability(bins), rows=rows)


def totals(folds):
    records = list(folds.values())
    outside = [row for year, fold in folds.items() if int(year) in SELECTED
               for d, row in fold["rows"].items() if d not in SELECTED[int(year)]]
    require(len(outside) == 272, "wrong comparison cohort")
    return {**summary(records), **reduce_rows([r for fold in records for r in fold["rows"].values()]),
            "outside": reduce_rows(outside)["brier"]}


def gates(runs, pass2):
    first = runs[0]
    return dict(accuracy=first["correct"] >= 330, brier=first["brier"] <= .165,
                outside=first["outside"] <= pass2["outside"],
                native=all(r["raw"] is not None and r["minimum"] > 0 for r in runs),
                half=first["half"] <= .365, coverage80=first["80"]["covered"] >= 18,
                coverage95=first["95"]["covered"] >= 21,
                score95=first["95"]["interval_score"] <= 11.41,
                seeds=bool(np.ptp([r["brier"] for r in runs]) <= .002 and
                           np.ptp([r["correct"] for r in runs]) <= 3))
