"""Private verification and write-once research freeze. Run from the repository root."""
from dataclasses import asdict, fields
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from audit_pass4 import entry_scores
from model.calibration import YEARS
from model.counts import ROOT, require
from model.replay import CFG, POLL_DAY, official, read, snapshot
from model.third.candidates import SOURCES
from pass4 import review
from pass4.draws import baseline, poll, simulate
from pass4.evidence import LOCAL, write_once
from pass4.fit import residuals
from pass4.metrics import gates, score, totals
import pass4b as candidate

REFERENCE = LOCAL/"89f6e8e67e5f0ffd63bfa16ae627fc0d79a6a9ac5e034255cf05e8e367aed30d"
OUT = ROOT/"pass4b"
SCENARIOS = ("historical", "announced", "expanded", "full")
PRIMARY, *REPEATS = review.SEEDS


def load(path):
    return json.loads(path.read_bytes())


def inventory():
    base = review.manifest()
    require(sha256(json.dumps(base, sort_keys=True).encode()).hexdigest() == REFERENCE.name
            and review.digest(REFERENCE/"manifest.json") ==
            "96f3324fcfc7e5255c0b28cefce89d74b7adb443df8767dd19a728ff8177bedd",
            "Pass 4 code, environment, protocol or inputs changed")
    require(review.digest(REFERENCE/"components-4713.json") ==
            "9295683fba0735b0e3dd3b6340b5edb571a65932fe2b7f74dfed163f880617cf"
            and review.digest(REFERENCE/"pre-nomination.json") ==
            "0a20087793e6078598b584f68249456c050375af287e791f59335197537a56e5",
            "Stage C reference or recruitment freeze changed")
    scripts = [Path("engine")/f for f in ("pass4b.py", "verify_pass4b.py", "audit_pass4.py",
                                          "src/nsw_votes/official.py")]
    files = [*scripts, *REFERENCE.glob("*.json"), *(LOCAL/"returns").glob("*.json"),
             *(ROOT/"pass3-audit").glob("*.json")]
    return dict(parent=REFERENCE.name, base=base, extra={p.as_posix(): review.digest(p) for p in files},
                parameters=[f.name for f in fields(candidate.Parameters)], stage="C")


def verify_statewide(data, year):
    original = snapshot(year)
    for d, seat in data["seats"].items():
        require(all(seat[k] == original["seats"][d][k] for k in ("flows", "exhaustion")),
                "unexpected transfer or exhaustion adjustment")


def replay(seed):
    training, folds, by = {}, {}, {}
    for y in YEARS:
        print("Historical replay", seed, y, flush=True)
        with review.prediction(y, str(POLL_DAY[y])):
            params, slates = candidate.calibrate(y, training)
            data, matches, _ = candidate.prepare(y, params)
            verify_statewide(data, y)
            avg, _ = poll(data, seed, 1)
            shift = np.array(avg["mean"])-data["prior"]
            centres = {d: baseline(s["candidates"], data["groups"], shift)
                       for d, s in data["seats"].items()}
            run, road = simulate(data, params, seed)
            evidence = dict(params=asdict(params), prediction=review.signature(run),
                            matches=matches, cutoff=data["cutoff"], training=sorted(training))
        write_once(OUT/f"{seed}-{y}.json", evidence)
        truth = official(y)
        folds[str(y)] = score(run, truth, road)
        training[y] = residuals(data, truth, centres, matches)
        if seed == PRIMARY:
            with review.prediction(y+4, str(POLL_DAY[y+4]), False):
                following, _ = candidate.calibrate(y+4, training)
            by.update(review.by_tests(y, following, {}))
    report = dict(folds=folds, totals=totals(folds))
    if by:
        write_once(OUT/"by-predictions.json", {str(k): v for k, v in by.items()})
        report["by"] = review.by_scores(by)
    write_once(OUT/f"run-{seed}.json", report)
    return report


def compare(seed, report):
    reference = load(REFERENCE/"components-4713.json")
    for y in YEARS:
        old = load(REFERENCE/f"components-4713-{y}.json")
        new = load(OUT/f"{seed}-{y}.json")
        old["params"].pop("opv_shrinkage")
        require(all(new[k] == old[k] for k in ("params", "training", "matches", "cutoff")),
                "calibration or vintage mismatch")
        if seed == PRIMARY:
            require(new["prediction"] == old["predictions"]["C"], "Stage C signature mismatch")
    require(report["totals"] == totals(report["folds"]), "inconsistent scores")
    if seed == PRIMARY:
        require(report["folds"] == reference["scores"]["C"] and
                report["totals"] == reference["totals"]["C"], "Stage C score mismatch")
        by = load(OUT/"by-predictions.json")
        require(len(by) == 47 and sum(v["n"] for v in report["by"].values()) == 47,
                "incomplete by-election evaluation")


def equal_numeric(run, road, alt, other):
    require(road == other and np.array_equal(run.winners, alt.winners)
            and np.array_equal(run.margins, alt.margins)
            and all(dict(s, ids=alt.seats[d]["ids"]) == alt.seats[d]
                    for d, s in run.seats.items()), "announcement changed numerical output")


