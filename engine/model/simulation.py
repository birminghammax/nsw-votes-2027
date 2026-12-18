"""Joint draws, candidate-level OPV and conditional majority paths."""
from collections import Counter
from dataclasses import dataclass
from datetime import date

import numpy as np

from . import Config, ELECTION, instant, normalise, polling_average, shares

BLOC = {"Liberal": "Coalition", "Nationals": "Coalition"}
UNRELATED = {"Independents", "Others"}


def opv(primary, flows, exhaustion):
    """Continue to the indicative final pair. Input column order breaks exact ties."""
    votes = primary.copy()
    rows = np.arange(len(votes))
    for _ in range(votes.shape[1]-2):
        loser = np.where(votes >= 0, votes, np.inf).argmin(axis=1)
        pile = votes[rows, loser]
        votes[rows, loser] = -1
        weights = flows[loser] * (votes >= 0)
        total = weights.sum(axis=1)
        transfer = pile * (1-exhaustion[loser])
        votes += weights * (transfer / np.where(total > 0, total, 1))[:, None]
    winner = votes.argmax(axis=1)
    first = votes[rows, winner]
    votes[rows, winner] = -1
    runner = votes.argmax(axis=1)
    second = votes[rows, runner]
    return winner, runner, (first-second)/(first+second), 1-first-second


@dataclass
class Draws:
    kind: str
    average: dict
    districts: list
    blocs: list
    winners: np.ndarray
    margins: np.ndarray
    seats: dict

    def road(self, assumptions=None):
        """Filter joint simulations by district -> (bloc, won)."""
        keep = np.ones(len(self.winners), dtype=bool)
        for district, (bloc, won) in (assumptions or {}).items():
            if type(won) != bool:
                raise ValueError("expected boolean condition")
            keep &= (self.winners[:, self.districts.index(district)] == self.blocs.index(bloc)) == won
        n = int(keep.sum())
        if not n:
            raise ValueError("no matching draws")
        outcomes = Counter(dict.fromkeys(["Labor", "Coalition", "Other", "Hung"], 0))
        distribution, tipping, paths = {}, {}, {}
        assigned = np.zeros(n, dtype=bool)
        winners = self.winners[keep]
        if winners.shape != (n, 93) or (winners >= len(self.blocs)).any() or (winners < 0).any():
            raise ValueError("invalid winner allocation")
        totals = np.zeros(n, dtype=int)
        for i, bloc in enumerate(self.blocs):
            won = winners == i
            count = won.sum(axis=1)
            totals += count
            hist = np.bincount(count, minlength=94)
            distribution[bloc] = {
                "counts": hist.tolist(), "mean": float(count.mean()), "mode": int(hist.argmax()),
                "quantiles": np.quantile(count, [.025, .1, .5, .9, .975],
                                         method="inverted_cdf").tolist()}
            paths[bloc] = won.mean(axis=0).tolist()
            if bloc in UNRELATED:
                continue
            majority = count >= 47
            if (assigned & majority).any():
                raise ValueError("multiple majorities")
            assigned |= majority
            outcomes[bloc if bloc in ("Labor", "Coalition") else "Other"] += int(majority.sum())
            if majority.any():
                strength = np.where(won[majority], self.margins[keep][majority], -1)
                pivot = np.argsort(-strength, axis=1, kind="stable")[:, 46]
                tipping[bloc] = np.bincount(pivot, minlength=93).tolist()
        outcomes["Hung"] = int((~assigned).sum())
        if not (totals == 93).all() or sum(outcomes.values()) != n:
            raise ValueError("unreconciled draws")
        frequency = {b: [count/n for count in counts] for b, counts in tipping.items()}
        return {"draws": n, "counts": dict(outcomes), "tipping_probability": frequency,
                "probabilities": {k: v/n for k, v in outcomes.items()},
                "tipping_counts": tipping, "seat_distribution": distribution, "win": paths}


def simulate(data, kind="ELECTION_DAY", cfg=None):
    if kind not in ("NOWCAST", "ELECTION_DAY", "UNIFORM_SWING", "SIMPLE_AVERAGE"):
        raise ValueError("unknown product")
    cfg = cfg or Config(**data.get("config", {}))
    cutoff = instant(data["as_of"])
    day = date.fromisoformat(data.get("election_day", ELECTION.isoformat()))
    days = (day-cutoff.date()).days
    if (days < 0 or (day.year == 2027 and day != ELECTION)
            or data["baseline_year"] >= day.year or data["tier"] != "VERIFIED"
            or instant(data["available_at"]) > cutoff):
        raise ValueError("ineligible pre-election snapshot")
    def check_dates(record):
        if isinstance(record, list):
            for item in record:
                check_dates(item)
        elif isinstance(record, dict):
            if "available_at" in record and instant(record["available_at"]) > cutoff:
                raise ValueError("future evidence")
            if record.get("tier", "VERIFIED") != "VERIFIED":
                raise ValueError("unverified evidence")
            for item in record.values():
                check_dates(item)

    check_dates(data["seats"])
    check_dates(data.get("sources", []))
    districts = sorted(data["seats"])
    groups = sorted(data["prior"])
    if (len(districts) != 93 or not all(districts)
            or not {"Labor", "Coalition"} <= set(groups)
            or {"Liberal", "Nationals", "Undecided"}.intersection(groups)):
        raise ValueError("expected 93 districts and major blocs")
    prior = shares([data["prior"][g] for g in groups])
    simple = kind == "SIMPLE_AVERAGE"
    avg = polling_average(data["polls"], groups, cutoff, cfg, simple=simple)
    return _draws(data, kind, cfg, days, districts, groups, prior, avg)


