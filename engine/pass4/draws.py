"""Joint draws plus a positive conditional estimator for marginal winners."""
from datetime import date
from hashlib import sha256

import numpy as np

from model import normalise, shares
from model.counts import require
from model.replay import aggregate, CFG
from model.simulation import BLOC, Draws, opv
from .fit import challenger


def stream(seed, *keys):
    code = sha256(repr((seed, keys)).encode()).digest()
    return np.random.default_rng(int.from_bytes(code[:16], "little"))


def survival(x):
    """Stable survival of t(4)/sqrt(2), including the extreme right tail."""
    a = np.abs(x)
    r = np.hypot(a, np.sqrt(2))
    u = 2/r/(r+a)
    q = u*u*(3-u)/4
    return np.where(x < 0, 1-q, q)


def quantile(p):
    """Invert F(x) with the central real root of the cubic in x/hypot(x,sqrt(2))."""
    u = np.minimum(p, 1-p)
    theta = 2*np.arcsin(np.sqrt(u))/3
    h = 2*np.sin(theta/2)**2 + np.sqrt(3)*np.sin(theta)
    z = (1-h)*np.sqrt(2/(h*(2-h)))
    return np.where(p < .5, -z, z)


def positive(x):
    weights = np.maximum(x, 0.)
    empty = weights.sum(axis=1) == 0
    if empty.any():
        weights[empty] = np.eye(x.shape[1])[x[empty].argmax(axis=1)]
    return weights


def integrate(raw, centre, scales, winner, flows, exhaust, rng):
    """Integrate one independent local shock per draw, cycling over the ballot.

    Above the majority threshold i must win. Below it OPV may be non-monotone.
    Reuse ordinary draws below the threshold and resample only the other rows
    from the truncated law. Ordinary draws remain intact for joint summaries.
    """
    n, k = raw.shape
    require(n >= k, "too few draws for rotation")
    rows = np.arange(n)
    idx = rows % k
    others = np.maximum(raw, 0.)
    others[rows, idx] = 0.
    threshold = others.sum(axis=1)
    x = (threshold-centre[rows, idx])/scales[idx]
    p = survival(x)
    mask = raw[rows, idx] > threshold
    residual = winner.copy()
    if mask.any():
        z = raw[mask].copy()
        which = idx[mask]
        jj = np.arange(len(z))
        u = survival(-x[mask])*(1-rng.random(len(z)))
        z[jj, which] = centre[mask, which]+scales[which]*quantile(u)
        residual[mask] = opv(normalise(positive(z)), flows, exhaust)[0]
    return np.bincount(idx, p, minlength=k)+np.bincount(residual, 1-p, minlength=k)


def poll(data, seed, n, neutral=False):
    day, cutoff = [date.fromisoformat(data[k]) for k in ("day", "cutoff")]
    require(day > cutoff and data["baseline"] < day.year+1, "invalid cutoff")
    prior = shares(data["prior"])
    groups = data["groups"]
    avg = (dict(mean=prior.tolist(), sd=[CFG.common_sd]*len(groups), groups=groups)
           if neutral else aggregate(data["polls"], cutoff, groups, False))
    drift = CFG.drift_sd_30d*np.sqrt((day-cutoff).days/30)
    state = np.random.default_rng(seed).normal(avg["mean"], np.hypot(avg["sd"], drift),
                                               (n, len(groups)))
    return avg, normalise(state)-prior


def baseline(cs, groups, swing):
    idx = np.array([groups.index(c["group"]) for c in cs])
    base = shares([c["primary"] for c in cs])
    portion = np.zeros(len(cs))
    for code in set(idx):
        mask = idx == code
        total = base[mask].sum()
        portion[mask] = base[mask]/total if total else 1/mask.sum()
    return normalise(base + swing[..., idx]*portion)


def regional_key(c):
    b = BLOC.get(c["party"], c["party"])
    return c["label"] if b == "Others" else b


