"""Paired pre-nomination accounting, conditional on an all-party prompt."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from availability import balance, split_candidates
from model import normalise, shares
from model.calibration import YEARS
from model.counts import require
from model.replay import CFG, POLL_DAY, official
from model.simulation import opv
from model.third.candidates import SOURCES
from pass4 import review
from pass4.draws import poll, positive, stream
from pass4.evidence import write_once
from pass4.fit import recruitment
import pass4b

from .experiment import ON, change, dispersion, fold, geography, learn, raw_votes
from .lock import begin, digest, frozen, verify

BLOCS = ["Labor", "Coalition", "Greens", ON, "Independents", "Others"]
CHOICES = ["unbalanced", "proportional", "Labor", "Coalition"]
N = CFG.draws


def prepare(training, errors, skip):
    params, slates = pass4b.calibrate(2027, training)
    data, _, announced = pass4b.prepare(2027, params, [s for s in SOURCES if s[0] not in skip])
    snapshot = pass4b.entry_snapshot(data, params, slates, announced)
    previous = official(2023)
    profiles = geography(data, previous)
    for d, seat in data["seats"].items():
        data["seats"][d] = change(seat, profiles[d])
    weights = shares(np.array([previous[d][0]["formal"] for d in sorted(profiles)]) /
                     sum(rows[0]["formal"] for rows in previous.values()))
    masks = {m: recruitment(snapshot["rates"], snapshot["announced"], stream(CFG.seed, "entry"),
                            N, m, slates) for m in frozen.SCENARIOS}
    return data, params, dispersion(errors), snapshot, weights, masks


def remove(full, index, codes, recipient=None):
    x = np.delete(full, index, axis=1)
    if recipient is None:
        return normalise(x)
    take = np.delete(codes, index) == recipient
    require(take.any(), "missing alternative")
    pool = x[:, take].copy()
    pool[pool.sum(axis=1) == 0] = 1
    x[:, take] += full[:, index, None] * normalise(pool)
    require(np.max(abs(x.sum(axis=1)-1)) < 1e-12, "displaced share")
    return x


def outcome(counts):
    major = counts[:, :4] >= 47
    require((counts.sum(axis=1) == 93).all() and (major.sum(axis=1) <= 1).all(), "seat totals")
    return np.where(major.any(axis=1), major.argmax(axis=1), 4)


def summarise(votes, counts, ref, target):
    require(np.max(abs(votes.sum(axis=1)-1)) < 1e-12, "realised votes")
    results = outcome(counts)
    hist = np.bincount(results, minlength=5)
    return dict(primary=votes.mean(axis=0).tolist(), seats=counts.mean(axis=0).tolist(),
                majority=dict(zip(BLOCS[:4] + ["Hung"], (hist/N).tolist())),
                changed=int((outcome(ref) != results).sum()),
                lost=float((target - votes[:, 3]).mean()),
                digest=sha256(votes.tobytes() + counts.tobytes()).hexdigest())


def compare(data, params, sd, weights, masks):
    avg, swing = poll(data, CFG.seed, N)
    groups = data["groups"]
    target = swing + shares(data["prior"])
    on = groups.index(ON)
    ds = sorted(data["seats"])
    margins = np.zeros((N, len(ds), len(groups)))
    records = []
    for j, d in enumerate(ds):
        seat = data["seats"][d]
        raw, _, _, parties = raw_votes(d, seat, swing, groups, params, CFG.seed, sd)
        codes = np.array([groups.index(c["group"]) for c in seat["candidates"]])
        ids = np.array([BLOCS.index(p) for p in parties])
        v = normalise(positive(raw))
        for i, code in enumerate(codes):
            margins[:, j, code] += v[:, i]
        records.append((v, codes, ids, parties.index(ON)))
    for k in range(0, N, 1000):
        batch = slice(k, k+1000)
        margins[batch] = balance(margins[batch], weights, target[batch])
    error = float(np.max(abs(np.einsum("d,ndg->ng", weights, margins) - target)))
    require(error <= 1e-10, "universal reconciliation")
    shape = (N, len(BLOCS))
    batches = {m: {c: (np.zeros(shape), np.zeros(shape, dtype=np.int16))
                   for c in CHOICES} for m in masks}
    paths = sha256()
    for j, (v, codes, ids, i) in enumerate(records):
        d = ds[j]
        seat = data["seats"][d]
        flows, exhaustion = np.array(seat["flows"]), np.array(seat["exhaustion"])
        full = split_candidates(v, codes, margins[:, j])

        def count(votes, cols):
            w, r, margin, lost = opv(votes, flows[np.ix_(cols, cols)], exhaustion[cols])
            for values in (w, r, margin, lost, votes):
                paths.update(values.tobytes())
            return votes @ np.eye(len(BLOCS))[ids[cols]], ids[cols[w]]

        all_cols = np.arange(len(ids))
        keep = np.delete(all_cols, i)
        present = count(full, all_cols)
        for choice in CHOICES:
            standing = count(v, all_cols) if choice == "unbalanced" else present
            recipient = groups.index(choice) if choice in groups else None
            limited = remove(v if choice == "unbalanced" else full, i, codes, recipient)
            absent = count(limited, keep)
            for m, entries in masks.items():
                votes, seats = batches[m][choice]
                active = entries[d]
                votes += weights[j] * np.where(active[:, None], standing[0], absent[0])
                seats[np.arange(N), np.where(active, standing[1], absent[1])] += 1
    report = {}
    for mode, choices in batches.items():
        counts = choices["proportional"][1]
        mask = np.array([masks[mode][d] for d in ds])
        capacity = weights @ mask
        entry = dict(zip(ds, mask.mean(axis=1).tolist()))
        outputs = {}
        for choice, (votes, seats) in choices.items():
            require((votes[:, 3] <= capacity + 1e-10).all(), "absent vote")
            if choice != "unbalanced":
                require((votes[:, 3] <= target[:, on] + 1e-10).all(), "new ON vote")
                if mode == "full":
                    require(np.array_equal(seats, counts)
                            and np.max(abs(votes[:, 3]-target[:, on])) < 1e-10, "full ballot")
            outputs[choice] = summarise(votes, seats, counts, target[:, on])
        report[mode] = dict(entry=entry, mean_field=float(mask.sum(axis=0).mean()),
                            capacity=float(capacity.mean()), choices=outputs)
    return dict(groups=groups, blocs=BLOCS, average=avg, simulated=target.mean(axis=0).tolist(),
                error=error, paths=paths.hexdigest(), draws=N, seed=CFG.seed, scenarios=report)


def main():
    out = begin("scenarios", "experiment", "identity07", "scenarios")
    training, errors = {}, {}
    # Recreate centres from earlier-only inputs. These historical folds were already scored.
    for year in YEARS:
        with review.prediction(year, str(POLL_DAY[year])):
            _, data, matches, centres, *_ = fold(year, training, errors)
        learn(training, errors, year, data, matches, centres, official(year))
    prior = frozen.load(frozen.OUT / "pre-nomination.json")
    checks = {}
    for label, skip in [("all", set()), ("greens", {"Greens"}),
                        ("coalition", {"Liberal", "Nationals"})]:
        print(label, flush=True)
        with review.prediction(2027, "2026-12-19"):
            data, params, sd, snapshot, weights, masks = prepare(training, errors, skip)
            require(snapshot == prior, "entry drift")
            coalition = [c["party"] for c in data["seats"]["Port Stephens"]["candidates"]
                         if c["group"] == "Coalition"]
            require(coalition == (["Liberal"] if label == "coalition" else ["Nationals"]),
                    "sole slot")
            result = compare(data, params, sd, weights, masks)
        if not skip:
            base, original = result, data
            for m, row in result["scenarios"].items():
                require(row["entry"] == frozen.load(frozen.OUT / f"conditional-{m}.json")["entry"],
                        "candidate recruitment")
        else:
            require(original != data and base == result, "announcement changed outcomes")
        checks[label] = dict(inputs=digest(data), result=digest(result))
    verify()
    write_once(out / "paired.json", dict(checks=checks, independent_sd=sd, results=base,
               availability=review.digest(Path("engine/availability.py"))))
    print("All scenarios and invariances reconciled")


if __name__ == "__main__":
    main()
