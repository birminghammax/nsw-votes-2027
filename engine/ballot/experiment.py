"""One paired ballot experiment. All output stays inside .local-data."""
from hashlib import sha256

import numpy as np
from availability import balance, split_candidates
from model import normalise, shares
from model.counts import require
from model.simulation import opv
from pass4 import draws
from pass4.evidence import write_once
from readiness.experiment import raw_votes
from .controls import (prepare, controls, manifest, digest, N, SEED, MODES, BLOCS, OUT)

ON = 3
STEPS = (25, 50, 75, 100)
POLICIES = ["original", "proportional"] + [b+str(s) for b in BLOCS[:2] for s in STEPS]
OUTCOMES = BLOCS[:4] + ["Hung"]


def validate(x):
    require(np.isfinite(x).all() and x.min() >= 0 and np.max(abs(x.sum(1)-1)) <= 1e-12,
            "invalid ballot")


def redirect(retained, removed, recipients, fraction):
    """Allocate an explicit portion and a proportional remainder."""
    require(recipients.any() and 0 <= fraction <= 1, "recipient or fraction")
    pool = retained[:, recipients].copy()
    empty = pool.sum(axis=1) == 0
    pool[empty] = 1
    delta = removed[:, None] * (1-fraction) * normalise(retained)
    delta[:, recipients] += removed[:, None] * fraction * normalise(pool)
    votes = retained + delta
    validate(votes)
    return votes, delta[:, recipients].sum(1), empty & (removed > 0)


def seat_counts(wins):
    require(wins.shape[0] == 93 and wins.min() >= 0 and wins.max() < 6, "invalid allocation")
    counts = np.stack([(wins == i).sum(0, dtype=np.int16) for i in range(6)], axis=1)
    require((counts.sum(1) == 93).all(), "seats")
    major = counts[:, :4] >= 47
    return counts, np.where(major.any(1), major.argmax(1), 4)


def district_shares(data, params, ds, weights, swing, target):
    groups = data["groups"]
    matrix = np.zeros((N, 93, len(groups)))
    records = []
    for j, d in enumerate(ds):
        seat = data["seats"][d]
        # No R1 geography or independent scale. Verify against both original signatures.
        raw, _, _, parties = raw_votes(d, seat, swing, groups, params, SEED, None)
        votes = normalise(draws.positive(raw))
        codes = np.array([groups.index(c["group"]) for c in seat["candidates"]])
        ids = np.array([BLOCS.index(p) for p in parties])
        require((ids == ON).sum() == 1, "One Nation slot")
        for i, k in enumerate(codes):
            matrix[:, j, k] += votes[:, i]
        records.append((votes, codes, ids))
    error = 0.
    for k in range(0, N, 1000):
        ix = slice(k, k+1000)
        matrix[ix] = balance(matrix[ix], weights, target[ix])
        actual = np.einsum("d,ndg->ng", weights, matrix[ix])
        error = max(error, float(abs(actual-target[ix]).max()))
    require(error <= 1e-10, "state margin")
    return records, matrix, error


def count_field(data, params, ds, weights, swing, target, masks):
    records, matrix, error = district_shares(data, params, ds, weights, swing, target)
    # Reuse each full and reduced OPV count across the four recruitment masks.
    wins = np.empty((len(POLICIES), 4, 93, N), np.int8)
    votes = np.zeros((len(POLICIES), 4, 6))
    allocations = np.zeros((len(POLICIES), 4))
    fallback = np.zeros((len(POLICIES), 4), int)
    for j, d in enumerate(ds):
        v, codes, ids = records[j]
        seat = data["seats"][d]
        flows, ex = np.array(seat["flows"]), np.array(seat["exhaustion"])
        cols = ids != ON
        absent_ids = ids[cols]
        cut = flows[np.ix_(cols, cols)]
        active = np.stack([masks[m][d] for m in MODES])
        yes, no = active.astype(float), (~active).astype(float)
        full = split_candidates(v, codes, matrix[:, j])
        require((full[v == 0] == 0).all(), "structural zero")
        for p, policy in enumerate(POLICIES):
            if p <= 1:
                primary = v if not p else full
                validate(primary)
                present = ids[opv(primary, flows, ex)[0]]
                kept = primary[:, cols]
                displaced = primary[:, ~cols].ravel()
                kept_vote = normalise(kept)
                standing = yes @ primary @ np.eye(6)[ids]
                absent_vote = kept_vote
            else:
                bloc = (p-2)//len(STEPS)
                fraction = STEPS[(p-2) % len(STEPS)]/100
                absent_vote, added, empty = redirect(kept, displaced, absent_ids == bloc, fraction)
                allocations[p] += weights[j] * (no @ added)/N
                fallback[p] += (no @ empty).astype(int)
            validate(absent_vote)
            absent = absent_ids[opv(absent_vote, cut, ex[cols])[0]]
            require((absent != ON).all(), "absent winner")
            wins[p, :, j] = np.where(active, present, absent)
            limited = no @ absent_vote @ np.eye(6)[absent_ids]
            require((limited[:, ON] == 0).all(), "absent votes")
            votes[p] += weights[j] * (standing + limited)/N
    validate(votes.reshape(-1, 6))
    require((wins[1:, -1] == wins[1, -1]).all() and
            np.max(abs(votes[1:, -1]-votes[1, -1])) <= 1e-12, "universal entry")
    return wins, votes, allocations, fallback, error


