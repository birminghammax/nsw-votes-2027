"""Read-only development diagnostics. No network, model edits or holdout access."""
from collections import defaultdict
from hashlib import sha256
import json
from math import exp, log
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1] / ".local-data"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected archive digest for {path.name}")
    return json.loads(raw)


def local_prior(previous, district, region):
    """Repeat the last share, else pool a region with one statewide observation."""
    if district in previous:
        return previous[district]["actual"]
    statewide = mean(r["actual"] for r in previous.values())
    local = [r["actual"] for r in previous.values() if r["region"] == region]
    return (sum(local) + statewide) / (len(local) + 1)


def geography(rows):
    previous = rows["2019"]
    flat = mean(r["actual"] for r in previous.values())
    errors = defaultdict(list)
    for d, row in rows["2023"].items():
        estimates = (flat, row["predicted"], local_prior(previous, d, row["region"]))
        loss = [100 * abs(p - row["actual"]) for p in estimates]
        errors["all"].append(loss)
        errors["repeat" if d in previous else "new"].append(loss)
    return {key: [mean(col) for col in zip(*values)] for key, values in errors.items()}


def check_demosau(polls):
    """Cross-check two archived lower-house rows against manual source review.

    These are checks on an existing research dataset, never import instructions.
    The first column is the archive's report date, not a fieldwork date.
    """
    expected = {
        "2026-08-30": [32, 25, 13, 57, 1028, 23],
        "2026-11-16": [30, 24, 15, 57, 1023, 22],
    }
    for stamp, values in expected.items():
        found = [r[2:] for r in polls if r[:2] == [stamp, "DemosAU"]]
        if found != [values]:
            raise ValueError(f"Review missing, duplicate or revised DemosAU wave {stamp}")


def loss(row, weight):
    """Brier and log loss after mixing with the uniform candidate distribution."""
    k = len(row["errors"])
    if k < 2 or not 0 <= weight <= 1:
        raise ValueError("Bad field or weight")
    p = exp(-row["raw"])
    # (p-y) dot (uniform-y) = 1 - probability of the eventual winner.
    brier = ((1-weight)**2 * row["brier"] + 2*weight*(1-weight)*(1-p)
             + weight**2 * (1-1/k))
    return brier, -log((1-weight)*p + weight/k)


def fit_weight(rows):
    # Least squares on earlier elections only. A flat objective leaves p unchanged.
    linear = sum(1-exp(-r["raw"])-r["brier"] for r in rows)
    quadratic = sum(r["brier"] - 2*(1-exp(-r["raw"])) + 1-1/len(r["errors"]) for r in rows)
    return min(1, max(0, -linear/quadratic)) if quadratic > 1e-12 else 0


def independent_counts(rows):
    """One winner per district. Independence across districts is a sensitivity check."""
    seats = defaultdict(float)
    for r in rows:
        seats[r["district"]] += r["probability"]
    mass = [1.]
    for p in seats.values():
        if not 0 <= p <= 1:
            raise ValueError("Invalid district probability")
        mass = [(1-p)*a + p*b for a, b in zip(mass + [0.], [0.] + mass)]
    return mass


def replay(folds, independents):
    earlier, mixed, original, results = [], [], [], {}
    for year in sorted(folds):
        fold = folds[year]
        weight = fit_weight(earlier)
        rows = list(fold["rows"].values())
        if len(rows) != 93:
            raise ValueError("Incomplete election")
        estimates = [loss(r, weight) for r in rows]
        mixed.extend(estimates)
        original.extend(loss(r, 0) for r in rows)
        earlier.extend(rows)
        records = independents[year]
        actual = sum(r["won"] for r in records)
        interval = fold["intervals"]["Independents"]
        if actual != interval["actual"]:
            raise ValueError("Independent count mismatch")
        mass = independent_counts(records)
        categories = defaultdict(list)
        for record in records:
            categories[record["category"]].append(record)
        results[year] = dict(weight=weight, before=fold["brier"],
                             after=mean(b for b, _ in estimates), actual=actual,
                             expected=sum(r["probability"] for r in records),
                             upper_tail=sum(mass[actual:]), interval=interval["quantiles"][::4],
                             categories={key: [len(group), sum(r["probability"] for r in group),
                                               sum(r["won"] for r in group)]
                                         for key, group in categories.items()})
    results["overall"] = {k: [mean(col) for col in zip(*v)]
                          for k, v in (("original", original), ("mixed", mixed))}
    return results


def main():
    polls = checked(ROOT / "reviewed-nsw.json",
                    "485736bb55253356fffb8685a676af1090ae02026a84de5f29d8b395521e0b2c")
    check_demosau(polls["2027"])
    print("Two archived DemosAU waves match the source review")
    geo = checked(ROOT / "geography/d78ce0a2cd7290f7475007fa2c2b54f110cec78a80e06c2ccad2c411b3e6f3f7.json",
                  "0bc37d77d8756cb1c57bc9fb1285d1e1f37c41cdf044cbd7ad5abd186f70da1a")
    print("District errors in points (flat, frozen, local)", geography(geo["rows"]))
    base = ROOT / "pass4b"
    ind = ROOT / "independent-audit"
    freeze = checked(base / "freeze.json", "cb74b1e750f5d4c1d1ad0eb08dd70188f3de2e36364faf18e3c0409bf38f9e42")
    inventory = checked(ind / "manifest.json", "1e28584de1aa508f1592285db9ca7d53ffb358f5f9f6272e9719c5d94cc11cfa")
    for seed in freeze["seeds"]:
        name = f"run-{seed}.json"
        folds = checked(base / name, freeze["hashes"][name])["folds"]
        records = {year: checked(ind / f"{seed}-{year}.json", inventory["files"][f"{seed}-{year}.json"])
                   for year in folds}
        result = replay(folds, records)
        print(seed, json.dumps(result if seed == 4713 else result["overall"], indent=2))


if __name__ == "__main__":
    main()
