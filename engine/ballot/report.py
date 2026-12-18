"""Read only a checked completed experiment. Version reports separately."""
import csv
from io import StringIO
from pathlib import Path

import numpy as np

from model.counts import ROOT, require
from pass4 import review
from pass4.evidence import write_once
from .controls import OUT, MODES, BLOCS, checked, digest, manifest
from .experiment import OUTCOMES, POLICIES, STEPS

RESULT = "8d8ee155fc11cbe69e72d0b62b409839df2d95596e20f1365a366968066f42a8"
PRIOR = "c7bf9952a2a81b162adf704a722015d3941fe887f0de8e05381220688e48bc25"
NOTES = {
    "brief": "f1193787478ea9471e4deeaf5575699525379d638ba4013b6bd3169079c59ede",
    "candidate-audit": "648722c70814d64bddad9b2515de7c7696e47688243c1e163d42bf014651e951",
    "poll-audit": "e362ccca0a0e7e653644af737d4f2070f67a32837d663d1fda20286ecce0ceb3",
}
FIELDS = ["4b", "five"]


def validate_results(result):
    path = next(p for p in (ROOT/"availability").glob("*.json") if review.digest(p) == PRIOR)
    archive = checked(path, PRIOR)
    for mode, state in result["scenarios"].items():
        old = archive["scenarios"][mode]
        x = state["five"]
        np.testing.assert_allclose(x["proportional"]["primary"], old["primary"], atol=1e-11, rtol=0)
        for name, base in [("proportional", old)] + [
                (b+"100", old["replacement_stress"]["all_"+b.lower()]) for b in BLOCS[:2]]:
            row = x[name]
            require(row["seats"] == base["seats"] and
                    row["frequency"][0] == base["labor_majority"], "prior sensitivity")
            if name != "proportional":
                t = np.array(row["comparison"]["transitions"])
                require(t[1:, 0].sum()+t[0, 1:].sum() == base["changed_majority"], "paired")
        for p in POLICIES:
            for field in FIELDS:
                a = state[field][p]
                require(abs(sum(a["seats"])-93) < 1e-10 and sum(a["frequency"]) > .999999,
                        "report totals")
                verify_pair(state[field][a["versus"]], a, a["comparison"])
            verify_pair(state["4b"][p], state["five"][p], state["returns"][p])


def verify_pair(left, right, pair):
    t = np.array(pair["transitions"])
    require(t.sum() == 50000 and t.sum()-t.trace() == pair["changed"], "transition counts")
    np.testing.assert_array_equal(t.sum(1)/50000, left["frequency"])
    np.testing.assert_array_equal(t.sum(0)/50000, right["frequency"])
    np.testing.assert_allclose(np.subtract(right["seats"], left["seats"]), pair["shift"],
                               rtol=0, atol=1e-12)
    require(abs(sum(pair["independent"].values())-pair["shift"][4]) < 1e-10, "district sum")


def top(pair):
    items = sorted(pair["districts"].items(), key=lambda x: -x[1])
    return ", ".join(f"{d} {v:.1%}" for d, v in items[:3] if v) or "None"


def path_changes(rows, bloc):
    prev = rows["proportional"]["modal"]
    text = [" / ".join(prev)]
    for step in STEPS:
        row = rows[bloc+str(step)]
        if row["modal"] != prev:
            prev = row["modal"]
            text.append(f"{' / '.join(prev)} at {step}% directed ({row['recipient']:.2%} total)")
    return ", then ".join(text) if len(text) > 1 else text[0]+", unchanged"


def table(header, rows):
    return "\n".join("| " + " | ".join(map(str, r)) + " |"
                     for r in [header, ["---"]*len(header), *rows])


