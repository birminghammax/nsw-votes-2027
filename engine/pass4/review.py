"""Run locally with python -B -m pass4.review freeze|main|repeat|components|future|check."""
from contextlib import contextmanager
from dataclasses import asdict, replace
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

from model import swing_calibration as v2
from model.calibration import YEARS, residuals as original_errors
from model.counts import OUT, ROOT, require
from model.replay import CFG, POLL_DAY, official, simulate_fold, snapshot, read
from model.third.candidates import SOURCES
from .draws import baseline, district, poll, simulate, stream
from .evidence import (LOCAL, PINS, result, source, standard, write_once, split,
                       DATES_HASH, register)
from .fields import prepare, by_field
from .fit import fit, inputs, nomination_rates, recruitment, residuals
from .metrics import score, totals, gates, score_one, reduce_rows

PROTOCOL = "74d264e703aab22c441943395a672961a3d787cd39393d6588a141e0fba56698"
SEEDS = (4713, 8713, 12713)
ACTIVE = None


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest():
    protocol = Path("docs/pass4-protocol.md")
    require(digest(protocol) == PROTOCOL, "protocol changed")
    files = [protocol, Path("SPEC.md"), *Path("engine/pass4").glob("*.py"),
             *Path("engine/model").rglob("*.py"), *ROOT.glob("*.csv"),
             *[ROOT/f for f in ("primary07.json", "results-provenance.json", "reviewed-nsw.json",
                                "m2015.json", "m2023.json")], *OUT.glob("ballot*.json"),
             *OUT.glob("rounds*.json"), LOCAL/"dates.json"]
    return dict(inputs={p.as_posix(): digest(p) for p in files}, seeds=SEEDS,
                config=asdict(CFG), evidence=PINS, python=sys.version, numpy=np.__version__)


def guard(event, args):
    if ACTIVE and event == "open" and isinstance(args[0], str):
        path = Path(args[0])
        if ROOT.name in path.parts:
            rel = path.resolve().relative_to(ROOT.resolve()).as_posix()
            require(rel in ACTIVE, f"forbidden prediction read {rel}")


@contextmanager
def prediction(year, day, historical=True):
    global ACTIVE
    files = {"pass3-audit/fields.json", "pass3-audit/waves.json", "pass4/dates.json",
             "results-provenance.json", "reviewed-nsw.json"}
    if year == 2011:
        files.add("primary07.json")
    else:
        files.add(f"{year-4}.csv")
    if historical:
        files.add(f"opv-review/ballot{min(year, 2023)}.json")
        if year in (2015, 2023):
            files.add(f"m{year}.json")
    for old in range(2011, year, 4):
        files.update({f"opv-review/ballot{old}.json", f"opv-review/rounds{old}.json"})
    files.update(f"pass4/returns/{t}.json" for t in source("fields") if t < day)
    ACTIVE = files
    try:
        yield
    finally:
        ACTIVE = None


def signature(run):
    h = sha256(run.winners.tobytes())
    h.update(run.margins.tobytes())
    h.update(json.dumps(run.seats, sort_keys=True, allow_nan=False).encode())
    return h.hexdigest()


def by_tests(year, params, flows):
    forecasts = {}
    waves = source("waves")
    for day, fields in source("fields").items():
        if not str(POLL_DAY[year]) < day < str(POLL_DAY[year+4]):
            continue
        with prediction(year+4, day, False):
            data = by_field(day, fields, year, params, flows)
            for tag in (["neutral", "dated"] if day in waves else ["neutral"]):
                if tag == "dated":
                    data["polls"] = [waves[day]]
                _, swing = poll(data, CFG.seed, CFG.draws, tag == "neutral")
                for d, f in fields.items():
                    seat = district(d, data["seats"][d], swing, data["groups"], params, CFG.seed)[0]
                    forecasts[day, d, tag] = (seat, "both" if standard(f) else "absent")
    return forecasts


def by_scores(forecasts):
    scores = {}
    require(sum(k[-1] == "neutral" for k in forecasts) == 28, "missing by-election")
    for (day, d, tag), (s, participation) in forecasts.items():
        row = result(day)[d]
        truth = {k: v/row["formal"] for k, v in row["observations"].items()}
        scores.setdefault(tag+"-"+participation, []).append(score_one(s, row["winner"], truth))
    return {k: reduce_rows(v) for k, v in scores.items()}


