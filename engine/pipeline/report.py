"""Monday edition based exclusively on immutable Assembly publications."""
from datetime import datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
import json
import re
from collections import Counter

from .schedule import SYDNEY

TITLE = "THIS WEEK IN NSW POLLING"
OUTCOMES = ("Labor majority", "Coalition majority", "Other majority", "Hung parliament")
PARTIES = ("Labor", "Coalition", "Greens", "One Nation")
METRICS = ([f"Primary average / {name}" for name in PARTIES]
           + [f"{kind} / {name}" for kind in ("Nowcast", "Election day") for name in OUTCOMES])

# Match the public API's demonstration flags even for older JSON snapshots.
ELIGIBLE = """
    f.house='ASSEMBLY' AND f.election='2027' AND p.published_at<=now()
    AND NOT f.synthetic
    AND lower(coalesce(f.statewide->>'synthetic','')) <> 'true'
    AND lower(coalesce(f.statewide->>'demo','')) <> 'true'
    AND lower(coalesce(f.assumptions->>'synthetic','')) <> 'true'
    AND lower(coalesce(f.assumptions->>'demo','')) <> 'true'
"""
PROBABILITIES = """
    labor_majorities::numeric/draws, coalition_majorities::numeric/draws,
    other_majorities::numeric/draws, hung::numeric/draws
"""


def _percent(value):
    if value is None:
        return None
    fraction = Decimal(str(value))
    if not 0 <= fraction <= 1:
        raise ValueError("invalid report input")
    return (fraction * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def _week(q, end):
    rows = q(f"""
        SELECT DISTINCT ON (kind) kind, f.id, f.statewide->'mean'->'primary',
            {PROBABILITIES}
        FROM publications p JOIN forecasts f ON f.id=p.forecast_id
        LEFT JOIN simulations s USING(forecast_id)
        WHERE {ELIGIBLE} AND p.published_at > %s AND p.published_at <= %s
        ORDER BY kind, p.published_at DESC, f.id DESC
    """, (end - timedelta(days=7)).isoformat(), end.isoformat())
    values = {kind: (fid, primary, probs) for kind, fid, primary, *probs in rows}
    missing = (None, {}, [None]*4)
    fid, _, forecast = values.get("ELECTION_DAY", missing)
    primary = values.get("POLLING_AVERAGE", missing)[1] or {}
    nowcast = values.get("NOWCAST", missing)[2]
    series = [primary.get(name) for name in PARTIES] + nowcast + forecast
    return fid, list(map(_percent, series))


def _display(value):
    return None if value is None else f"{value}%"


def _movement(table):
    changes = {name: Decimal(row["change"].split()[0])
               for name, row in zip(OUTCOMES, table[8:], strict=True)
               if row["change"] is not None}
    if not changes:
        return ("There was no comparable election-day forecast in the previous week. "
                "The figures describe the current outlook without establishing a weekly trend.")
    largest = max(map(abs, changes.values()))
    if not largest:
        return "All election-day probabilities are unchanged at the precision shown since last week."
    leaders = [name for name, value in changes.items() if abs(value) == largest]
    if len(leaders) > 1:
        return "Several outcomes share the largest weekly movement in the election-day forecast."
    name = leaders[0]
    label = {"Other majority": "a majority for another party",
             "Hung parliament": "a hung parliament"}.get(name, f"a {name}")
    direction = "rose" if changes[name] > 0 else "fell"
    return (f"The probability of {label} {direction} over the week, recording the largest "
            "absolute change among the election-day outcomes.")


def _body(table):
    def describe(i):
        row = table[i]
        value = row["this_week"]
        if value is None:
            return "unavailable"
        if row["change"] is None:
            return value
        return f"{value} ({row['change']} since last week)"

    return f"""{TITLE}

The latest election-day forecast for the NSW Legislative Assembly puts the chance of a Labor majority at {describe(8)}. The corresponding figure for a Coalition majority is {describe(9)}. The chance of a hung parliament is {describe(11)}, while the chance of another party winning a majority is {describe(10)}.

{_movement(table)}

These figures describe how often each outcome occurred in simulations. A hung parliament means no party or Coalition holds a majority of seats. It does not establish who would form government. That would depend on negotiations about confidence and supply.

The statewide polling average for the primary vote covers these parties.
Labor — {describe(0)}
Coalition — {describe(1)}
Greens — {describe(2)}
One Nation — {describe(3)}

The average combines surveys and gives a picture of first preferences across the state. The selected parties need not account for the full vote. A shift in the average can reflect changes in the mix and weight of surveys as well as changes in voter intentions. Polls conducted at similar times can share sources of error.

The nowcast asks how seats might fall if voting took place under present conditions. Its estimated chances are as follows.
Labor majority — {describe(4)}
Coalition majority — {describe(5)}
Other majority — {describe(6)}
Hung parliament — {describe(7)}

In NSW, optional preferential voting allows voters to stop after choosing their preferred candidate. When that candidate leaves the count, a ballot without a continuing preference becomes exhausted. In close districts the number of these ballots and the choices of voters who do give further preferences can affect the result. The same statewide primary vote can therefore produce different seat totals.

The election-day forecast also allows for changes in support before polling day. The comparison table uses the latest publication of each measure in the week ending on Monday morning, Sydney time. Changes compare the displayed percentages in percentage points (pp). A missing publication or measure leaves a gap. Small movements may reflect rounding, sampling variation or simulation noise."""


def generate(q, day):
    if day.weekday():
        raise ValueError("expected Monday")
    cutoff = datetime.combine(day, time(7), SYDNEY)
    fid, current = _week(q, cutoff)
    if fid is None:
        return None
    _, last = _week(q, cutoff - timedelta(weeks=1))
    _, earlier = _week(q, cutoff - timedelta(weeks=4))
    table = []
    for name, a, b, c in zip(METRICS, current, last, earlier, strict=True):
        change = None if a is None or b is None else f"{a-b:+.1f} pp"
        table.append(dict(metric=name, this_week=_display(a), last_week=_display(b),
                          change=change, four_weeks_ago=_display(c)))
    return fid, _body(table), table


def verify(q, day, edition):
    # Re-read every input and match the entire text as well as all numeric cells.
    if not edition or generate(q, day) != edition or not 300 <= len(edition[1].split()) <= 500:
        raise ValueError("weekly report failed verification")
    # Check the prose separately from the renderer. Only current readings and
    # week-on-week changes may appear, once for each available metric.
    _, body, table = edition
    expected = Counter(row[key] for row in table for key in ("this_week", "change")
                       if row[key] is not None)
    tokens = re.findall(r"[+-]?\d+(?:\.\d+)?(?:%| pp)?", body)
    if Counter(tokens) != expected:
        raise ValueError("unsupported number in weekly report")


def publish(q, day):
    if q("SELECT id FROM weekly_reports WHERE week_start=%s AND published_at IS NOT NULL",
         day.isoformat()):
        return None
    edition = generate(q, day)
    if not edition:
        return None
    verify(q, day, edition)
    fid, body, table = edition
    q("""INSERT INTO weekly_reports(week_start,forecast_id,template_version,body,
         comparisons,verified_at,published_at) VALUES(%s,%s,'weekly-v1',%s,%s,now(),now())""",
      day.isoformat(), fid, body, json.dumps(table))
    lines = ["Measure | This week | Last week | Change | Four weeks ago"]
    lines.extend(" | ".join(v or "Unavailable" for v in row.values()) for row in table)
    return body + "\n\n" + "\n".join(lines)
