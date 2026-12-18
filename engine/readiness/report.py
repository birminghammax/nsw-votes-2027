"""Render the private paired results outside Git and the public application."""
from pathlib import Path

from model.counts import require
from pass4 import review
from .lock import OUT, begin, digest, frozen
from .scenarios import CHOICES


def render():
    folder = begin("scenarios", "experiment", "identity07", "scenarios")
    path = folder / "paired.json"
    data = frozen.load(path)
    r = data["results"]
    checks = data["checks"]
    require(len({v["inputs"] for v in checks.values()}) == 3
            and {v["result"] for v in checks.values()} == {digest(r)}
            and data["availability"] == review.digest(Path("engine/availability.py")), "inputs")
    on = r["groups"].index("One Nation")
    lines = [
        "# Private all-party sensitivity | 18 December 2026",
        "",
        "**Experimental assumptions only. Do not publish or average these rows.**",
        "",
        "The same 50,000 draws and 2023 formal vote weights apply throughout. "
        "The field uses Pass 4b slots with both R1 changes. Each row assumes all five "
        "statewide surveys measured a hypothetical full ballot. This remains unverified.",
        "",
        f"One Nation polling mean {r['average']['mean'][on]:.3%}. Simulated target "
        f"{r['simulated'][on]:.3%}. Maximum absolute group reconciliation error "
        f"{r['error']:.3g} in share units. Both announcement removals kept the same "
        "numerical digest, including the paired OPV paths.",
        "",
        "Historical entry follows fitted rates. Announced entry also fixes announced candidates "
        "as standing. Expanded entry moves the remaining rates halfway to universal. "
        "The full ballot includes all 93 districts. Capacity weights covered districts by formal votes.",
        "",
        "| Entry | Mean candidates | Capacity | Unbalanced ON | Realised ON | Displaced | ON seats |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for m in frozen.SCENARIOS:
        row = r["scenarios"][m]
        old = row["choices"]["unbalanced"]
        p = row["choices"]["proportional"]
        lines.append(f"| {m} | {row['mean_field']:.2f} | {row['capacity']:.2%} | "
                     f"{old['primary'][3]:.2%} | {p['primary'][3]:.2%} | {p['lost']*100:.2f} pp | "
                     f"{p['seats'][3]:.2f} |")
    lines.extend([
        "",
        "## Alternative first choices",
        "",
        "The unbalanced comparison applies the same geography and independent dispersion "
        "without statewide reconciliation. The other rows balance first and then remove "
        "non-standing candidates. Proportional reassignment preserves remaining first-choice "
        "ratios. The two extreme tests give all displaced votes to the named bloc. "
        "They are neither behavioural estimates nor statistical bounds. OPV begins afterwards.",
        "",
        "Seats are simulated means. The last column counts draws whose majority category "
        "changed from proportional reassignment. The majority threshold is 47. "
        "Greens and One Nation majorities are grouped as other. Unrelated candidates cannot "
        "form a single party majority.",
        "",
        "| Entry | Allocation | Labor vote | Coalition vote | Labor seats | Coalition seats | "
        "ON seats | Labor majority | Coalition majority | Other majority | Hung | Changed |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for m in frozen.SCENARIOS:
        for choice in CHOICES:
            item = r["scenarios"][m]["choices"][choice]
            v, s, p = item["primary"], item["seats"], item["majority"]
            lines.append(f"| {m} | {choice} | {v[0]:.2%} | {v[1]:.2%} | "
                         f"{s[0]:.2f} | {s[1]:.2f} | {s[3]:.2f} | {p['Labor']:.3%} | "
                         f"{p['Coalition']:.3%} | {p['Greens']+p['One Nation']:.3%} | "
                         f"{p['Hung']:.3%} | {item['changed']:,} |")
    lines.extend(["", "Entry and substitution dominate the result. Obtain district-specific ballot "
                  "prompts and alternative first choices before interpreting majority frequencies.",
                  "", f"[Full private output]({folder.relative_to(OUT).as_posix()}/paired.json) "
                  f"with SHA-256 `{review.digest(path)}`.", ""])
    result = OUT / "availability.md"
    raw = "\n".join(lines).encode()
    if result.exists():
        require(result.read_bytes() == raw, "private report conflict")
    else:
        with result.open("xb") as f:
            f.write(raw)
    print(result)


if __name__ == "__main__":
    render()