def decompose(data, matches, params, run, previous):
    _, swing = poll(data, CFG.seed, CFG.draws)
    rows = []
    for d, people in matches.items():
        if not people:
            continue
        seat = data["seats"][d]
        local = district(d, seat, swing, data["groups"], replace(params, regional_correlation=0.),
                         CFG.seed)[0]
        for m in people:
            i = m["index"]
            versions = {k: v.seats[d] for k, v in previous.items()}
            versions.update(local=local, D=run.seats[d])
            rows.append(dict(**m, district=d, prior=seat["candidates"][i]["primary"],
                             name=seat["candidates"][i]["id"], versions={
                k: dict(win=s["win"][i], primary=s["primary"][i],
                        pair=float((np.sum(s["winner_runner_counts"], axis=0)[i]+
                                    sum(s["winner_runner_counts"][i]))/CFG.draws),
                        exhausted=s["exhaustion"]) for k, s in versions.items()}))
    return rows


def historical(mode, seed, out):
    training, prior, counts, by, scores, estimates, ledger = {}, {}, {}, {}, {}, {}, {}
    for y in YEARS:
        print(mode, seed, y, flush=True)
        with prediction(y, str(POLL_DAY[y])):
            flows, entry, _ = inputs(y)
            params = fit(y, training, flows, entry)
            estimates[y] = asdict(params)
            data, matches, _ = prepare(y, params, flows)
            avg, _ = poll(data, seed, 1)
            shift = np.array(avg["mean"])-data["prior"]
            centres = {d: baseline(s["candidates"], data["groups"], shift)
                       for d, s in data["seats"].items()}
            runs = {}
            if mode == "components":
                raw = snapshot(y)
                orig = simulate_fold(raw, "ELECTION_DAY")
                runs["A"] = orig
                if prior:
                    old, profiles = v2.prepare(y, raw)
                    model = v2.SwingCalibration(y, prior, counts, profiles)
                    runs["pass2"] = simulate_fold(old, "ELECTION_DAY", calibrator=model)
                else:
                    runs["pass2"] = orig
                b = prepare(y, params, flows, "B")[0]
                runs["B"] = simulate_fold(b, "ELECTION_DAY")
                runs["C"] = simulate(b, params)[0]
            run, road = simulate(data, params, seed)
            diagnostic = decompose(data, matches, params, run, runs) if mode == "components" else []
            runs["D"] = run
            hashes = {k: signature(v) for k, v in runs.items()}
        write_once(out/f"{mode}-{seed}-{y}.json", dict(params=estimates[y], predictions=hashes,
                   matches=matches, cutoff=data["cutoff"], training=sorted(training)))
        truth = official(y)
        for key, item in runs.items():
            scores.setdefault(key, {})[y] = score(item, truth, road if key == "D" else item.road())
        training[y] = residuals(data, truth, centres, matches)
        if mode == "components":
            prior[y] = original_errors(orig, truth)
            counts[y] = v2.breakthrough_counts(orig, truth)
            for r in diagnostic:
                obs, = [t for t in truth[r["district"]] if t["candidate"] == r["name"]]
                r.update(actual=obs["primary"]/obs["formal"], elected=obs["elected"])
            ledger[y] = diagnostic
        if mode == "main":
            f, e, _ = inputs(y+4)
            by.update(by_tests(y, fit(y+4, training, f, e), f))
    report = dict(totals={k: totals(v) for k, v in scores.items()}, estimates=estimates,
                  scores=scores, matched=ledger)
    if by:
        report["by_digest"] = sha256(json.dumps(list(by.values()), sort_keys=True).encode()).hexdigest()
        write_once(out/"by-predictions.json", report["by_digest"])
        report["by"] = by_scores(by)
    write_once(out/f"{mode}-{seed}.json", report)
    print(report["totals"], report.get("by", {}), flush=True)
    return training


