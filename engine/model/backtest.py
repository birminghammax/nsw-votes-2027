"""Walk forward over sealed snapshots. Official returns are scoring inputs only."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from nsw_votes.official import results
from . import instant
from .simulation import simulate

DATES = ("2011-03-26", "2015-03-28", "2019-03-23", "2023-03-25")
METHODS = ("ELECTION_DAY", "UNIFORM_SWING", "SIMPLE_AVERAGE")


def score(run, actual):
    if set(run.districts) != set(actual):
        raise ValueError("district mismatch")
    errors, brier, correct, predictions, outcomes = [], [], [], [], []
    observed = dict.fromkeys(run.blocs, 0)
    for name in run.districts:
        seat = run.seats[name]
        rows = {r["candidate"]: r for r in actual[name]}
        if set(rows) != set(seat["ids"]):
            raise ValueError("candidate mismatch")
        ordered = [rows[i] for i in seat["ids"]]
        truth = np.array([r["elected"] for r in ordered], dtype=int)
        observed[seat["blocs"][truth.argmax()]] += 1
        errors.extend(np.array(seat["primary"]) - [r["primary"]/r["formal"] for r in ordered])
        counts = np.sum(seat["winner_runner_counts"], axis=1)
        probability = counts / len(run.winners)
        predictions.extend(probability)
        outcomes.extend(truth)
        brier.append(np.sum((probability-truth)**2))
        correct.append(truth[probability.argmax()])

    dist = run.road()["seat_distribution"]
    error = {b: dist[b]["mean"] - n for b, n in observed.items()}
    def coverage(i):
        return float(np.mean([v["quantiles"][i] <= observed[b] <= v["quantiles"][-1-i]
                              for b, v in dist.items()]))

    p, y = np.array(predictions), np.array(outcomes)
    bins = np.minimum((10*p).astype(int), 9)
    calibration = []
    for i in np.unique(bins):
        mask = bins == i
        calibration.append([int(i), int(mask.sum()), float(p[mask].mean()), float(y[mask].mean())])
    pp = np.array(errors)*100
    return dict(mae=float(np.abs(pp).mean()), rmse=float(np.sqrt(np.mean(pp**2))),
                seats=error, accuracy=float(np.mean(correct)), brier=float(np.mean(brier)),
                calibration=calibration, coverage80=coverage(1), coverage95=coverage(0))


def evaluate(data, target, raw):
    if (target not in DATES or data["election_day"] != target
            or instant(data["as_of"]).date() >= date.fromisoformat(target)):
        raise ValueError("require a strictly pre-election snapshot")
    actual = results(raw, target[:4])
    return {method: score(simulate(data, method), actual) for method in METHODS}


def report(root):
    lines = ["# NSW Assembly historical validation", "",
             "Only verified, pre-election inputs and reviewed final returns qualify. "
             "Missing scores indicate unavailable evidence. Synthetic test results are excluded.",
             "", "See [methods and scoring definitions](statistical-engine.md).", ""]
    for target in DATES:
        year = target[:4]
        snapshot, returns = root/f"{year}.json", root/f"{year}.csv"
        lines.extend([f"## {year}", ""])
        if not snapshot.is_file() or not returns.is_file():
            notes = ["Unscored."]
            if returns.is_file():
                groups = results(returns.read_bytes(), year)
                notes.append(f"Final returns available for {len(groups)} districts.")
            else:
                notes.append(f"Backtest returns file {returns.name} is missing.")
            if not snapshot.is_file():
                notes.append(f"Missing pre-election snapshot {snapshot.name}.")
            lines.extend([" ".join(notes), ""])
            continue
        payload, raw = snapshot.read_bytes(), returns.read_bytes()
        data = json.loads(payload)
        lines.extend([f"Cut-off {data['as_of']}. Input SHA-256 `{sha256(payload).hexdigest()}`. "
                      f"Returns SHA-256 `{sha256(raw).hexdigest()}`.", ""])
        for method, metrics in evaluate(data, target, raw).items():
            lines.extend([f"### {method}", "", "```json", json.dumps(metrics, indent=2), "```", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".local-data")
    # Keep candidate runs separate from the reviewed fixed-pair report.
    output = Path(".local-data/candidate-backtest.md")
    output.parent.mkdir(exist_ok=True)
    output.write_text(report(path), encoding="utf-8")