def _draws(data, kind, cfg, days, districts, groups, prior, avg, *, calibrator=None):
    """Shared candidate simulation after input checks and poll aggregation."""
    baseline = kind in ("SIMPLE_AVERAGE", "UNIFORM_SWING")
    drift = 0 if kind == "NOWCAST" else cfg.drift_sd_30d*np.sqrt(days/30)
    rng = np.random.default_rng(cfg.seed)
    shape = (cfg.draws, len(groups))
    state = rng.normal(avg["mean"], np.hypot(avg["sd"], drift), shape)
    swing = normalise(state) - prior
    regions, details = {}, {}
    winners = np.full((cfg.draws, 93), -1, dtype=np.int16)
    margins = np.empty_like(winners, dtype=float)
    blocs = sorted({BLOC.get(c["party"], c["party"]) for seat in data["seats"].values()
                    for c in seat["candidates"]})

    for j, name in enumerate(districts):
        seat = data["seats"][name]
        candidates = seat["candidates"]
        ids = [c["id"] for c in candidates]
        k = len(ids)
        if (k < 2 or len(set(ids)) != k or not all(ids)
                or any(not c["party"] or c["party"] in
                       ("Independent", "Other", "Coalition", "Undecided") for c in candidates)):
            raise ValueError("invalid candidates")
        base = shares([c["primary"] for c in candidates])
        party = [BLOC.get(c["party"], c["party"]) for c in candidates]
        codes = np.array([blocs.index(b) for b in party])
        idx = [groups.index(c.get("group", b)) for c, b in zip(candidates, party)]
        # Split a pooled swing between local candidates in prior proportions.
        portion = np.zeros(k)
        for group in set(idx):
            mask = np.array(idx) == group
            total = base[mask].sum()
            portion[mask] = base[mask]/total if total else 1/mask.sum()
        flows = np.array(seat["flows"], dtype=float)
        exhaust = np.array(seat["exhaustion"], dtype=float)
        if (flows.shape != (k,k) or exhaust.shape != (k,) or not np.isfinite(flows).all()
                or (flows < 0).any() or not np.isfinite(exhaust).all()
                or (exhaust < 0).any() or (exhaust > 1).any()):
            raise ValueError("invalid transfers")

        centre = base.copy()
        regional = None
        if not baseline:
            region = seat["region"]
            if region not in regions:
                regions[region] = rng.normal(0, cfg.region_sd, shape)
            regional = regions[region]
            for i, c in enumerate(candidates):
                beta = cfg.demographic_beta.get(party[i], {})
                demo = sum(b*seat["features"][f] for f, b in beta.items())
                centre[i] += portion[i]*(demo + seat.get("regional_effect", {}).get(groups[idx[i]], 0))
                centre[i] += cfg.incumbency*c.get("incumbent", False)
                centre[i] += sum(c.get(f, 0) for f in ("effect", "by_election", "boundary_effect"))
        local = None if baseline else seat.get("local")
        if local:
            weight = local["weight"]
            if not 0 <= weight <= 1:
                raise ValueError("invalid local weight")
            observed = shares([local["shares"][i] for i in ids])

        pairs = np.zeros((k,k), dtype=int)
        primary = np.zeros(k)
        exhausted = 0.
        adjust = calibrator
        if not baseline and hasattr(calibrator, "for_seat"):
            adjust = calibrator.for_seat(name)
        for start in range(0, cfg.draws, cfg.batch):
            s = slice(start, start+cfg.batch)
            delta = swing[s]
            if regional is not None:
                delta = delta + regional[s]
            support = normalise(centre + delta[:, idx]*portion)
            if local:
                support = (1-weight)*support + weight*observed
            if adjust is not None and not baseline:
                support = adjust(rng, support, party, s)
            elif not baseline:
                support = normalise(support + rng.normal(0, cfg.seat_sd, support.shape))
            win, second, margin, lost = opv(support, flows, exhaust)
            winners[s,j] = codes[win]
            margins[s,j] = margin
            primary += support.sum(axis=0)
            exhausted += lost.sum()
            np.add.at(pairs, (win, second), 1)
        details[name] = {"ids": ids, "blocs": party, "primary": (primary/cfg.draws).tolist(),
                         "win": (pairs.sum(axis=1)/cfg.draws).tolist(),
                         "winner_runner_counts": pairs.tolist(),
                         "exhaustion": float(exhausted/cfg.draws)}
    if (winners < 0).any() or not np.isfinite(margins).all():
        raise ValueError("incomplete simulation")
    return Draws(kind, avg, districts, blocs, winners, margins, details)
