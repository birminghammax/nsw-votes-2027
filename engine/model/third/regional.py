"""Candidate continuity and regional support using prior results only."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from ..swing_calibration import (Calibration, SwingCalibration, YEARS, CFG, OUT, METHODS,
                                 prepare, evaluate, summary, residuals, breakthrough_counts,
                                 diagnostics, large_swings, official, simulate_fold, snapshot,
                                 read, require, save)
from ..replay import bloc

# Selected NSWEC first preferences, keyed by the next general election.
# See docs/calibration-v3.md for NSWEC reports and inclusion limits.
# (contest year, district, previous ballot identity, votes, formal, elected)
EVIDENCE = {
    2015: [(2012, "Sydney", "GREENWICH Alex", 17687, 37395, True)],
    2019: [(2016, "Orange", "DONATO Philip", 11487, 48344, True),
           (2017, "Murray", "DALTON Helen", 14332, 45551, False),
           (2017, "Cootamundra", "STADTMILLER Matthew", 10621, 45608, False),
           (2018, "Wagga Wagga", "McGIRR Joe", 12003, 47218, True),
           (2018, "Wagga Wagga", "MCDONAGH Seb", 4682, 47218, False)],
    2023: [(2021, "Upper Hunter", "McNAMARA Dale", 5845, 47453, False),
           (2022, "Willoughby", "PENN Larissa", 12920, 43563, False)],
    2027: [(2024, "Pittwater", "SCRUBY Jacqui", 25705, 47450, True)],
}


def replace_shares(cs, changes):
    """Keep other candidates in proportion. Do not change the statewide swing anchor."""
    other = sum(c["primary"] for i, c in enumerate(cs) if i not in changes)
    remaining = 1-sum(changes.values())
    require(other > 0 and remaining > 0 and all(0 <= v < 1 for v in changes.values())
            and set(changes) <= set(range(len(cs))), "invalid local shares")
    for i, c in enumerate(cs):
        c["primary"] = changes.get(i, c["primary"]*remaining/other)


def regional_inputs(year, raw):
    data, profiles = prepare(year, raw)
    field = read(f"ballot{min(year, 2023)}")
    previous = official(year-4)
    changes = {}
    # Partially pool earlier One Nation contested-seat shares when historical
    # polls only report a combined residual. Never infer a statewide share here.
    if year < 2027:
        old = {d: r["primary"]/r["formal"] for d, rows in previous.items()
               for r in rows if bloc(r["party"]) == "One Nation"}
        if old:
            median = float(np.median(list(old.values())))
            for d, seat in data["seats"].items():
                for i, c in enumerate(seat["candidates"]):
                    if c["party"] == "One Nation":
                        changes.setdefault(d, {})[i] = (old.get(d, median)+median)/2
    for election, d, name, votes, formal, won in EVIDENCE[year]:
        require(year-4 < election < year and 0 < votes < formal, "invalid evidence vintage")
        i = list(field[d]).index(name)
        c = data["seats"][d]["candidates"][i]
        require(year == 2027 or c["id"] == name, "identity mismatch")
        # A by-election without a full field can exaggerate local strength.
        # Shrink elected candidates toward the prior winner anchor, others
        # toward the existing local prior. Discount a party switch by half.
        anchor = .40 if won else c["primary"]
        weight = .375 if (election == 2021 and d == "Upper Hunter") else .75
        changes.setdefault(d, {})[i] = weight*votes/formal + (1-weight)*anchor
    if year == 2027:
        # Kiama's former independent winner did not contest the 2025 by-election.
        # Use the aggregate independent vote, without implying any new nomination.
        cs = data["seats"]["Kiama"]["candidates"]
        i, = [i for i,c in enumerate(cs) if c["party"] == "Independents"]
        changes["Kiama"] = {i: (544+429+676+69+5225)/49895}
    for d, values in changes.items():
        cs = data["seats"][d]["candidates"]
        replace_shares(cs, values)
        profiles[d] = [(p, concentration, c["primary"])
                       for (p, concentration, _), c in zip(profiles[d], cs, strict=True)]
    return data, profiles


def regional_scores(run, actual, data):
    metrics = {}
    for label in ("One Nation", "Others", "Shooters"):
        errors, seats, wins, correct = [], 0., 0, 0
        for d, seat in run.seats.items():
            if label != "One Nation" and not any(c["party"] == "Nationals"
                                                  for c in data["seats"][d]["candidates"]):
                continue
            rows = {r["candidate"]:r for r in actual[d]}
            for i, name in enumerate(seat["ids"]):
                r = rows[name]
                if not (r["party"].startswith("Shooters") if label == "Shooters"
                        else seat["blocs"][i] == label):
                    continue
                errors.append(abs(seat["primary"][i]-r["primary"]/r["formal"]))
                seats += seat["win"][i]
                wins += int(r["elected"])
                correct += int(r["elected"] and np.argmax(seat["win"]) == i)
        metrics[label] = dict(n=len(errors), absolute_pp=100*sum(errors),
                              expected=seats, actual=wins, correct=correct)
    return metrics


def replay():
    folds, prior, counts = {}, {}, {}
    for y in YEARS:
        raw = snapshot(y)
        digest = save(f"fold{y}.json", raw)
        original = simulate_fold(raw, METHODS[0])
        runs = {"original": original}
        if prior:
            old, profiles = prepare(y, raw)
            runs["pass2"] = simulate_fold(old, METHODS[0],
                                          calibrator=SwingCalibration(y, prior, counts, profiles))
            new, profiles = regional_inputs(y, raw)
            runs["pass3"] = simulate_fold(new, METHODS[0],
                                          calibrator=SwingCalibration(y, prior, counts, profiles))
        else:
            runs["pass2"] = runs["pass3"] = original
        actual = official(y)
        large = large_swings(y, actual)
        folds[y] = dict(training=sorted(prior), input_sha256=digest,
                        scores={k:evaluate(v, actual) for k,v in runs.items()},
                        regional={k:regional_scores(v, actual, raw) for k,v in runs.items()},
                        diagnostics={k:diagnostics(v, actual, large) for k,v in runs.items()})
        prior[y] = residuals(original, actual)
        counts[y] = breakthrough_counts(original, actual)
        r = folds[y]["scores"]["pass3"]
        print(y, round(93*r["accuracy"]), r["brier"], r["coverage95"], flush=True)
    reference = json.loads((OUT/"calibration-replay-v2.json").read_bytes())
    for y, fold in folds.items():
        for method, key in [("original", METHODS[0]), ("pass2", "pass2")]:
            require(fold["scores"][method] == reference["folds"][str(y)]["scores"][key],
                    "baseline changed")
    totals = {label: {k:summary([folds[y]["scores"][k] for y in years]) for k in runs}
              for label, years in [("all", YEARS), ("post_start", YEARS[1:])]}
    report = dict(folds=folds, totals=totals, draws=CFG.draws, seed=CFG.seed,
                  source=sha256(Path(__file__).read_bytes()).hexdigest())
    print("Archive", save("calibration-replay-v3.json", report), flush=True)
    return prior, counts


if __name__ == "__main__":
    replay()