def forward():
    # The primary replay has already independently reconstructed the four training folds.
    training = {}
    for y in YEARS:
        with review.prediction(y, str(POLL_DAY[y])):
            params, slates = candidate.calibrate(y, training)
            data, matches, _ = candidate.prepare(y, params)
            avg, _ = poll(data, PRIMARY, 1)
            shift = np.array(avg["mean"])-data["prior"]
            centres = {d: baseline(s["candidates"], data["groups"], shift)
                       for d, s in data["seats"].items()}
            if y == 2023:
                entry = candidate.entry_snapshot(data, params, slates, set())
        training[y] = residuals(data, official(y), centres, matches)
    check = entry_scores(entry["rates"], entry["last"], read("ballot2023"))
    write_once(OUT/"entry-2023.json", check)
    with review.prediction(2027, "2026-12-19"):
        params, slates = candidate.calibrate(2027, training)
        data, _, announced = candidate.prepare(2027, params)
        verify_statewide(data, 2027)
        prior = candidate.entry_snapshot(data, params, slates, announced)
        variants = []
        for skip in ({"Greens"}, {"Liberal", "Nationals"}):
            alt, _, names = candidate.prepare(2027, params, [s for s in SOURCES if s[0] not in skip])
            require(names == announced and alt != data, "ineffective sensitivity test")
            variants.append(alt)
        def coalition(q):
            return [c["party"] for c in q["seats"]["Port Stephens"]["candidates"]
                    if c["group"] == "Coalition"]
        require(coalition(data) == ["Nationals"] and coalition(variants[1]) == ["Liberal"],
                "expected sole Coalition relabelling")
    old = load(REFERENCE/"pre-nomination.json")
    old["params"].pop("opv_shrinkage")
    require(prior == old, "retained parameters or entry inputs changed")
    write_once(OUT/"pre-nomination.json", prior)
    for mode in SCENARIOS:
        with review.prediction(2027, "2026-12-19"):
            run, road, rates = candidate.simulate_slate(data, params, slates, prior, mode)
            for alt in variants:
                other, alt_road, alt_rates = candidate.simulate_slate(alt, params, slates, prior, mode)
                require(alt_rates == rates, "nomination probabilities moved")
                equal_numeric(run, road, other, alt_road)
        require(rates == load(REFERENCE/f"conditional-{mode}.json")["entry"], "field draw changed")
        write_once(OUT/f"conditional-{mode}.json", dict(digest=review.signature(run), road=road,
                   seats=run.seats, entry=rates))
        print("Verified scenario and both invariance tests", mode, flush=True)


def seal():
    reports = [load(OUT/f"run-{s}.json") for s in review.SEEDS]
    for seed, report in zip(review.SEEDS, reports, strict=True):
        compare(seed, report)
    results = [r["totals"] for r in reports]
    comparator = load(REFERENCE/"components-4713.json")["totals"]["pass2"]
    decisions = gates(results, comparator)
    names = ["inputs.json", "by-predictions.json", "entry-2023.json", "pre-nomination.json",
             *(f"run-{s}.json" for s in review.SEEDS),
             *(f"{s}-{y}.json" for s in review.SEEDS for y in YEARS),
             *(f"conditional-{m}.json" for m in SCENARIOS)]
    require(len(fields(candidate.Parameters)) == 5 and CFG.draws == 50000, "budget or draw count")
    hashes = {name: review.digest(OUT/name) for name in names}
    files = inventory()
    sources = {p: Path(p).read_text(encoding="utf-8")
               for p in (*files["base"]["inputs"], *files["extra"]) if p.endswith(".py")}
    hashes["source.json"] = write_once(OUT/"source.json", sources)
    record = dict(status="final pre-election research candidate", promoted=False, stage="C",
                  selected_after_ablation=True, gates=decisions, prospective="pending",
                  hashes=hashes, seeds=review.SEEDS, draws=CFG.draws)
    print("Research freeze", write_once(OUT/"freeze.json", record), decisions)


def main(action):
    sys.addaudithook(review.guard)
    inv = inventory()
    if action != "prepare":
        require((OUT/"inputs.json").exists(), "prepare inputs first")
    write_once(OUT/"inputs.json", inv)
    if action == "primary":
        result = replay(PRIMARY)
        compare(PRIMARY, result)
        print("Exact Stage C match", result["totals"], result["by"])
    elif action in ("repeat", "forward"):
        compare(PRIMARY, load(OUT/f"run-{PRIMARY}.json"))
        if action == "repeat":
            for seed in REPEATS:
                result = replay(seed)
                compare(seed, result)
                print(result["totals"], flush=True)
        else:
            forward()
    elif action == "seal":
        seal()
    else:
        require(action == "prepare", "unknown action")
    require(inventory() == inv, "source drift")


if __name__ == "__main__":
    main(sys.argv[1])