def csv_text(data):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=data[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    return out.getvalue()


def records(s):
    for field in FIELDS:
        for p in POLICIES:
            for mode in MODES:
                a = s[mode][field][p]
                row = dict(entry=mode, identities=field, allocation=p,
                           displacement_pp=a["displaced"]*100, recipient_percent=None if
                           a["recipient"] is None else 100*a["recipient"], fallback=a["fallback"])
                for i, bloc in enumerate(BLOCS):
                    row[bloc+" primary %"] = 100*a["primary"][i]
                    row[bloc+" seats"] = a["seats"][i]
                    for key, v in zip(["95 low", "80 low", "80 high", "95 high"], a["intervals"][i]):
                        row[bloc+" "+key] = v
                for k, v in zip(OUTCOMES, a["frequency"]):
                    row[k+" %"] = 100*v
                pair = a["comparison"]
                row.update(reference=a["versus"], changed_outcomes=pair["changed"],
                           most_changed=top(pair))
                yield row


def render(result, notes):
    s = result["scenarios"]
    rows, contrasts, switches, detail, drivers = [], [], [], [], []
    districts = sorted(result["manifest"]["identities"])
    for m in MODES:
        x = s[m]
        r = x["4b"]["original"]
        rows.append([m, f"{r['primary'][3]:.2%}", *(f"{v:.2f}" for v in r["seats"]),
                     *(f"{r['frequency'][j]:.3%}" for j in (0, 1, 3, 4))])
        variables = []
        for p in POLICIES[:2]:
            a, b = [x[f][p] for f in FIELDS]
            u, v = [100*t["frequency"][0] for t in (a,b)]
            variables.append(np.array([a["seats"][4], b["seats"][4], b["seats"][4]-a["seats"][4],
                                      u, v, v-u]))
            contrasts.append([m,p,*(f"{n:.2f}" for n in variables[-1]), x["returns"][p]["changed"]])
            changes = x["returns"][p]["independent"]
            local = [changes[d] for d in districts]
            rest = sum(changes.values()) - sum(local)
            drivers.append([m, p, *(f"{100*v:+.2f}" for v in local), f"{rest:+.3f}"])
        contrasts.append([m,"change",*(f"{n:+.2f}" for n in variables[1]-variables[0]), ""])
        for f in FIELDS:
            switches.append([m, f, *(path_changes(x[f], b) for b in BLOCS[:2])])
            for p in POLICIES:
                a = x[f][p]
                pair = a["comparison"]
                detail.append([m, f, p, "-" if a["recipient"] is None else f"{a['recipient']:.2%}",
                    *(f"{a['frequency'][i]:.3%}" for i in [0,1,4]),
                    pair["changed"], top(pair)])
    parts = ["# NSW Assembly 2027 | The path to 47",
        "**Private research only.** Election-day simulations using the 18 December 2026 snapshot. "
        "Each row is a separate assumption. Mean seats are followed by majority or hung frequencies.",
        "## Frozen Pass 4b",
        table(["Entry","ON vote","Labor","Coalition","Greens","ON","Ind.","Others","Labor %","Coal. %","ON %","Hung %"], rows),
        "ON means One Nation. Historical uses past recruitment rates. Announced also fixes announced "
        "candidates as standing. Expanded moves remaining rates halfway to full entry. Full means "
        "all 93 districts. The original four rows retain the old statewide mismatch.",
        notes["brief"], "## How much support can reach a ballot?",
        "The polling mean of [POLL] becomes [NORMALISED] after drawing and normalising statewide shares. "
        "Capacity is the fraction of 2023 formal votes in districts with a candidate. Below target is "
        "the share of draws where even winning every such vote would fall short. A feasible total "
        "does not establish that local support would reach it.",
        table(["Entry","Mean contests","Capacity","Below poll","Below target","4b balanced ON","Five balanced ON","Five displaced (pp)"],
              [[m,f"{s[m]['contests']:.2f}", f"{s[m]['capacity']:.2%}",f"{s[m]['below_poll']:.2%}",
                f"{s[m]['infeasible']:.2%}", *(f"{s[m][f]['proportional']['primary'][3]:.2%}" for f in FIELDS),
                f"{100*s[m]['five']['proportional']['displaced']:.2f}"] for m in MODES]),
        "## Separating recognition from vote accounting",
        "Five adds the five identities to 4b. Original and proportional both replace missing votes "
        "proportionally. Only the latter balances statewide shares first. Differences run from 4b to "
        "five. The change row subtracts original from balanced. In the difference columns it measures "
        "the interaction. Swaps count draws with a different majority or hung outcome when identities change.",
        table(["Entry","Accounting","Ind. 4b","Ind. five","Diff seats","Labor % 4b","Labor % five","Diff pp","Swaps"], contrasts),
        "## Which districts account for the independent gains?",
        "Each named column shows the change in independent win frequency in percentage points "
        "after adding the five identities. Divide by 100 to convert each to expected seats. "
        "The final column gives the combined change in expected seats outside those districts. "
        "Statewide balancing can change outcomes there even with an unchanged local candidate list.",
        table(["Entry","Accounting", *districts, "Other 88 seats"], drivers),
        "## Where the most frequent result changes",
        "Start at proportional replacement. Each column runs separately. Only changes at tested steps "
        "are listed. The total includes the recipient's share of the proportional remainder.",
        table(["Entry","Field","Towards Labor","Towards Coalition"], switches),
        notes["candidate-audit"], notes["poll-audit"],
        "## Reproduction and interpretation",
        "Run `.venv/Scripts/python.exe -B engine/ballot_decision.py` at the project root. "
        "The [80-row summary](summary.csv) includes votes, expected seats and inclusive central 80% "
        "and 95% seat intervals from the inverse empirical CDF. [Complete results](../results.json) "
        "include directional transitions, all districts, input identifiers and winner digests. "
        "Rows and columns of transition matrices use the outcomes list in that file.",
        "Within each entry assumption the paired 50,000 draws use seed 4713 with identical statewide draws, recruitment, regions, "
        "ordered candidate slots, voting rules and exhaustion. Identity changes affect the primary "
        "starting point. When balancing, a local change can also affect statewide scaling. "
        "Independents and others share one polling residual and neither aggregate can form a majority. "
        "All frequencies here use simulated winners. The integrated candidate probabilities used "
        "for historical scoring are a separate estimator. No observed wins need not mean impossibility.",
        "Five poll groups are balanced before removal with 2023 formal vote weights. Maximum absolute "
        f"error was {max(result['errors'].values()):.3g} in share units. The [R1] unbalanced One Nation "
        "result from the separate R1 experiment uses different geography and dispersion and is excluded. "
        "Displacement in original rows is measured against the corresponding unbalanced universal vote. "
        "Stress rows use the balanced full vote. A zero recipient pool splits directed support equally "
        "within that bloc. The CSV counts affected district draws with positive displacement, including "
        "single-candidate blocs. A blank recipient percentage means no directed test or no displacement.",
        "## Paired outcomes and sensitive districts",
        "Changes count different majority or hung categories out of 50,000 draws. Proportional compares "
        "with original. Directed tests compare with proportional for the same identities and entry. "
        "District percentages count a different winning bloc. Original is its own reference. "
        "One Nation majorities appear separately in the opening table and CSV.",
        table(["Entry","Field","Allocation","Recipient","Labor","Coalition","Hung","Changes","Highest switch rates"],detail)]
    return "\n\n".join(parts)+"\n"


def save(path, text):
    data = text.encode()
    if path.exists():
        require(path.read_bytes() == data, "report drift")
    else:
        with path.open("xb") as f:
            f.write(data)
    return review.digest(path)


def main():
    folder = OUT / digest(manifest())
    result = checked(folder/"results.json", RESULT)
    validate_results(result)
    notes = {}
    for k, v in NOTES.items():
        p = OUT / (k+".md")
        require(review.digest(p) == v, "changed evidence "+k)
        notes[k] = p.read_text(encoding="utf-8")
    record = dict(result=RESULT, sources=NOTES, availability=PRIOR, report=review.digest(Path(__file__)),
                  runner=review.digest(Path("engine/ballot_decision.py")))
    dst = folder / digest(record)
    dst.mkdir(exist_ok=True)
    record["csv"] = save(dst/"summary.csv", csv_text(list(records(result["scenarios"]))))
    record["markdown"] = save(dst/"report.md", render(result, notes))
    write_once(dst/"manifest.json", record)
    print(dst/"report.md")


if __name__ == "__main__":
    main()
