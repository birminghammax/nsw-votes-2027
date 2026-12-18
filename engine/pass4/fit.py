"""Six rolling estimates. No search over historical election scores."""
from collections import defaultdict
from dataclasses import dataclass
import numpy as np

from model.counts import group, require
from model.replay import CFG, read, transfer_group
from .evidence import REGION


@dataclass(frozen=True)
class Parameters:
    continuity_weight: float = 0.
    local_scale: float = CFG.seat_sd
    regional_correlation: float = 0.
    challenger_scale: float = 1.
    opv_shrinkage: float | None = None
    entry_shrinkage: float | None = None


def challenger(party):
    return party not in ("Labor", "Liberal", "Nationals", "Coalition")


def pooling(cells):
    """Beta-binomial method of moments, shared concentration across directions.
    None denotes complete pooling. Use distinct-trial pairs within regions."""
    cross, variance = 0., 0.
    for table in cells.values():
        total = sum(n for x, n in table.values())
        if len(table) < 2 or total == 0:
            continue
        p = sum(x for x, n in table.values())/total
        for x, n in table.values():
            if n > 1:
                cross += (x-n*p)**2 - x*(1-p)**2 - (n-x)*p*p
                variance += n*(n-1)*p*(1-p)
    return float(variance/cross-1) if 0 < cross < variance else None


def add(table, key, area, x, n):
    a, b = table[key].get(area, (0, 0))
    table[key][area] = (a+x, b+n)


def inputs(year):
    flows, entry, slates = defaultdict(dict), defaultdict(dict), []
    for old in range(2011, year, 4):
        labels = read(f"ballot{old}")
        for d, events in read(f"rounds{old}").items():
            area = REGION[d]
            for event in events:
                src = group(labels[d][event["source"]])
                pile, lost = event["pile"], event["exhausted"]
                add(flows, (src, None), area, lost, pile)
                for name, count in event["to"].items():
                    add(flows, (src, group(labels[d][name])), area, count, pile-lost)
        slate = {d: int(any(group(p) == "One Nation" for p in f.values()))
                 for d, f in labels.items()}
        if any(slate.values()):
            slates.append(slate)
            for d, value in slate.items():
                add(entry, old, REGION[d], value, 1)
    return flows, entry, slates


def regional_opv(seat, cells, strength):
    """Pool exposure-adjusted destination weights and exhaustion separately."""
    groups = [transfer_group(c["party"]) for c in seat["candidates"]]
    for i, src in enumerate(groups):
        for j, dest in enumerate(groups):
            key = (src, None if i == j else dest)
            x, n = cells.get(key, {}).get(seat["region"], (0, 0))
            if not n or strength is None:
                continue
            if i == j:
                seat["exhaustion"][i] = (x+strength*seat["exhaustion"][i])/(n+strength)
            else:
                seat["flows"][i][j] = (x+strength*seat["flows"][i][j])/(n+strength)


def residuals(data, actual, centres, matches):
    errors, evidence = [], []
    for d, seat in data["seats"].items():
        rows = {r["candidate"]: r["primary"]/r["formal"] for r in actual[d]}
        truth = [rows[c["id"]] for c in seat["candidates"]]
        for c, err in zip(seat["candidates"], np.array(truth)-centres[d], strict=True):
            errors.append((seat["region"], transfer_group(c["party"]), challenger(c["party"]), err))
        for m in matches[d]:
            if m["comparable"]:
                evidence.append((m["z"]-m["x"], truth[m["index"]]-m["x"]))
    return errors, evidence


def fit(year, training, flows, entry):
    require(sorted(training) == list(range(2011, year, 4)), "wrong training vintage")
    a, b, squares, cross, pairs = 0., 0., defaultdict(list), 0., 0
    for errors, matched in training.values():
        for delta, target in matched:
            a += delta*target
            b += delta*delta
        groups = defaultdict(list)
        for area, bloc, minor, value in errors:
            groups[bloc].append((area, minor, value))
        for bloc, rows in groups.items():
            mu = np.mean([v for _, _, v in rows])
            local = defaultdict(list)
            for region, minor, v in rows:
                squares[minor].append((v-mu)**2)
                if not minor:
                    local[region].append(v-mu)
            for v in local.values():
                cross += sum(v)**2 - np.dot(v, v)
                pairs += len(v)*(len(v)-1)
    scale = float(np.sqrt(np.mean(squares[False]))) if squares[False] else CFG.seat_sd
    scale = scale or CFG.seat_sd
    m = float(np.sqrt(np.mean(squares[True]))/scale) if squares[True] else 1.
    rho = cross/pairs/scale**2 if pairs else 0.
    return Parameters(float(np.clip(a/b, 0, 1)) if b else 0., scale,
                      float(rho) if 0 < rho < 1 else 0., m or 1., pooling(flows), pooling(entry))


def nomination_rates(districts, slates, strength):
    """Region plus previous local participation, with each observation used once."""
    require(slates, "no earlier nomination evidence")
    state = np.mean([np.mean(list(s.values())) for s in slates])
    out = {}
    for d in districts:
        local = [s[d] for s in slates if d in s]
        neighbours = [v for s in slates for seat, v in s.items()
                      if seat != d and REGION[seat] == REGION[d]]
        rate = state if strength is None else (sum(neighbours)+strength*state)/(len(neighbours)+strength)
        out[d] = float(rate if strength is None else (sum(local)+strength*rate)/(len(local)+strength))
    return out


def recruitment(rates, announced, rng, n, mode, slates):
    """Conditional scenarios, no guessed probability of campaign promises."""
    require(mode in ("historical", "announced", "expanded", "full"), "entry scenario")
    districts = sorted(rates)
    require(set(announced) <= set(districts), "unknown announcement")
    p = np.array([rates[d] for d in districts])
    require(np.all((0 < p) & (p < 1)), "degenerate entry rates")
    if mode == "full":
        return {d: np.ones(n, dtype=bool) for d in districts}
    if mode == "expanded":
        # Explicit stress case halfway between historical and universal entry.
        p = (1+p)/2
    selected = np.array([d in announced and mode != "historical" for d in districts])
    sizes = np.array([np.mean(list(s.values())) for s in slates])
    delta = rng.choice(sizes-sizes.mean(), n)
    if mode == "expanded":
        delta /= 2
    flags = rng.random((n, len(districts))) < np.clip(p+delta[:, None], 0, 1)
    return {d: flags[:, i] | selected[i] for i, d in enumerate(districts)}
