"""NSW Assembly model. All shares and additive effects are fractions."""
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from zoneinfo import ZoneInfo

import numpy as np

SYDNEY = ZoneInfo("Australia/Sydney")
ELECTION = date(2027, 3, 13)


@dataclass(frozen=True)
class Config:
    draws: int = 50_000
    seed: int = 4713
    half_life: float = 30
    common_sd: float = .012
    pollster_sd: float = .008
    region_sd: float = .015
    seat_sd: float = .025
    drift_sd_30d: float = .01
    mode_precision: dict = field(default_factory=dict)
    house_bias: dict = field(default_factory=dict)
    incumbency: float = 0
    demographic_beta: dict = field(default_factory=dict)
    batch: int = 10_000

    def __post_init__(self):
        if (type(self.draws) != int or self.draws < 50_000 or type(self.batch) != int
                or self.batch < 1 or type(self.seed) != int or not 0 <= self.seed < 2**63
                or not np.isfinite(self.half_life) or self.half_life <= 0):
            raise ValueError("invalid simulation settings")
        for sd in (self.common_sd, self.pollster_sd, self.region_sd, self.seat_sd,
                   self.drift_sd_30d):
            if not np.isfinite(sd) or sd < 0:
                raise ValueError("invalid uncertainty")
        if any(not np.isfinite(x) or x <= 0 for x in self.mode_precision.values()):
            raise ValueError("invalid mode precision")


def instant(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None:
        raise ValueError("offset required")
    return t.astimezone(SYDNEY)


def shares(values):
    a = np.asarray(values, dtype=float)
    if not np.isfinite(a).all() or (a < 0).any() or (a > 1).any() or abs(a.sum()-1) > .010001:
        raise ValueError("unreconciled shares")
    return a / a.sum()


def normalise(a):
    a = np.maximum(a, 0)
    total = a.sum(axis=-1, keepdims=True)
    if not np.isfinite(total).all() or (total <= 0).any():
        raise ValueError("no valid support")
    return a / total


def polling_average(polls, groups, cutoff, cfg, *, simple=False):
    """Resolve latest known review per canonical wave before filtering quality."""
    if (cutoff.tzinfo is None or len(set(groups)) != len(groups)
            or len(groups) < 2 or "Undecided" in groups):
        raise ValueError("invalid cut-off or response groups")
    cutoff = cutoff.astimezone(SYDNEY)
    latest = {}
    for p in polls:
        review = instant(p["reviewed_at"])
        if review.timestamp() > cutoff.timestamp() or instant(p["published_at"]).timestamp() > cutoff.timestamp():
            continue
        key = (p["pollster"], p["wave"])
        rank = (p["revision"], review.timestamp(), p["review_id"])
        if key not in latest or rank > latest[key][0]:
            latest[key] = rank, p

    rows = []
    for key, (_, p) in sorted(latest.items()):
        if (p["tier"] != "VERIFIED" or p["scope"] != "NSW_STATE"
                or p["house"] != "ASSEMBLY" or p.get("district") or p.get("partial")):
            continue
        age = (cutoff.date() - date.fromisoformat(p["field_end"])).days
        primary = dict(p["estimates"].get("primary", {}))
        if age < 0 or not primary or None in primary.values():
            continue
        undecided = primary.pop("Undecided", 0)
        if "Coalition" in groups and {"Liberal", "Nationals"} <= primary.keys():
            if "Coalition" in primary:
                raise ValueError("overlapping Coalition shares")
            primary["Coalition"] = primary.pop("Liberal") + primary.pop("Nationals")
        if set(primary) != set(groups):
            continue
        values = [primary[g] for g in groups]
        shares([*values, undecided])
        x = normalise(np.array(values))
        n = p.get("effective_size")
        if n is None:
            n = p["sample_size"]
        precision = n * (1-undecided) * cfg.mode_precision.get(p["mode"], 1)
        if not np.isfinite(precision) or precision <= 0:
            raise ValueError("invalid precision")
        bias = cfg.house_bias.get(p["pollster"], {})
        if not simple:
            x = normalise(x - [bias.get(g, 0) for g in groups])
        cluster = p.get("overlap_group") or key
        rows.append((p["review_id"], key[0], cluster, age, precision, x))
    if not rows:
        raise ValueError("no eligible statewide primary polls")

    ids, firms, clusters, ages, precision, x = map(list, zip(*rows))
    if len(set(map(str, ids))) != len(ids):
        raise ValueError("reused review ID")
    newest = min(ages)
    overlap = Counter(clusters)
    w = np.ones(len(rows)) if simple else np.array([
        n * 2 ** (-(age-newest)/cfg.half_life) / overlap[c]
        for n, age, c in zip(precision, ages, clusters)
    ])
    w /= w.sum()
    mean = w @ np.asarray(x)
    # Treat sampling error within overlapping panels as fully correlated.
    def concentration(keys, scales):
        totals = Counter()
        for k, s in zip(keys, scales):
            totals[k] += s
        return sum(v*v for v in totals.values())

    var = mean*(1-mean)*concentration(clusters, w/np.sqrt(precision))
    var += cfg.common_sd**2 + cfg.pollster_sd**2 * concentration(firms, w)
    return {"kind": "POLLING_AVERAGE", "groups": groups, "mean": mean.tolist(),
            "sd": np.sqrt(var).tolist(), "weights": dict(zip(map(str, ids), w.tolist()))}