def forward(out):
    training = {}
    for y in YEARS:
        with prediction(y, str(POLL_DAY[y])):
            flows, entry, _ = inputs(y)
            params = fit(y, training, flows, entry)
            data, matches, _ = prepare(y, params, flows)
            avg, _ = poll(data, CFG.seed, 1)
            shift = np.array(avg["mean"])-data["prior"]
            centres = {d: baseline(s["candidates"], data["groups"], shift)
                       for d, s in data["seats"].items()}
        training[y] = residuals(data, official(y), centres, matches)
    with prediction(2027, "2026-12-19"):
        flows, entry, slates = inputs(2027)
        params = fit(2027, training, flows, entry)
        data, _, announced = prepare(2027, params, flows)
        rates = nomination_rates(data["seats"], slates, params.entry_shrinkage)
        variants = {}
        for name, skip in [("all", set()), ("no_green", {"Greens"}), ("no_coalition", {"Nationals", "Liberal"})]:
            q = prepare(2027, params, flows, sources=[s for s in SOURCES if s[0] not in skip])[0]
            for seat in q["seats"].values():
                for j, c in enumerate(seat["candidates"]):
                    c["id"] = str(j)
                    if c["party"] in ("Liberal", "Nationals"):
                        c["party"] = "Coalition"
            variants[name] = q
        require(variants["all"] == variants["no_green"] == variants["no_coalition"], "label leakage")
    # Submit historical recruitment as the primary entry benchmark. Announcements
    # conditional on standing, expansion and universal entry remain separate.
    write_once(out/"pre-nomination.json", dict(cutoff=data["cutoff"], rates=rates,
               last=slates[-1], params=asdict(params), announced=sorted(announced)))
    for mode in ("historical", "announced", "expanded", "full"):
        with prediction(2027, "2026-12-19"):
            entries = recruitment(rates, announced, stream(CFG.seed, "entry"), CFG.draws, mode, slates)
            run, road = simulate(data, params, entries=entries)
            if mode == "announced":
                for skip in ({"Greens"}, {"Nationals", "Liberal"}):
                    alt = prepare(2027, params, flows, sources=[s for s in SOURCES if s[0] not in skip])[0]
                    check, other = simulate(alt, params, entries=entries)
                    require(np.array_equal(run.winners, check.winners) and
                            np.array_equal(run.margins, check.margins) and road == other and
                            all(dict(s, ids=check.seats[d]["ids"]) == check.seats[d]
                                for d, s in run.seats.items()), "announcement effect")
        write_once(out/f"conditional-{mode}.json", dict(digest=signature(run), road=road, seats=run.seats,
                   entry={d: float(v.mean()) for d, v in entries.items()}))
        print("Verified private scenario", mode, flush=True)


def check(out):
    def load(mode, seed):
        return json.loads((out/f"{mode}-{seed}.json").read_bytes())
    runs = [load("main" if i == 0 else "repeat", seed)["totals"]["D"]
            for i, seed in enumerate(SEEDS)]
    comp = load("components", SEEDS[0])["totals"]
    require(comp["D"] == runs[0] and round(comp["pass2"]["brier"], 5) == .17026,
            "paired replay failed")
    for mode in ("historical", "announced", "expanded", "full"):
        require((out/f"conditional-{mode}.json").is_file(), "missing conditional run")
    decision = gates(runs, comp["pass2"])
    print(decision)
    write_once(out/"gates.json", decision)


def main(mode):
    sys.addaudithook(guard)
    if mode == "freeze":
        require(split() == DATES_HASH, "date split")
    obj = manifest()
    key = sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()
    out = LOCAL/key
    print(key, flush=True)
    if mode != "freeze":
        require((out/"manifest.json").is_file(), "freeze before scoring")
    write_once(out/"manifest.json", obj)
    if mode in ("main", "components", "repeat"):
        for seed in (SEEDS[1:] if mode == "repeat" else SEEDS[:1]):
            historical(mode, seed, out)
    elif mode == "future":
        forward(out)
    elif mode == "check":
        check(out)
    else:
        require(mode == "freeze", "unknown action")
    require(manifest() == obj, "source drift")


if __name__ == "__main__":
    main(sys.argv[1])
