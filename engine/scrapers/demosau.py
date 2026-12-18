"""Convert a local DemosAU NSW chart to one provisional Assembly poll."""
import argparse
from datetime import date
import json
from pathlib import Path
import re

from bs4 import BeautifulSoup

from nsw_votes.ingest import unique_keys
from nsw_votes.polls import assess
from .base import Document, LayoutError


def _points(value):
    if type(value) not in (int, float) or not 0 <= value <= 100:
        raise LayoutError("missing or invalid percentage")
    return value


def _series(rows, key):
    pairs = [(row["party"], _points(row[key])) for row in rows]
    return unique_keys(pairs)


def _extract(doc):
    if doc.media_type != "text/html" or not re.fullmatch(
        r"https://demosau\.com/wp-content/uploads/DemosAU/nsw-poll-[a-z]+-\d{4}\.html", doc.url
    ):
        raise LayoutError("expected a DemosAU NSW chart URL and HTML")
    page = BeautifulSoup(doc.text, "html.parser")
    heading, = page.select("h1")
    script, = page.select("script#poll-data")
    if script.get("type") != "application/json" or script.has_attr("src"):
        raise LayoutError("expected embedded poll JSON")
    data = json.loads(script.string, object_pairs_hook=unique_keys)
    survey, = data["survey"]
    start = date.fromisoformat(survey["fieldwork_start"])
    end = date.fromisoformat(survey["fieldwork_end"])
    month = ("January February March April May June July August September October "
             "November December").split()[end.month - 1]
    if (heading.get_text(" ", strip=True) != f"NSW State Poll {month} {end.year}"
            or not doc.url.endswith(f"-{month[:3].lower()}-{end.year}.html")):
        raise LayoutError("state or release month mismatch")

    # Never use the first question or subgroup by position. The same file
    # contains Legislative Council, leadership and demographic series.
    group, = [g for g in data["groups"] if g["group"] == "total"]
    question, = [q for q in data["questions"] if q["question"] == "vi"]
    if (group["label"] != "NSW" or group["dimension"] != "total"
            or question["kind"] != "vote" or question["title"] != "State voting intention"):
        raise LayoutError("not statewide Assembly voting intention")
    values = data["results"]["vi"]["total"]
    options = [o for o in data["options"] if o["question"] == "vi"]
    positions = [o["pos"] for o in options]
    if (not isinstance(values, list) or any(type(p) is not int for p in positions)
            or sorted(positions) != list(range(1, len(values) + 1))):
        raise LayoutError("ambiguous ballot options")
    primary = {}
    undecided = None
    for option in options:
        label = option["option"]
        value = _points(values[option["pos"] - 1])
        if option["role"] == "p" and label not in primary:
            primary[label] = value
        elif option["role"] == "dkx" and label == "Don't know" and undecided is None:
            undecided = value
        else:
            raise LayoutError("unexpected or duplicate option")
    meta, = [m for m in data["vote_meta"] if m["question"] == "vi"]
    if (set(primary) != {"Labor", "Coalition", "One Nation", "Greens", "Other"}
            or sum(primary.values()) != 100 or primary != _series(data["vote"], "pv")
            or undecided != _points(meta["dk"])):
        raise LayoutError("primary vote or undecided figures disagree")
    pair = _series(data["tpp"], "tpp")
    total, = [r for r in data["tpp_groups"] if r["group"] == "total"]
    if pair != {"Labor": _points(total["labor"]), "Coalition": _points(total["lnp"])}:
        raise LayoutError("two-party totals disagree")
    primary["Others"] = primary.pop("Other")
    # The chart supplies fieldwork dates, not an exact publication timestamp.
    # Keep the separate undecided denominator out of the decided-vote total.
    row = dict(pollster="DemosAU", scope="NSW_STATE", house="ASSEMBLY", url=doc.url,
               field_start=start.isoformat(), field_end=end.isoformat(),
               sample_size=survey["sample_size"], effective_size=survey["effective_sample_size"],
               wave_id=f"demosau-nsw-assembly-{start}-{end}",
               questionnaire="DemosAU NSW state voting intention",
               estimates={"primary": primary, "2pp": pair, "undecided": {"Undecided": undecided}})
    tier, reason, evidence = assess(row)
    if not evidence or tier != "PROVISIONAL":
        raise LayoutError(reason)
    if not row["effective_size"] or not row["sample_size"] or row["effective_size"] > row["sample_size"]:
        raise LayoutError("inconsistent sample sizes")
    return row


def read_chart(doc):
    try:
        return _extract(doc)
    except LayoutError:
        raise
    except (KeyError, TypeError, ValueError, IndexError, AttributeError, RecursionError) as exc:
        raise LayoutError("unrecognised DemosAU NSW chart") from exc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--url", required=True, help="Original chart citation, never fetched")
    args = parser.parse_args()
    raw = args.file.read_bytes()
    print(json.dumps(read_chart(Document(args.url, raw, "text/html", raw.decode("utf-8-sig"))),
                     indent=2))
