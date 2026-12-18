"""Post-freeze reporting only. No updates to forecasts or fitted parameters."""
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json

import numpy as np

from model.counts import group, require
from model.replay import POLL_DAY, read
from pass4.evidence import LOCAL, source, standard, write_once
from pass4.fit import inputs, nomination_rates, pooling
from pass4.review import manifest


def entry_scores(rates, previous, ballot):
    require(len(rates) == 93 and rates.keys() == ballot.keys() and all(ballot.values()),
            "require complete, aligned ballot")
    observed = {d: int(any(group(p) == "One Nation" for p in f.values()))
                for d, f in ballot.items()}
    methods = {"historical": rates, "persistence": previous, "universal": dict.fromkeys(rates, 1)}
    return {k: float(np.mean([(v.get(d, 0)-t)**2 for d, t in observed.items()]))
            for k, v in methods.items()}


def release_score(root, ballot, released, cutoff, verified_digest):
    """Score the private entry freeze before passing a verified ballot to official_field."""
    require(date(2027, 2, 25) <= released <= cutoff < POLL_DAY[2027], "invalid ballot date")
    raw = (root/"pre-nomination.json").read_bytes()
    require(sha256(raw).hexdigest() == verified_digest, "changed entry freeze")
    before = json.loads(raw)
    require(date.fromisoformat(before["cutoff"]) < released, "late forecast")
    scores = entry_scores(before["rates"], before["last"], ballot)
    write_once(root/"nomination-score.json", dict(released=str(released), scores=scores,
               field_hash=sha256(json.dumps(ballot, sort_keys=True).encode()).hexdigest()))
    return scores


def diagnostics():
    key = sha256(json.dumps(manifest(), sort_keys=True).encode()).hexdigest()
    root = LOCAL/key
    main = json.loads((root/"main-4713.json").read_bytes())
    stages = json.loads((root/"components-4713.json").read_bytes())
    require(main["scores"]["D"] == stages["scores"]["D"], "non-reproducible replay")
    for year, records in main["scores"]["D"].items():
        groups = defaultdict(lambda: np.zeros(3))
        for b, i, n, p, t in records["calibration"]:
            label = b if b in ("Labor", "Coalition") else "Other candidates"
            groups[label] += [n, n*p, n*t]
        print(year, "candidate count, predicted and observed wins",
              {b: v.round(3).tolist() for b, v in groups.items()})
        field = read("ballot"+year)
        err = [error for d, labels in field.items()
               for p, error in zip(labels.values(), records["rows"][d]["errors"], strict=True)
               if group(p) == "One Nation"]
        if err:
            print(year, "One Nation conditional primary MAE", float(np.mean(np.abs(err))))
    _, cells, slates = inputs(2023)
    # The target list of districts is known before nominations. Do not use the
    # target party labels to construct entry probabilities.
    districts = list(main["scores"]["D"]["2023"]["rows"])
    rates = nomination_rates(districts, slates, pooling(cells))
    print("2023 entry", entry_scores(rates, slates[-1], read("ballot2023")))
    ledger = []
    for day, events in source("fields").items():
        year = next(y for y in POLL_DAY if day < str(POLL_DAY[y]))
        for d, f in events.items():
            matches = [r for r in stages["matched"].get(str(year), [])
                       if r["day"] == day and r["district"] == d]
            ledger.append(dict(day=day, district=d, comparable=standard(f), target=year,
                               observed_matches=None if year == 2027 else len(matches)))
    require(len(ledger) == 28, "register incomplete")
    print("register", write_once(root/"eligibility-review.json", ledger))
    print("entry digest", sha256((root/"pre-nomination.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    diagnostics()
