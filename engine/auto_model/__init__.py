"""Replay the two Path A fields with a changed verified polling cohort.

Pass the cohort in model.replay order and units, already deduplicated, revised
and selected as of the Sydney cutoff. Only the first return value of forecast()
is a public document. Archive the receipt and input cohort privately.
"""
from dataclasses import asdict
from datetime import date
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import platform

import numpy as np

import path_a
from ballot import experiment as exp
from ballot.controls import BLOCS, N, SEED, MODES
from model import ELECTION, normalise, shares
from model.counts import require
from model.replay import CFG, GROUPS, aggregate
from pass4 import draws
from pass4.fit import recruitment
from pass4b import Parameters

INPUTS = "ef26b9a2ccce8b79e80cbf50ea504a3aed47a48b14e2981bbfbfd93152cdfeab"
BENCHMARK = "df8e1ff4fd6ea194f9a5481b1300f9fcfe05ba0283906fdbfa0004f0d87a7413"
BASE_DATE = "2026-12-18"


def _digest(obj):
    return sha256(path_a.encode(obj)).hexdigest()


def benchmark(path: Path):
    """Read the original public bytes independently of the forecast inputs."""
    raw = Path(path).read_bytes()
    require(sha256(raw).hexdigest() == BENCHMARK, "changed Path A benchmark")
    return json.loads(raw)


def _inputs(path):
    # Bounded, data-only format. Verify before parsing. Never unpickle a runner input.
    with gzip.open(path, "rb") as file:
        raw = file.read(512_001)
    require(sha256(raw).hexdigest() == INPUTS, "changed Path A model inputs")
    bundle = json.loads(raw)
    fields = bundle["fields"]
    require(tuple(fields) == path_a.FIELDS and SEED == 4713 and N == 50_000, "model version")
    for data in fields.values():
        require(data["config"] == asdict(CFG) and data["groups"] == GROUPS
                and data["day"] == str(ELECTION) and data["cutoff"] == BASE_DATE,
                "changed model configuration")
    return bundle


def polling_average(rows, cutoff: str):
    """Apply the original 120-day window and 30-day report-date half-life."""
    day = date.fromisoformat(cutoff)
    require(str(day) == cutoff and BASE_DATE <= cutoff <= str(ELECTION), "invalid cutoff")
    require(isinstance(rows, list) and rows, "empty poll cohort")
    keys = set()
    for row in rows:
        require(isinstance(row, (list, tuple)) and len(row) == 8, "invalid poll row")
        stamp, firm, a, c, g, pair, sample, on = row
        release = date.fromisoformat(stamp)
        require(str(release) == stamp and 0 <= (day - release).days <= 120, "poll outside window")
        require(isinstance(firm, str) and firm.strip(), "missing pollster")
        key = (stamp, firm.strip().casefold())
        require(key not in keys, "duplicate poll")
        keys.add(key)
        require(all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 100
                    for v in [a, c, g, on] + ([] if pair is None else [pair]))
                and 1 < a + c + g + on <= 100, "invalid percentage points")
        require(sample is None or type(sample) is int and sample > 0, "invalid sample")
    return aggregate(rows, day, GROUPS, False)


def _statewide(data, average):
    prior = shares(data["prior"])
    if data["cutoff"] == data["day"]:
        # draws.poll requires a strictly future election. On the day itself the
        # election-day formula has zero remaining drift and unchanged uncertainty.
        state = np.random.default_rng(SEED).normal(average["mean"], average["sd"], (N, len(GROUPS)))
        swing = normalise(state) - prior
    else:
        avg, swing = draws.poll(data, SEED, N)
        require(avg == average, "polling average changed")
    return swing, swing + prior


def _controls(data, params, ds, swing, masks):
    """Independent Pass 4b counts before reconciliation.

    Standing and absent results share the same draw keys. Compute each once per
    district, then select the relevant winner on each of the four masks.
    """
    result = {m: np.empty((N, len(ds)), np.int8) for m in MODES}
    for j, d in enumerate(ds):
        wins = []
        for entry in (None, np.zeros(N, dtype=bool)):
            record, winner, _ = draws.district(
                d, data["seats"][d], swing, GROUPS, params, SEED, entry)
            wins.append(np.array([BLOCS.index(b) for b in record["blocs"]], np.int8)[winner])
        for m in MODES:
            result[m][:, j] = np.where(masks[m][d], *wins)
    return result


