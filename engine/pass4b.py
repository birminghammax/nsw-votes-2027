"""Offline Stage C candidate. Keep the original Pass 4 package immutable."""
from dataclasses import asdict, dataclass
from datetime import date
from hashlib import sha256
import json

from model.counts import require
from model.replay import official
from model.third.candidates import SOURCES
from pass4 import fields
from pass4.fit import fit, inputs, nomination_rates, recruitment
from pass4.draws import simulate, stream
from model.replay import CFG


@dataclass(frozen=True, slots=True)
class Parameters:
    continuity_weight: float
    local_scale: float
    regional_correlation: float
    challenger_scale: float
    entry_shrinkage: float | None

    # Legacy by-election and nomination adapters query this flag. Never fitted.
    opv_shrinkage = None


def calibrate(year, training):
    """Call the locked earlier-only estimators with no regional OPV evidence."""
    _, entry, slates = inputs(year)
    estimates = asdict(fit(year, training, {}, entry))
    require(estimates.pop("opv_shrinkage") is None, "regional OPV must be disabled")
    return Parameters(**estimates), slates


def prepare(year, params, sources=SOURCES):
    return fields.prepare(year, params, {}, stage="C", sources=sources)


def entry_snapshot(data, params, slates, announced):
    rates = nomination_rates(data["seats"], slates, params.entry_shrinkage)
    return dict(cutoff=data["cutoff"], rates=rates, last=slates[-1],
                params=asdict(params), announced=sorted(announced))


def simulate_slate(data, params, slates, snapshot, mode):
    entries = recruitment(snapshot["rates"], snapshot["announced"], stream(CFG.seed, "entry"),
                          CFG.draws, mode, slates)
    run, road = simulate(data, params, entries=entries)
    return run, road, {d: float(v.mean()) for d, v in entries.items()}


def nominated_field(root, ballot, released: date, cutoff: date, entry_digest):
    """Require the very ballot scored against the sealed pre-nomination benchmark."""
    raw = (root/"pre-nomination.json").read_bytes()
    require(sha256(raw).hexdigest() == entry_digest, "changed entry freeze")
    prior = json.loads(raw)
    score = json.loads((root/"nomination-score.json").read_bytes())
    field_hash = sha256(json.dumps(ballot, sort_keys=True).encode()).hexdigest()
    require(score["field_hash"] == field_hash and score["released"] == str(released)
            and date.fromisoformat(prior["cutoff"]) < released, "score official ballot first")
    params = Parameters(**prior["params"])
    data, _, _ = prepare(2027, params)
    return fields.official_field(data, ballot, released, cutoff, official(2023), params, {}), params