def paired(a, b, ds):
    w, c, g = a
    w2, c2, g2 = b
    switches = (w != w2).mean(axis=1)
    changes = (w2 == 4).mean(axis=1) - (w == 4).mean(axis=1)
    transitions = np.bincount(5*g+g2, minlength=25).reshape(5, 5)
    return dict(changed=int((g != g2).sum()), transitions=transitions.tolist(),
                shift=(c2-c).mean(axis=0).tolist(), districts=dict(zip(ds, switches.tolist())),
                independent=dict(zip(ds, changes.tolist())))


def summarise(raw, votes, allocated, fallback, ds, mode, control, capacity, target):
    states, rows = {}, {}
    for k, policy in enumerate(POLICIES):
        w = raw[k]
        if not k:
            require(np.array_equal(w.T, control), "unbalanced winners differ")
        c, g = seat_counts(w)
        states[policy] = w, c, g
        freq = np.bincount(g, minlength=5)/N
        require(abs(freq.sum()-1) <= 1e-12, "outcome mass")
        total = votes[0 if not k else 1, -1, ON]
        primary = votes[k, mode]
        lost = float(total-primary[ON])
        require(-1e-12 <= lost and primary[ON] <= capacity+1e-10, "feasibility")
        if k:
            require(abs(total-target) < 1e-10, "full One Nation share")
        ratio = float(allocated[k]/lost) if k >= 2 and lost > 1e-12 else None
        if ratio is not None:
            require(STEPS[(k-2)%4]/100-1e-10 <= ratio <= 1+1e-10, "recipient share")
        ref = "original" if k < 2 else "proportional"
        rows[policy] = dict(primary=primary.tolist(), displaced=lost, recipient=ratio,
            fallback=int(fallback[k]), seats=c.mean(axis=0).tolist(),
            intervals=np.quantile(c, [.025,.10,.90,.975], axis=0, method="inverted_cdf").T.tolist(),
            frequency=freq.tolist(), modal=[o for o, x in zip(OUTCOMES, freq) if x == max(freq)],
            versus=ref, comparison=paired(states[ref], states[policy], ds),
            signature=sha256(w.tobytes()).hexdigest())
    return states, rows


def main():
    meta, cases, ds, weights, masks, params = prepare()
    original, seals = controls(cases, masks, params)
    data = cases["4b"]
    avg, swing = draws.poll(data, SEED, N)
    target = swing + shares(data["prior"])
    on = data["groups"].index("One Nation")
    output = dict(manifest=meta, signatures=seals, blocs=BLOCS, outcomes=OUTCOMES,
                  average=avg, simulated=target.mean(axis=0).tolist(), errors={}, scenarios={})
    for i, mode in enumerate(MODES):
        entry = np.array([masks[mode][d] for d in ds])
        cap = weights @ entry
        output["scenarios"][mode] = dict(capacity=float(cap.mean()), contests=float(entry.sum(0).mean()),
            infeasible=float((cap < target[:, on]).mean()), below_poll=float((cap < avg["mean"][on]).mean()))
    base = {}
    for field, d in cases.items():
        print("Counting", field, flush=True)
        wins, votes, added, fallback, error = count_field(d, params, ds, weights, swing, target, masks)
        output["errors"][field] = error
        for i, mode in enumerate(MODES):
            item = output["scenarios"][mode]
            states, item[field] = summarise(wins[:, i], votes, added[:, i], fallback[:, i],
                    ds, i, original[field, mode], item["capacity"], target[:, on].mean())
            if field == "4b":
                base[mode] = states
            else:
                item["returns"] = {p: paired(base[mode][p], states[p], ds) for p in POLICIES}
    require(meta == manifest(), "inputs changed")
    folder = OUT / digest(meta)
    print(folder, write_once(folder / "results.json", output), flush=True)


if __name__ == "__main__":
    main()