def _code():
    root = Path(__file__).resolve().parents[1]
    files = ("auto_model/__init__.py", "availability.py", "ballot/controls.py",
             "ballot/experiment.py", "path_a.py", "model/__init__.py", "model/replay.py",
             "model/simulation.py", "pass4/fit.py", "pass4/draws.py", "readiness/experiment.py")
    return _digest({p: (root / p).read_text(encoding="utf-8") for p in files})


def forecast(bundle: Path, rows: list, cutoff: str):
    """Return a new immutable study and private receipt. No disk writes or network."""
    average = polling_average(rows, cutoff)
    src = _inputs(bundle)
    fields = src["fields"]
    data = fields["4b"]
    ds = sorted(data["seats"])
    weights = np.array(src["weights"])
    records = path_a.districts(data, ds)
    require(len(ds) == 93 and records == path_a.districts(fields["five"], ds), "districts")
    present = np.array([r["present"] for r in records])
    params = Parameters(**src["params"])
    masks = {m: recruitment(src["rates"], src["announced"], draws.stream(SEED, "entry"),
                            N, m, src["slates"]) for m in MODES}
    for case in fields.values():
        case.update(cutoff=cutoff, polls=rows)
    swing, target = _statewide(data, average)
    intended = float(target[:, GROUPS.index("One Nation")].mean())
    entries = {m: np.array([masks[m][d] for d in ds]) for m in MODES}
    scenarios = {m: dict(contests=float(entry.sum(0).mean()),
                         capacity=float((weights @ entry).mean())) for m, entry in entries.items()}
    settings, indices, matrices, aligned = {}, {}, [], []
    errors, base = {}, {}
    for field, case in fields.items():
        controls = _controls(case, params, ds, swing, masks)
        raw, votes, added, fallback, errors[field] = exp.count_field(
            case, params, ds, weights, swing, target, masks)
        for i, mode in enumerate(MODES):
            item = scenarios[mode]
            states, item[field] = exp.summarise(
                raw[:, i], votes, added[:, i], fallback[:, i], ds, i, controls[mode],
                item["capacity"], intended)
            if field == "4b":
                base[mode] = states
            else:
                item["returns"] = {r: exp.paired(base[mode][r], states[r], ds)
                                   for r in path_a.RULES}
            for rule in path_a.RULES:
                row = item[field][rule]
                key = row["signature"]
                matrix = path_a.aggregate(states[rule], row, entries[mode], present)
                if key not in indices:
                    indices[key] = len(matrices)
                    matrices.append(matrix)
                    aligned.append((states[rule][0], states[rule][2]))
                index = indices[key]
                require(matrices[index] == matrix, "inconsistent repeated winners")
                settings[f"{mode}-{field}-{rule}"] = path_a.setting(
                    index, mode, rule, item, row, intended)
    require(len(settings) == 72 and len(matrices) == 56, "configuration mapping")
    pairs = [path_a.changes(aligned[i], aligned[j]) for j in range(len(aligned)) for i in range(j)]
    path_a.validate_pairs(dict(scenarios=scenarios), ds, settings, pairs)
    study = dict(schema=1, cutoff=cutoff, draws=N, seed=SEED, geometry=path_a.GEO,
                 blocs=BLOCS, districts=records, settings=settings, matrices=matrices, pairs=pairs)
    # A second release or correction on the same Sydney day gets its own URL.
    evidence = _digest(rows)
    suffix = _digest([study, evidence])[:16]
    study["version"] = cutoff.replace("-", "") + "-" + suffix
    if cutoff == BASE_DATE and _digest(dict(study, version=path_a.VERSION)) == BENCHMARK:
        study["version"] = path_a.VERSION
    receipt = dict(model="Path A", inputs=INPUTS, source=_code(), evidence=evidence,
                   python=platform.python_version(), numpy=np.__version__, cutoff=cutoff,
                   version=study["version"], average=average, reconciliation=errors,
                   seed=SEED, draws=N, aggregate=_digest(study))
    return study, receipt
