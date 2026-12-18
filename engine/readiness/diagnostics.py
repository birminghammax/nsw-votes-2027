"""Score only after all prediction seals and frozen score comparisons exist."""
from collections import defaultdict
from statistics import mean

from audit_geography import compare
from model.calibration import YEARS
from model.counts import require
from model.replay import CFG, official
from pass4.evidence import write_once
from pass4.metrics import reliability
from .experiment import ARMS, IND, ON
from .lock import begin, frozen


def evaluate(rows):
    """Centre on each method's whole eligible comparison, never on target subgroups."""
    result = {}
    for method in ("4b", "flat", "local", "regional", "G", "GI"):
        paired = [r for r in rows if r.get(method) is not None]
        if not paired:
            continue
        offset = mean(r[method] - r["actual"] for r in paired)
        for kind in ("all", "repeat", "uncertain", "new"):
            subset = [r for r in paired if kind == "all" or r["kind"] == kind]
            if not subset:
                continue
            stats = compare([r["actual"] for r in subset], [r[method] for r in subset])
            stats["centred_mae"] = mean(abs(r[method] - r["actual"] - offset) for r in subset)
            stats.pop("flat_centred_mae")
            result.setdefault(kind, {})[method] = stats
    return result


def main():
    out = begin("replay", "experiment", "identity07", "replay")
    frozen.load(out / "gates.json")
    report = {}
    for y in YEARS:
        evidence = frozen.load(out / f"{CFG.seed}-{y}.json")
        runs = {a: frozen.load(out / f"{a}-{y}.json")["seats"] for a in ARMS}
        outcomes = official(y)
        rows = []
        for d, profile in evidence["geography"].items():
            idx = runs["4b"][d]["blocs"].index(ON)
            name = runs["4b"][d]["ids"][idx]
            r, = [r for r in outcomes[d] if r["candidate"] == name]
            rows.append(dict(profile, district=d, actual=r["primary"]/r["formal"],
                             **{a: v[d]["primary"][idx] for a, v in runs.items()}))
        require(len(rows) == {2019: 12, 2023: 17}.get(y, 0), "missing geography")
        classes, bins = {}, {}
        for arm, seats in runs.items():
            people = defaultdict(list)
            winners = []
            for d, seat in seats.items():
                winner, = [r["candidate"] for r in outcomes[d] if r["elected"]]
                for name, b, p in zip(seat["ids"], seat["blocs"], seat["win"], strict=True):
                    won = int(winner == name)
                    if b == IND:
                        role = evidence["identities"][d][name][0]
                        people[role].append((p, won))
                        winners.append((role, p, won))
                    winners.append(("all", p, won))
            classes[arm] = {role: dict(n=len(group), expected=sum(p for p, _ in group),
                                       actual=sum(w for _, w in group))
                            for role, group in people.items()}
            bins[arm] = reliability(winners)
        report[y] = dict(geography=evaluate(rows), rows=rows, classes=classes, calibration=bins)
    write_once(out / "diagnostics.json", report)


if __name__ == "__main__":
    main()
