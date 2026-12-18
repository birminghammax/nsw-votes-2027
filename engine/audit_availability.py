"""Offline paired experiment. Run from the repository root with Python -B."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from availability import balance, split_candidates


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def run():
    folder = Path(".local-data/pass4d")
    if (digest(folder / "audit.py") != "fc5867536b90dadcdee48d276c5eff96a33d9370c16b064859bb6abadc5d501a"
            or digest(folder.parent / "pass4c/run.py") != "1587d35f719ccdf8499900992be12721993b718205c6c29a5bb1d328649d149c"):
        raise ValueError("Prior audit scripts changed")
    sys.path.insert(0, str(folder.resolve()))
    import audit as a
    from pass4.draws import baseline, BLOC, challenger, regional_key, stream, positive, normalise

    meta = json.loads(a.checked(folder / "manifest.json",
        "c04a966f36997c5320759a4c6651973d54b9c771c9ff633feda4ab7d375db17b"))
    frozen = json.loads(a.checked(folder / "verified.json", meta["files"]["verified"]))
    groups = a.c.data["groups"]
    fields = []
    margins = np.zeros((a.n, len(a.ds), len(groups)))
    for j, d in enumerate(a.ds):
        seat = a.c.variants["verified"]["seats"][d]
        cs = seat["candidates"]
        parties = [BLOC.get(c["party"], c["party"]) for c in cs]
        codes = np.array([groups.index(c["group"]) for c in cs])
        blocs = np.array([a.groups.index(p) for p in parties])
        centre = baseline(cs, groups, a.c.swing)
        rho = a.params.regional_correlation
        sd = np.array([a.params.local_scale * (a.params.challenger_scale if challenger(p) else 1)
                       for p in parties])
        for i, c in enumerate(cs):
            shared = stream(a.seed, seat["region"], regional_key(c)).standard_t(4, a.n)/np.sqrt(2)
            centre[:, i] += sd[i]*np.sqrt(rho)*shared
        raw = centre + sd*np.sqrt(1-rho)*np.column_stack([
            stream(a.seed, "local", d, i).standard_t(4, a.n) for i in range(len(cs))])/np.sqrt(2)
        v = normalise(positive(raw))
        for i, code in enumerate(codes):
            margins[:, j, code] += v[:, i]
        expected = frozen["full"]["districts"][d]["primary"][0]
        np.testing.assert_allclose([v[:, blocs == k].sum()/a.n for k in range(6)],
                                   expected, rtol=0, atol=1e-11)
        fields.append((v, codes, blocs, parties.index("One Nation"),
                       np.array(seat["flows"]), np.array(seat["exhaustion"])))

    for start in range(0, a.n, 1000):
        rows = slice(start, start+1000)
        margins[rows] = balance(margins[rows], a.weights, a.target[rows])
    error = np.max(abs(np.einsum("d,ndg->ng", a.weights, margins) - a.target))
    a.require(error <= 1e-10, "Statewide target mismatch")
    print("Maximum universal statewide error", error, flush=True)
    # The two single-party allocations are stress tests, not voter estimates.
    results = {m: (np.zeros((a.n, 6)), np.zeros((a.n, 6), dtype=int)) for m in a.modes}
    stress = {m: np.zeros((2, a.n, 6), dtype=np.int16) for m in a.modes}
    on = groups.index("One Nation")
    for j, (v, codes, blocs, i, flows, exhaustion) in enumerate(fields):
        d = a.ds[j]
        full = split_candidates(v, codes, margins[:, j])
        keep = np.delete(np.arange(len(codes)), i)
        limited = normalise(full[:, keep])
        present = blocs[a.opv(full, flows, exhaustion)[0]]
        absent = blocs[keep[a.opv(limited, flows[np.ix_(keep, keep)], exhaustion[keep])[0]]]
        alternatives = []
        for recipient in ("Labor", "Coalition"):
            take = codes[keep] == groups.index(recipient)
            a.require(take.any(), "Missing major candidate")
            shifted = full[:, keep].copy()
            # If the major has multiple candidates, preserve its local ratios.
            pool = shifted[:, take].copy()
            pool[pool.sum(axis=1) == 0] = 1
            shifted[:, take] += full[:, i, None] * normalise(pool)
            np.testing.assert_allclose(shifted.sum(axis=1), 1, atol=1e-12, rtol=0)
            winner = a.opv(shifted, flows[np.ix_(keep, keep)], exhaustion[keep])[0]
            alternatives.append(blocs[keep[winner]])
        full_bloc = np.column_stack([full[:, blocs == k].sum(axis=1) for k in range(6)])
        absent_bloc = np.column_stack([limited[:, blocs[keep] == k].sum(axis=1) for k in range(6)])
        for m, (votes, seats) in results.items():
            stands = a.mask[m][d]
            votes += a.weights[j]*np.where(stands[:, None], full_bloc, absent_bloc)
            seats[np.arange(a.n), np.where(stands, present, absent)] += 1
            for k, alternate in enumerate(alternatives):
                stress[m][k, np.arange(a.n), np.where(stands, present, alternate)] += 1
    report = dict(groups=a.groups, seed=a.seed, draws=a.n, error=float(error),
                  input=a.target.mean(axis=0).tolist(), input_groups=groups,
                  scripts=[digest(__file__), digest("engine/availability.py")], scenarios={})
    for m, (votes, seats) in results.items():
        np.testing.assert_allclose(votes.sum(axis=1), 1, rtol=0, atol=1e-12)
        a.require(np.all(seats.sum(axis=1) == 93), "Seat count mismatch")
        a.require(np.all(stress[m].sum(axis=2) == 93), "Stress seat count mismatch")
        if m == "full":
            a.require(np.all(stress[m] == seats), "Replacement changed universal results")
        a.require(np.all(votes[:, a.ON] <= a.capacity[m]+1e-10), "Candidate capacity")
        a.require(np.all(votes[:, a.ON] <= a.target[:, on]+1e-10), "Vote creation")
        row = dict(primary=votes.mean(axis=0).tolist(), seats=seats.mean(axis=0).tolist(),
                   lost=float(np.mean(a.target[:, on]-votes[:, a.ON])),
                   labor_majority=float(np.mean(seats[:, 0] >= 47)))
        row["replacement_stress"] = {
            label: dict(seats=counts.mean(axis=0).tolist(),
                        labor_majority=float(np.mean(counts[:, 0] >= 47)),
                        changed_majority=int(np.sum((counts[:, 0] >= 47) != (seats[:, 0] >= 47))))
            for label, counts in zip(("all_labor", "all_coalition"), stress[m])
        }
        report["scenarios"][m] = row
        print(m, row, flush=True)
    a.c.verify()
    out = folder.parent / "availability"
    out.mkdir(exist_ok=True)
    a.write_once(out / (report["scripts"][0]+"-"+report["scripts"][1]+".json"), report)


if __name__ == "__main__":
    run()
