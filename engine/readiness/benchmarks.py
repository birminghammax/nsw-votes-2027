"""Locked primary-seed comparators on the same four election-eve vintages."""
from model import calibration, swing_calibration as v2
from model.third.regional import regional_inputs
from model.replay import POLL_DAY, official, snapshot, simulate_fold
from model.counts import require
from pass4 import review, metrics
from pass4.evidence import write_once
from .lock import begin, frozen, verify


def main():
    out = begin("benchmarks", "benchmarks")
    prior, counts, folds = {}, {}, {}
    for year in calibration.YEARS:
        print("Benchmarks", year, flush=True)
        with review.prediction(year, str(POLL_DAY[year])):
            data = snapshot(year)
            runs = {m: simulate_fold(data, m) for m in calibration.METHODS}
            original = runs["ELECTION_DAY"]
            if prior:
                runs["pass1"] = simulate_fold(data, "ELECTION_DAY",
                    calibrator=calibration.Calibration(year, prior))
                for name, prepare in [("pass2", v2.prepare), ("pass3", regional_inputs)]:
                    variant, profiles = prepare(year, data)
                    model = v2.SwingCalibration(year, prior, counts, profiles)
                    runs[name] = simulate_fold(variant, "ELECTION_DAY", calibrator=model)
            else:
                runs.update(dict.fromkeys(("pass1", "pass2", "pass3"), original))
            seals = {k: review.signature(v) for k, v in runs.items()}
        write_once(out / f"{year}.json", dict(cutoff=data["cutoff"], signatures=seals))
        truth = official(year)
        for name, run in runs.items():
            folds.setdefault(name, {})[year] = metrics.score(run, truth, run.road())
        prior[year] = calibration.residuals(original, truth)
        counts[year] = v2.breakthrough_counts(original, truth)
    archive = frozen.load(frozen.REFERENCE / "components-4713.json")
    totals = {k: metrics.totals(v) for k, v in folds.items()}
    require(totals["pass2"] == archive["totals"]["pass2"], "Pass 2 mismatch")
    totals["pass4"] = archive["totals"]["D"]
    verify()
    write_once(out / "scores.json", dict(folds=folds, totals=totals))
    print({k: v["brier"] for k, v in totals.items()})


if __name__ == "__main__":
    main()
