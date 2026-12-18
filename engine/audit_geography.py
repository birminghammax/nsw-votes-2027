"""Private diagnostic of One Nation district variation. No fitting or publication."""

import json
from pathlib import Path
from statistics import correlation, mean
import sys

import verify_pass4b as frozen
from model.counts import require
from model.replay import POLL_DAY, official
from pass4 import review
from pass4.evidence import REGION, write_once


def ranks(values):
    """Average ranks, including ties."""
    return [sum(y < x for y in values) + (1 + values.count(x)) / 2 for x in values]


def compare(actual, predicted):
    if not actual or len(actual) != len(predicted):
        raise ValueError("Expected paired district shares")
    errors = [p - a for a, p in zip(actual, predicted)]
    bias = mean(errors)
    return {
        "n": len(actual),
        "actual_mean": mean(actual),
        "predicted_mean": mean(predicted),
        "mae": mean(map(abs, errors)),
        "centred_mae": mean(abs(e - bias) for e in errors),
        "flat_centred_mae": mean(abs(a - mean(actual)) for a in actual),
        "rank_correlation": correlation(ranks(actual), ranks(predicted))
        if len(set(actual)) > 1 and len(set(predicted)) > 1 else None,
    }


def replay(year):
    seed = frozen.PRIMARY
    record = frozen.load(frozen.OUT / f"{seed}-{year}.json")
    with review.prediction(year, str(POLL_DAY[year])):
        params = frozen.candidate.Parameters(**record["params"])
        data, matches, _ = frozen.candidate.prepare(year, params)
        require(matches == record["matches"] and data["cutoff"] == record["cutoff"], "inputs")
        run, _ = frozen.simulate(data, params, seed)
        require(review.signature(run) == record["prediction"], "prediction drift")
    rows = {}
    for district, candidates in official(year).items():
        for candidate in candidates:
            if candidate["party"] != "Pauline Hanson's One Nation":
                continue
            seat = run.seats[district]
            i = seat["ids"].index(candidate["candidate"])
            require(seat["blocs"][i] == "One Nation" and district not in rows, "ballot")
            rows[district] = dict(actual=candidate["primary"]/candidate["formal"],
                                  predicted=seat["primary"][i], region=REGION[district])
    require(len(rows) == {2019: 12, 2023: 17}[year], "incomplete field")
    return rows


def main():
    sys.addaudithook(review.guard)
    seal = frozen.OUT / "freeze.json"
    require(review.digest(seal) == "cb74b1e750f5d4c1d1ad0eb08dd70188f3de2e36364faf18e3c0409bf38f9e42", "seal")
    for name, expected in frozen.load(seal)["hashes"].items():
        require(review.digest(frozen.OUT / name) == expected, name)
    require(json.loads(json.dumps(frozen.inventory())) == frozen.load(frozen.OUT / "inputs.json"), "inventory")
    rows = {y: replay(y) for y in (2019, 2023)}
    scores = {}
    for year, field in rows.items():
        scores[str(year)] = compare([r["actual"] for r in field.values()],
                                    [r["predicted"] for r in field.values()])
    common = sorted(rows[2019].keys() & rows[2023].keys())
    actual = [rows[2023][d]["actual"] for d in common]
    scores["repeat_model"] = compare(actual, [rows[2023][d]["predicted"] for d in common])
    scores["repeat_previous"] = compare(actual, [rows[2019][d]["actual"] for d in common])
    script = review.digest(Path(__file__))
    write_once(frozen.OUT.parent / "geography" / f"{script}.json",
               dict(script=script, rows=rows, scores=scores, common=common))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
