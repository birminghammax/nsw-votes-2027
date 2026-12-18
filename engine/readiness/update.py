"""Private, synthetic, pre-nomination 4b adapter. No publishing imports."""
from datetime import date
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np

from model import normalise, shares
from model.counts import require
from model.replay import CFG, POLL_DAY, aggregate
from model.simulation import Draws
from pass4 import draws, review
from pass4.fit import inputs, recruitment
import pass4b

from . import intake
from .lock import FREEZE, digest, frozen, verify

MODEL = "private-4b-v1"
PRODUCTS = ("POLLING_AVERAGE", "NOWCAST", "ELECTION_DAY")
START, END = date(2026, 12, 18), date(2027, 2, 25)
PINS = Path("engine/readiness/update-sources.json")


def check_sources():
    pins = frozen.load(PINS)
    for path, expected in pins.items():
        # Existing scraper files have mixed working-tree line endings. Only this
        # additional adapter inventory canonicalises CRLF. Pass 4b stays byte-exact.
        actual = sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        require(actual == expected, "private adapter source drift " + path)
    verified = verify()
    archive = frozen.load(frozen.OUT / "inputs.json")
    allowed = set(pins) | set(archive["base"]["inputs"]) | set(archive["extra"])
    for name, module in list(sys.modules.items()):
        if name in {"pipeline.schedule", "readiness.intake", "readiness.update", "readiness.lock",
                    "nsw_votes.official", "nsw_votes.ingest", "nsw_votes.polls", "nsw_votes.storage",
                    "scrapers.base", "scrapers.http", "scrapers.firms", "scrapers.media"} or (
                name.split(".")[0] in {"model", "pass4", "pass4b", "verify_pass4b", "audit_pass4"}):
            source = Path(module.__file__).resolve().relative_to(Path.cwd()).as_posix()
            require(source in allowed, "unexpected loaded module " + source)
    return dict(freeze=FREEZE, inputs=verified["inputs.json"],
                slate=verified["pre-nomination.json"], adapter=digest(pins))


def field():
    prior = frozen.load(frozen.OUT / "pre-nomination.json")
    params = pass4b.Parameters(**prior["params"])
    with review.prediction(2027, "2026-12-19"):
        data, _, announced = pass4b.prepare(2027, params)
        _, _, slates = inputs(2027)
        require(pass4b.entry_snapshot(data, params, slates, announced) == prior, "wrong field")
        masks = recruitment(prior["rates"], prior["announced"], draws.stream(CFG.seed, "entry"),
                            CFG.draws, "historical", slates)
    expected = frozen.load(frozen.OUT / "conditional-historical.json")
    require({d: float(v.mean()) for d, v in masks.items()} == expected["entry"], "entry drift")
    return data, params, masks


def nowcast(data, params, masks, average):
    """Only the horizon differs from draws.simulate. Keep matched streams and masks."""
    n, ds = CFG.draws, sorted(data["seats"])
    state = np.random.default_rng(CFG.seed).normal(average["mean"], average["sd"],
                                                  (n, len(data["groups"])))
    swing = normalise(state) - shares(data["prior"])
    blocs = sorted({draws.BLOC.get(c["party"], c["party"]) for s in data["seats"].values()
                    for c in s["candidates"]})
    run = Draws("NOWCAST", average, ds, blocs, np.full((n, 93), -1, np.int16),
                np.empty((n, 93)), {})
    for j, d in enumerate(ds):
        seat, win, run.margins[:, j] = draws.district(
            d, data["seats"][d], swing, data["groups"], params, CFG.seed, masks[d])
        run.seats[d] = seat
        run.winners[:, j] = np.array([blocs.index(b) for b in seat["blocs"]])[win]
    return run, run.road()


def forecast(rows, cutoff, *, model=MODEL, products=PRODUCTS, expected=None):
    require(model == MODEL and products == PRODUCTS, "unsupported model or product set")
    require(cutoff.utcoffset() is not None, "timezone required")
    local = cutoff.astimezone(intake.SYDNEY)
    day = local.date()
    require(START <= day < END, "outside private pre-nomination vintage")
    require(rows and all(firm == intake.FIRM and 0 <= (day-date.fromisoformat(stamp)).days <= 120
                         and pair is None and sample is None and on is not None
                         for stamp, firm, a, c, g, pair, sample, on in rows), "invalid mock cohort")
    sources = check_sources()
    data, params, masks = field()
    data.update(cutoff=str(day), polls=rows)
    manifest = dict(model=model, synthetic=True, entry="historical", hashes=sources,
                    data=digest(data), rows=digest(rows), as_of=local.isoformat(),
                    field_vintage=str(START), seed=CFG.seed, draws=CFG.draws,
                    python=sys.version, numpy=np.__version__, config=data["config"])
    if expected is not None:
        require(expected == manifest, "replay manifest mismatch")
    average = aggregate(rows, day, data["groups"], False)
    result = {"manifest": manifest, PRODUCTS[0]: average}
    for name in products[1:]:
        if name == "NOWCAST":
            run, road = nowcast(data, params, masks, average)
            horizon = 0
        elif name == "ELECTION_DAY":
            run, road = draws.simulate(data, params, entries=masks)
            horizon = (POLL_DAY[2027] - day).days
        else:
            raise ValueError("unsupported forecast")
        require(run.average == average and sum(road["counts"].values()) == CFG.draws and
                all(abs(sum(s["win"]) - 1) < 1e-10 for s in run.seats.values()), "product drift")
        result[name] = dict(signature=review.signature(run), horizon=horizon, road=road,
                            drift_sd=float(CFG.drift_sd_30d*np.sqrt(horizon/30)), seats=run.seats,
                            districts=run.districts, blocs=run.blocs)
    require(sources == check_sources() and digest(data) == manifest["data"], "mid-update drift")
    return result


def control():
    check_sources()
    data, params, masks = field()
    run, road = draws.simulate(data, params, entries=masks)
    original = frozen.load(frozen.OUT / "conditional-historical.json")
    require(review.signature(run) == original["digest"] and road == original["road"],
            "simulator does not reproduce the original historical-entry forecast")


def validate(folder):
    batches = intake.snapshots(folder)
    require(batches, "no private snapshots")
    for rows, cutoff, saved in batches:
        recalculated = forecast(rows, cutoff, expected=saved["manifest"])
        require(recalculated == saved, "replay mismatch")
        print("Replayed", cutoff.isoformat(), len(rows), "waves", digest(saved), flush=True)
    return batches


def demonstrate(folder):
    control()
    checks = intake.rehearse(folder, forecast)
    print(checks, flush=True)
    batches = validate(folder)
    for name in PRODUCTS[1:]:
        require(len({p[name]["signature"] for _, _, p in batches}) == 3, "unchanged simulation")
    # Hold time, model, masks, seeds and uncertainty horizon fixed across the correction.
    before, after = batches[-2:]
    require(before[0][0] == after[0][0] and before[0][1][:2] == after[0][1][:2], "wave mismatch")
    counterfactual = forecast(before[0], after[1])
    for name in PRODUCTS:
        x, y = counterfactual[name], after[2][name]
        if name == PRODUCTS[0]:
            a, b = x["mean"][x["groups"].index("Labor")], y["mean"][y["groups"].index("Labor")]
        else:
            a, b = [v["road"]["seat_distribution"]["Labor"]["mean"] for v in (x, y)]
        require(a != b, "wave did not affect model")
        print("Synthetic fixed-date Labor comparison", name, a, b, flush=True)
    return checks
