"""Private conditional simulations. No upload, publication or forecast printing."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from ..replay import aggregate, normalise, bloc
from .candidates import apply
from .regional import (CFG, OUT, METHODS, SwingCalibration, read, save, require, official,
                       regional_inputs, replay, simulate_fold, snapshot)

# Statewide delta, additional regional contrast, local SFF stress.
CASES = {"central": (0., 0., 0.), "lower": (-.05, 0., 0.),
         "surge": (.05, 0., 0.), "regional": (0., .10, 0.),
         "regional_surge": (.05, .10, 0.), "breakthrough": (0., 0., .15)}


def centre(values, weights):
    return values - (values*weights).sum(axis=-1, keepdims=True)


def targets(data, districts, delta, contrast):
    """Reproduce the statewide primary draws used by the OPV engine."""
    cutoff, day = (date.fromisoformat(data[k]) for k in ("cutoff", "day"))
    require(cutoff < day and day.year == 2027, "wrong projection")
    groups = data["groups"]
    avg = aggregate(data["polls"], cutoff, groups, False)
    drift = CFG.drift_sd_30d*np.sqrt((day-cutoff).days/30)
    state = np.random.default_rng(CFG.seed).normal(
        avg["mean"], np.hypot(avg["sd"], drift), (CFG.draws, len(groups)))
    level = normalise(state)[:, groups.index("One Nation")] + delta
    require(level.min() > 0 and level.max() < 1, "invalid level")
    old = official(2023)
    weights = np.array([old[d][0]["formal"] for d in districts], dtype=float)
    weights /= weights.sum()
    local = {d:r["primary"]/r["formal"] for d, rows in old.items()
             for r in rows if bloc(r["party"]) == "One Nation"}
    median = float(np.median(list(local.values())))
    base = np.array([local.get(d, median) for d in districts])
    region = np.array([any(c["party"] == "Nationals" for c in data["seats"][d]["candidates"])
                       for d in districts], dtype=float)
    noise = np.random.default_rng(CFG.seed+3).normal(0, CFG.seat_sd, (CFG.draws, len(districts)))
    spread = centre(.5*base + contrast*region + noise, weights)
    # Scale extreme deviations together, preserving their weighted mean.
    scale = np.minimum(1., np.minimum(level/np.maximum(1e-12, -spread.min(1)),
                                      (1-level)/np.maximum(1e-12, spread.max(1))))
    shares = level[:, None] + .999999*spread*scale[:, None]
    require(shares.min() >= 0 and shares.max() <= 1 and
            np.max(np.abs((shares*weights).sum(1)-level)) < 1e-10, "statewide mismatch")
    return shares, weights, level


def redistribute(out, index, target, protected=None):
    mask = np.ones(out.shape[1], dtype=bool)
    mask[index] = False
    limit = np.ones(len(out))
    if protected is not None:
        mask[protected] = False
        limit -= out[:, protected]
    require(mask.any() and np.all((0 <= target) & (target <= limit)), "invalid target")
    others = out[:, mask]
    total = others.sum(1)
    others[total == 0] = 1/mask.sum()
    out[:, mask] = others*((limit-target)/np.where(total > 0, total, 1))[:, None]
    out[:, index] = target


class Scenario:
    def __init__(self, model, districts, support, stress):
        self.model, self.stress = model, stress
        self.levels = dict(zip(districts, support.T, strict=True))

    def for_seat(self, d):
        original = self.model.for_seat(d)
        labels = self.model.profiles[d]
        def adjust(rng, support, parties, batch):
            out = original(rng, support, parties, batch)
            i, = [j for j,b in enumerate(parties) if b == "One Nation"]
            target = self.levels[d][batch]
            redistribute(out, i, target)
            if self.stress and any(p.startswith("National Party") for p,_,_ in labels):
                for j,(label,_,_) in enumerate(labels):
                    if label.startswith("Shooters"):
                        redistribute(out, j, np.minimum(out[:, j]+self.stress, 1-target), i)
            require(np.isfinite(out).all() and out.min() >= 0 and
                    np.max(abs(out.sum(1)-1)) < 1e-10, "invalid scenario shares")
            return out
        return adjust


def verify(run):
    road = run.road()
    require(run.winners.shape == run.margins.shape == (CFG.draws, 93)
            and np.isfinite(run.margins).all(), "invalid draws")
    for j,d in enumerate(run.districts):
        s = run.seats[d]
        table = np.asarray(s["winner_runner_counts"])
        require(table.sum() == CFG.draws and not table.trace(), "invalid pairs")
        for i,b in enumerate(run.blocs):
            require(table[np.array(s["blocs"]) == b].sum() == (run.winners[:,j] == i).sum(),
                    "candidate winner mismatch")
    return road


def main():
    prior, counts = replay()
    raw = snapshot(2027)
    digest = save("fold2027.json", raw)
    data, profiles = regional_inputs(2027, raw)
    records = apply(data, read("ballot2023"))
    districts = sorted(data["seats"])
    model = SwingCalibration(2027, prior, counts, profiles)
    hashes = {}
    for name, case in CASES.items():
        share, weights, level = targets(data, districts, *case[:2])
        run = simulate_fold(data, METHODS[0], calibrator=Scenario(model, districts, share, case[2]))
        road = verify(run)
        means = [s["primary"][s["blocs"].index("One Nation")] for s in run.seats.values()]
        require(abs(weights@means - level.mean()) < 1e-10, "scenario not applied")
        path = OUT/f"draws2027-v3-{name}.npz"
        if not path.exists():
            with path.open("xb") as f:
                np.savez_compressed(f, winners=run.winners, margins=run.margins)
        with np.load(path) as check:
            require(np.array_equal(run.winners, check["winners"]) and
                    np.array_equal(run.margins, check["margins"]), "scenario replay mismatch")
        obj = dict(private=True, scenario=name, adjustments=case, baseline_poll=run.average,
                   mean_one_nation_primary=float(level.mean()), training=sorted(prior),
                   districts=districts, blocs=run.blocs, seats=run.seats,
                   archive_sha256=sha256(path.read_bytes()).hexdigest(), **road)
        hashes[name] = save(f"forecast2027-v3-{name}.json", obj)
        print(name, "private archive verified", flush=True)
    code = {str(p.relative_to(Path(__file__).parents[1])): sha256(p.read_bytes()).hexdigest()
            for p in Path(__file__).parents[1].rglob("*.py")}
    manifest = dict(private=True, scenarios=hashes, inputs=digest, announcements=records,
                    historical=sha256((OUT/"calibration-replay-v3.json").read_bytes()).hexdigest(),
                    code=code, seed=CFG.seed, draws=CFG.draws)
    print("Private manifest", save("private-manifest-v3.json", manifest))


if __name__ == "__main__":
    main()
