"""Forward-only general and by-election replays. Never open prospective labels."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import json
import sys

import numpy as np

from model.calibration import YEARS
from model.counts import require
from model.replay import CFG, POLL_DAY, official
from pass4 import review, metrics
from pass4.draws import poll
from pass4.evidence import source, standard, write_once
from pass4.fields import by_field
import pass4b

from .experiment import ARMS, dispersion, fold, geography, learn, paired, simulate
from .lock import begin, digest, frozen, verify


def byelections(year, training, errors, out):
    waves = source("waves")
    predictions = {name: {} for name in ARMS}
    sd = dispersion(errors)
    for day, fields in source("fields").items():
        if not str(POLL_DAY[year]) < day < str(POLL_DAY[year+4]):
            continue
        with review.prediction(year + 4, day, False):
            params, _ = pass4b.calibrate(year + 4, training)
            data = by_field(day, fields, year, params, {})
            profiles = geography(data, official(year))
            for tag in (["neutral", "dated"] if day in waves else ["neutral"]):
                if tag == "dated":
                    data["polls"] = [waves[day]]
                _, swing = poll(data, CFG.seed, CFG.draws, tag == "neutral")
                for d, field in fields.items():
                    for arm, (seat, _, _) in paired(d, data, swing, params, CFG.seed, sd, profiles):
                        predictions[arm][day, d, tag] = (seat, "both" if standard(field) else "absent")
        write_once(out / f"by-{day}.json", {a: {str(k): v for k, v in rows.items() if k[0] == day}
                                          for a, rows in predictions.items()})
    return predictions


def run_seed(seed):
    out = begin("replay", "experiment", "identity07", "replay")
    training, errors = {}, {}
    scores, by = ({a: {} for a in ARMS} for _ in range(2))
    for y in YEARS:
        print(seed, y, flush=True)
        with review.prediction(y, str(POLL_DAY[y])):
            params, data, matches, centres, sd, profiles, identities = fold(y, training, errors)
            runs = simulate(data, params, seed, sd, profiles)
            signatures = {k: review.signature(r) for k, r in runs.items()}
            predictions = dict(params=asdict(params), prediction=signatures["4b"], matches=matches,
                               cutoff=data["cutoff"], training=sorted(training))
        write_once(out / f"{seed}-{y}.json", dict(frozen=predictions, signatures=signatures,
                   inputs=digest(data), independent_sd=sd, identities=identities, geography=profiles))
        require(predictions == frozen.load(frozen.OUT / f"{seed}-{y}.json"), "4b prediction drift")
        actual = official(y)
        for arm, run in runs.items():
            road = run.road()
            require(abs(sum(road["probabilities"].values()) - 1) < 1e-12, "government allocation")
            scores[arm][y] = metrics.score(run, actual, road)
            if seed == CFG.seed:
                write_once(out / f"{arm}-{y}.json", dict(seats=run.seats, road=road))
        del runs, run
        learn(training, errors, y, data, matches, centres, actual)
        if seed == CFG.seed:
            for arm, rows in byelections(y, training, errors, out).items():
                by[arm].update(rows)
    totals = {a: metrics.totals(v) for a, v in scores.items()}
    reference = frozen.load(frozen.OUT / f"run-{seed}.json")
    require(json.loads(json.dumps(scores["4b"])) == reference["folds"]
            and totals["4b"] == reference["totals"], "4b scoring drift")
    if seed == CFG.seed:
        separate = {a: review.by_scores(rows) for a, rows in by.items()}
        require(separate["4b"] == reference["by"], "by-election drift")
        write_once(out / "by-scores.json", separate)
    verify()
    write_once(out / f"scores-{seed}.json", dict(folds=scores, totals=totals))
    return totals


def main():
    out = begin("replay", "experiment", "identity07", "replay")
    with ProcessPoolExecutor(max_workers=3) as pool:
        runs = list(pool.map(run_seed, review.SEEDS))
    comparator = frozen.load(frozen.REFERENCE / "components-4713.json")["totals"]["pass2"]
    decision = {a: metrics.gates([r[a] for r in runs], comparator) for a in ARMS}
    write_once(out / "gates.json", dict(comparator=comparator, results=decision))
    print(decision)


if __name__ == "__main__":
    main()