def district(d, seat, swing, groups, params, seed, entry=None):
    cs = seat["candidates"]
    n, k = len(swing), len(cs)
    parties = [BLOC.get(c["party"], c["party"]) for c in cs]
    require(k >= 2 and len({c["id"] for c in cs}) == k, "invalid field")
    centre = baseline(cs, groups, swing)
    rho = params.regional_correlation
    sd = np.array([params.local_scale*(params.challenger_scale if challenger(b) else 1.)
                   for b in parties])
    if rho:
        shared = {key: stream(seed, seat["region"], key).standard_t(4, n)/np.sqrt(2)
                  for key in {regional_key(c) for c in cs}}
        for i, c in enumerate(cs):
            centre[:, i] += sd[i]*np.sqrt(rho)*shared[regional_key(c)]
    scales = sd*np.sqrt(1-rho)
    raw = centre + scales*np.column_stack([
        stream(seed, "local", d, i).standard_t(4, n) for i in range(k)])/np.sqrt(2)
    flows, exhaust = np.array(seat["flows"]), np.array(seat["exhaustion"])
    win, second = np.empty(n, int), np.empty(n, int)
    margins, lost = np.empty(n), np.empty(n)
    mass, native = np.zeros(k), np.zeros(k)
    fields = [(np.ones(n, bool), np.arange(k))]
    if entry is not None:
        on = parties.index("One Nation")
        require(entry.shape == (n,) and entry.dtype == bool, "bad nomination mask")
        fields = [(entry, np.arange(k)), (~entry, np.delete(np.arange(k), on))]
    for mask, cols in fields:
        if not mask.any():
            continue
        require(len(cols) >= 2, "insufficient candidates")
        # Missing entrants are excluded from eligibility, transfers and tails.
        subset = np.ix_(mask, cols)
        votes = normalise(positive(raw[subset]))
        f, e = flows[np.ix_(cols, cols)], exhaust[cols]
        w, r, margins[mask], lost[mask] = opv(votes, f, e)
        win[mask], second[mask] = cols[w], cols[r]
        mass[cols] += votes.sum(axis=0)
        native[cols] += integrate(raw[subset], centre[subset], scales[cols], w, f, e,
                                  stream(seed, "tail", d, len(cols)))
    counts = np.bincount(k*win+second, minlength=k*k).reshape(k, k)
    eligible = np.ones(k, bool)
    if entry is not None and not entry.any():
        eligible[on] = False
    require(np.all(native[eligible] > 0) and np.all(native[~eligible] == 0)
            and np.isclose(native.sum(), n) and np.isclose(mass.sum(), n)
            and np.isfinite(margins).all() and counts.sum() == n, "invalid simulation")
    return dict(ids=[c["id"] for c in cs], blocs=parties, primary=(mass/n).tolist(),
                win=(native/n).tolist(), winner_runner_counts=counts.tolist(),
                exhaustion=float(lost.mean())), win, margins


def simulate(data, params, seed=CFG.seed, n=CFG.draws, entries=None):
    avg, swing = poll(data, seed, n)
    seats = data["seats"]
    ds = sorted(seats)
    require(len(ds) == 93, "seat count")
    blocs = sorted({BLOC.get(c["party"], c["party"]) for s in seats.values()
                    for c in s["candidates"]})
    results = {}
    winners = np.full((n, len(ds)), -1, dtype=np.int16)
    margins = np.empty_like(winners, float)
    for j, d in enumerate(ds):
        record, idx, margins[:, j] = district(d, seats[d], swing, data["groups"], params,
                                              seed, entries[d] if entries else None)
        results[d] = record
        winners[:, j] = np.array([blocs.index(b) for b in record["blocs"]])[idx]
    run = Draws("PASS4", avg, ds, blocs, winners, margins, results)
    road = run.road()
    require(np.isclose(sum(road["probabilities"].values()), 1.), "government probabilities")
    return run, road
