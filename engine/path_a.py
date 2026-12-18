"""Offline, aggregate-only Path A replay. Run at the checkout root with python -B."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np
from ballot import experiment as exp, report
from ballot.controls import BLOCS, N, SEED, MODES, checked, digest, manifest, prepare
from model import shares
from model.counts import ROOT, require
from model.simulation import BLOC
from pass4 import draws, review
from readiness.lock import verify

DEST = ROOT / "path-a"
GEO = "98657b8c2bf04fbe1faebf6ba5af25e9fee6d3527a766e30644505f63b25a94c"
REPORT = "de1a37df664b2f839958d08658d552f3295542d7697470bf04b4d435162740f9"
VERSION = "20261218-v1"
FIELDS = ("4b", "five")
RULES = exp.POLICIES[1:]


def evidence():
    """Resolve the source by its inputs and code. Two reports share the same results."""
    verify()
    meta = manifest()
    folder = report.OUT / digest(meta)
    result = checked(folder / "results.json", report.RESULT)
    require(result["manifest"] == meta and meta["cutoff"] == "2026-12-18", "mixed snapshot")
    require(result["blocs"] == BLOCS and result["outcomes"] == exp.OUTCOMES, "bloc order")
    report.validate_results(result)
    record = dict(result=report.RESULT, sources=report.NOTES, availability=report.PRIOR,
                  report=review.digest(Path(report.__file__)),
                  runner=review.digest(Path("engine/ballot_decision.py")))
    location = folder / digest(record)
    for note, pin in report.NOTES.items():
        require(review.digest(report.OUT / (note+".md")) == pin, "changed evidence")
    require(checked(location / "manifest.json", REPORT) == dict(
        record, csv=review.digest(location / "summary.csv"),
        markdown=review.digest(location / "report.md")), "report mismatch")
    geometry = checked(ROOT / "districts.display.geojson", GEO)
    names = sorted(f["properties"]["name"] for f in geometry["features"])
    require(len(names) == len(set(names)) == 93, "geometry names")
    return result, names


def districts(data, names):
    require(sorted(data["seats"]) == names, "districts differ from geometry")
    records = []
    for name in names:
        slots = data["seats"][name]["candidates"]
        parties = {BLOC.get(c["party"], c["party"]) for c in slots}
        require(parties <= set(BLOCS) and BLOCS[exp.ON] in parties, "unknown or missing bloc")
        records.append(dict(id=name.lower().replace(" ", "-"), name=name,
                            present=[b in parties for b in BLOCS]))
    require(len({r["id"] for r in records}) == len(names), "duplicate district ID")
    return records


def changes(left, right):
    """Unordered pair. Preserve draw index, including in the joint outcome."""
    w, g = left
    other, outcomes = right
    require(w.shape == other.shape == (93, len(g)) and g.shape == outcomes.shape,
            "unaligned pair")
    return [*np.count_nonzero(w != other, axis=1).tolist(), int(np.count_nonzero(g != outcomes))]


def aggregate(state, row, entry, present):
    winners, seats, outcomes = state
    require(winners.shape == entry.shape == (93, N) and present.shape == (93, 6), "dimensions")
    require(not ((winners == exp.ON) & ~entry).any(), "absent winner")
    wins = np.stack([(winners == i).sum(1) for i in range(6)], axis=1)
    require((wins.sum(1) == N).all() and not wins[~present].any(), "district totals")
    require((wins.sum(0) == seats.sum(0)).all() and
            (wins.sum(0)/N).tolist() == row["seats"], "seat means")
    counts = np.bincount(outcomes, minlength=5)
    require(counts.sum() == N and (counts/N).tolist() == row["frequency"] and
            np.array_equal((seats[:, :4] >= 47).sum(0), counts[:4]), "majorities")
    bounds = np.asarray(row["intervals"])
    require(bounds.shape == (6, 4) and bounds.min() >= 0 and bounds.max() <= 93 and
            (np.diff(bounds, axis=1) >= 0).all(), "seat intervals")
    return dict(wins=wins.tolist(), entry=entry.sum(1).tolist(), seats=row["seats"],
                intervals=row["intervals"], outcomes=counts.tolist())


def setting(index, mode, rule, item, row, target):
    # Suppress only machine epsilon on analytically exact endpoints.
    ratio = row["recipient"]
    require((ratio is None) == (mode == "full" or rule == "proportional"), "recipient")
    if ratio is not None and rule.endswith("100"):
        require(abs(ratio-1) < 1e-10, "complete replacement")
        ratio = 1
    capacity = item["capacity"]
    if mode == "full":
        require(abs(capacity-1) < 1e-10 and row["displaced"] == 0, "universal coverage")
        capacity = 1
    return dict(matrix=index, contests=item["contests"], capacity=capacity, input=target,
                displaced=row["displaced"], recipient=ratio, primary=row["primary"])


def replay(result, names):
    meta, cases, ds, weights, masks, params = prepare()
    require(meta == result["manifest"] and ds == names and tuple(cases) == FIELDS, "vintage")
    data = cases["4b"]
    records = districts(data, ds)
    require(records == districts(cases["five"], ds), "changed ballot slots")
    present = np.array([r["present"] for r in records])
    controls, seals = exp.controls(cases, masks, params)
    require(seals == result["signatures"], "control signatures")
    avg, swing = draws.poll(data, SEED, N)
    target = swing + shares(data["prior"])
    on = data["groups"].index("One Nation")
    require(avg == result["average"] and target.mean(0).tolist() == result["simulated"], "poll")
    intended = float(target[:, on].mean())
    settings, indices, matrices, aligned, base = {}, {}, [], [], {}
    for field, case in cases.items():
        print("Recounting", field, flush=True)
        raw, votes, added, fallback, error = exp.count_field(
            case, params, ds, weights, swing, target, masks)
        require(error == result["errors"][field] and error <= 1e-10, "reconciliation")
        for i, mode in enumerate(MODES):
            entry = np.array([masks[mode][d] for d in ds])
            capacity = weights @ entry
            item = result["scenarios"][mode]
            require(item["contests"] == entry.sum(0).mean() and item["capacity"] == capacity.mean()
                    and item["infeasible"] == (capacity < target[:, on]).mean()
                    and item["below_poll"] == (capacity < avg["mean"][on]).mean(), "entry mask")
            states, rows = exp.summarise(raw[:, i], votes, added[:, i], fallback[:, i],
                                        ds, i, controls[field, mode], item["capacity"], intended)
            # Exact match includes controls, matrix digests, intervals, directional pairs
            # and the complete 93-district comparison vectors.
            require(rows == item[field], f"archive mismatch {mode} {field}")
            if field == "4b":
                base[mode] = states
            else:
                require({p: exp.paired(base[mode][p], states[p], ds) for p in exp.POLICIES}
                        == item["returns"], "identity comparisons")
            for rule in RULES:
                row = rows[rule]
                key = row["signature"]
                matrix = aggregate(states[rule], row, entry, present)
                if key not in indices:
                    indices[key] = len(matrices)
                    matrices.append(matrix)
                    aligned.append((states[rule][0], states[rule][2]))
                index = indices[key]
                require(matrices[index] == matrix, "inconsistent repeated winners")
                settings[f"{mode}-{field}-{rule}"] = setting(
                    index, mode, rule, item, row, intended)
    require(len(settings) == 72 and len(matrices) == 56, "configuration mapping")
    print("Comparing aligned draws", flush=True)
    pairs = [changes(aligned[i], aligned[j]) for j in range(len(aligned)) for i in range(j)]
    validate_pairs(result, ds, settings, pairs)
    return dict(schema=1, version=VERSION, cutoff=meta["cutoff"], draws=N, seed=SEED,
                geometry=GEO, blocs=BLOCS, districts=records, settings=settings,
                matrices=matrices, pairs=pairs)


def lookup(pairs, a, b):
    i, j = sorted((a, b))
    return [0]*94 if i == j else pairs[j*(j-1)//2+i]


def validate_pairs(result, names, settings, pairs):
    require(len(pairs) == 1540, "missing comparisons")
    for mode, item in result["scenarios"].items():
        for field in FIELDS:
            indices = {r: settings[f"{mode}-{field}-{r}"]["matrix"] for r in RULES}
            require(len(set(indices.values())) == (1 if mode == "full" else 9), "equivalence")
            for rule, index in indices.items():
                if rule != "proportional":
                    check_pair(lookup(pairs, index, indices["proportional"]),
                               item[field][rule]["comparison"], names)
                if field == "five":
                    other = settings[f"{mode}-4b-{rule}"]["matrix"]
                    check_pair(lookup(pairs, index, other), item["returns"][rule], names)


def check_pair(counts, reference, names):
    require(counts[-1] == reference["changed"] and
            [n/N for n in counts[:-1]] == [reference["districts"][d] for d in names],
            "paired counts")


def encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def store(path, raw):
    if path.exists():
        require(path.read_bytes() == raw, "existing Path A output differs")
    else:
        with path.open("xb") as f:
            f.write(raw)


def run(check_only):
    result, names = evidence()
    destination = DEST / "aggregate.json"
    receipt = DEST / "manifest.json"
    source = review.digest(Path(__file__))
    raw = destination.read_bytes() if check_only else encode(replay(result, names))
    payload = sha256(raw).hexdigest()
    record = encode(dict(model="Pass 4b + Pass 4c identities, ballot protocol", schema=1,
                         version=VERSION, source=source, evidence=REPORT, archive=report.RESULT,
                         inputs=result["manifest"], geometry=GEO, modes=MODES, fields=FIELDS,
                         rules=RULES, reconciliation=result["errors"], aggregate=payload))
    require(review.digest(Path(__file__)) == source and evidence() == (result, names),
            "changed inputs")
    if not check_only:
        DEST.mkdir(exist_ok=True)
        store(destination, raw)
        store(receipt, record)
    require(receipt.read_bytes() == record and destination.read_bytes() == raw, "snapshot mismatch")
    verify()
    print("Path A aggregate SHA-256", payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="verify existing files without recount")
    run(parser.parse_args().verify)
