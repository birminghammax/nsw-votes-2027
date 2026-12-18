"""Check reader copy against pinned evidence. Only the questionnaire weight goes to loopback."""
from datetime import date
from pathlib import Path
import json

from ballot.controls import checked
from model.counts import ROOT, require
from path_a import run
from readiness.lock import verify


def review_copy():
    run(True)
    primary = json.loads((ROOT/"pass4b/run-4713.json").read_bytes())
    t = primary["totals"]
    require((t["correct"], t["n"], round(t["brier"], 6), round(t["outside"], 6),
             round(t["raw"], 6), t["95"]["interval_score"], t["95"]["covered"],
             t["80"]["covered"], t["blocs"]) ==
            (331, 372, .166971, .148303, .351431, 11, 20, 18, 22), "historic gates")
    folder = ROOT/"opv-review"
    pins = checked(folder/"replay-manifest.json",
                   "57b0f26f219081d5bdcf0472076efed8951834ac5a243e660e60ed34c0e331e4")["files"]
    rows = []
    uniform = 0
    events = []
    for y, fold in primary["folds"].items():
        name = "scores"+y+".json"
        scores = checked(folder/name, pins[name])
        row = [int(y), fold["correct"], round(fold["brier"], 6)]
        uniform += scores["UNIFORM_SWING"]["brier"]
        for model in ("UNIFORM_SWING", "SIMPLE_AVERAGE"):
            row.extend([round(scores[model]["accuracy"]*93), round(scores[model]["brier"], 6)])
        rows.append(row)
        ballot = json.loads((folder/f"ballot{y}.json").read_bytes())
        rounds = json.loads((folder/f"rounds{y}.json").read_bytes())
        for district, records in rounds.items():
            for e in records:
                if ballot[district][e["source"]] == "Pauline Hanson's One Nation":
                    require(y in {"2019","2023"} and
                            e["pile"] == e["exhausted"]+sum(e["to"].values()), "exclusion")
                    events.append(e)
    require(rows == json.loads(Path("frontend/app/scenarios/evaluation.json").read_bytes())
            and round(uniform/4, 6) == .232809, "historical comparison")
    require((len(events), sum(e["pile"] for e in events), sum(e["exhausted"] for e in events))
            == (28, 140141, 83811), "transfer copy")
    polls = json.loads((ROOT/"reviewed-nsw.json").read_bytes())["2027"]
    weights = [((day, firm), 2**(-age/30)) for day, firm, *_ in polls
               if 0 <= (age := (date(2026,12,18)-date.fromisoformat(day)).days) <= 120]
    documented = {("2026-08-30","DemosAU"), ("2026-11-16","DemosAU")}
    fraction = sum(w for k,w in weights if k in documented)/sum(w for k,w in weights)
    require(len(weights) == 5 and round(100*fraction, 4) == 17.3921, "wording review")
    verify()
    return fraction*100


if __name__ == "__main__":
    print(review_copy())
