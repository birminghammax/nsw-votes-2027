"""Private frozen and five-return controls for the ballot comparison."""
import ast
from copy import deepcopy
from pathlib import Path
import sys

import numpy as np

import pass4b
from model.counts import ROOT, require
from model.replay import CFG, official
from model.simulation import BLOC
from model.third.candidates import SOURCES
from pass4 import draws, review
from pass4.fit import inputs, recruitment
from readiness.lock import verify, frozen, digest, FREEZE

PROTOCOL = "05a65b178652aafa44080623be2c60f8cc599a4d57b7ecabf0c85d31c10b02fb"
C = ROOT / "pass4c"
PIN = "5b9dfebebd6f0ba43f29bcf8a9bb0af0e63db8d0da5197437684fa6a6178609b"
MODES = frozen.SCENARIOS
BLOCS = ["Labor", "Coalition", "Greens", "One Nation", "Independents", "Others"]
N, SEED = CFG.draws, CFG.seed
OUT = ROOT / "decision"


def checked(path, sha):
    require(review.digest(path) == sha, str(path))
    return frozen.load(path)


def manifest():
    hashes = verify()
    require(review.digest(Path("docs/ballot-protocol.md")) == PROTOCOL, "protocol")
    files = checked(C / "manifest.json", PIN)
    protocol = checked(C / "protocol.json", files["protocol"])
    require(review.digest(C / "run.py") == protocol["script"], "candidate sources")
    for mode in MODES:
        checked(C / (mode+".json"), files["files"][mode])
    paths = [Path("engine") / p for p in ("availability.py", "readiness/experiment.py",
             "readiness/lock.py", "ballot/controls.py", "ballot/experiment.py")]
    return dict(protocol=PROTOCOL, freeze=FREEZE, parents=hashes, five=PIN,
                scripts={str(p): review.digest(p) for p in paths}, seed=SEED, draws=N,
                cutoff=protocol["cutoff"], identities=protocol["verified"])


def numeric(data):
    # Strip only display identities. Regional streams use the Coalition bloc.
    x = deepcopy(data)
    for seat in x["seats"].values():
        for c in seat["candidates"]:
            c.pop("id")
            c["party"] = BLOC.get(c["party"], c["party"])
    return x


def prepare():
    sys.addaudithook(review.guard)
    meta = manifest()
    prior = frozen.load(frozen.OUT / "pre-nomination.json")
    params = pass4b.Parameters(**prior["params"])
    sources = next(ast.literal_eval(n.value) for n in ast.walk(ast.parse((C/"run.py").read_bytes()))
                   if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "sources")
    extra = [("Independents", sources[d], {d: name}) for d, name in meta["identities"].items()]
    cases = {}
    with review.prediction(2027, "2026-12-19"):
        slates = inputs(2027)[2]
        for label, additions in [("4b", []), ("five", extra)]:
            for skip in [set(), {"Greens"}, {"Liberal", "Nationals"}]:
                src = [s for s in SOURCES if s[0] not in skip] + additions
                data, _, announced = pass4b.prepare(2027, params, src)
                require(pass4b.entry_snapshot(data, params, slates, announced) == prior, "slate")
                if not skip:
                    cases[label] = data
                else:
                    require(data != cases[label] and numeric(data) == numeric(cases[label]),
                            "announcement changed numerical inputs")
                    if "Liberal" in skip:
                        def coalition(field):
                            return [c["party"] for c in field["seats"]["Port Stephens"]["candidates"]
                                    if c["group"] == "Coalition"]
                        require(coalition(data) == ["Liberal"] and coalition(cases[label]) ==
                                ["Nationals"], "Coalition relabelling")
        old = official(2023)
    a, b = cases.values()
    ds = sorted(a["seats"])
    require(len(ds) == 93 and ds == sorted(b["seats"]) and
            dict(a, seats=None) == dict(b, seats=None), "field dimensions")
    for d in ds:
        x, y = a["seats"][d], b["seats"][d]
        require(dict(x, candidates=None) == dict(y, candidates=None), d)
        name = meta["identities"].get(d)
        require((x != y) == bool(name), d)
        for u, v in zip(x["candidates"], y["candidates"], strict=True):
            require(all(u[k] == v[k] for k in ("group", "party", "label")), d)
            if u["id"] != v["id"] or u["identity"] != v["identity"]:
                win = next(t for t in old[d] if t["elected"])
                require(v["id"] == name and v["identity"] == win["candidate"].casefold(), d)
        if name:
            require(sum(c["id"] == name for c in y["candidates"]) == 1, d)
    weights = np.array([old[d][0]["formal"] for d in ds], float)
    weights /= weights.sum()
    masks = {m: recruitment(prior["rates"], prior["announced"], draws.stream(SEED, "entry"),
                            N, m, slates) for m in MODES}
    return meta, cases, ds, weights, masks, params


def controls(cases, masks, params):
    wins, signatures = {}, {}
    for mode in MODES:
        ref = frozen.load(frozen.OUT / f"conditional-{mode}.json")
        five = frozen.load(C / (mode+".json"))["verified"]
        require(ref["entry"] == {d: float(v.mean()) for d, v in masks[mode].items()}, "entry")
        for field, data in cases.items():
            with review.prediction(2027, "2026-12-19"):
                run, road = draws.simulate(data, params, entries=masks[mode])
            expected, key = (ref, "digest") if field == "4b" else (five, "signature")
            sig = review.signature(run)
            require(sig == expected[key] and road == expected["road"], field + mode)
            wins[field, mode] = np.array([BLOCS.index(p) for p in run.blocs], np.int8)[run.winners]
            signatures[field + "/" + mode] = sig
            print("Verified", field, mode, flush=True)
    return wins, signatures
