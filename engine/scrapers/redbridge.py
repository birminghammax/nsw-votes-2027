"""Read a local RedBridge NSW Assembly snapshot PDF. No network or database."""
import argparse
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re

from nsw_votes.polls import assess
from .base import Document, LayoutError


MONTHS = ("january february march april may june july august september october "
          "november december").split()
DAYS = "monday tuesday wednesday thursday friday saturday sunday".split()
NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve".split()
HEADER = "laborcoalitiongreensotherpartieslabor2ppandcandidates"


def _compact(text):
    # pdfplumber can join words, or split a month name across lines.
    return re.sub(r"\s+", "", re.sub(r"(?<=[A-Za-z])-\s*\n", "", text)).lower()


def _one(pattern, text):
    matches = list(re.finditer(pattern, text))
    if len(matches) != 1:
        raise LayoutError("missing or ambiguous RedBridge disclosure")
    return matches[0].groups()


def _dates(lines, method):
    day, month, year = _one(r"^(\d{1,2})([a-z]+),(\d{4})$", _compact(lines[2]))
    cover = date(int(year), MONTHS.index(month) + 1, int(day))
    weekday, first, m1, weekday2, last, m2 = _one(
        r"conductedbetween([a-z]+)(\d{1,2})([a-z]+?)and([a-z]+)(\d{1,2})([a-z]+)\.", method)
    start = date(cover.year, MONTHS.index(m1) + 1, int(first))
    end = date(cover.year, MONTHS.index(m2) + 1, int(last))
    if (not start <= end <= cover or DAYS[start.weekday()] != weekday
            or DAYS[end.weekday()] != weekday2):
        raise LayoutError("inconsistent RedBridge dates")
    return start, end


def _totals(lines):
    # Two different breakdowns must repeat the same statewide row. Ignore
    # all later performance tables, even when they also say 'All voters'.
    tables = [i for i, line in enumerate(lines) if re.match(r"table\d+:", _compact(line))]
    rows = []
    for n, dimension in enumerate(("location", "demographic"), 1):
        section = lines[tables[n - 1]:tables[n] if len(tables) > n else None]
        title = f"table{n}:voteintentionforthenswlegislativeassembly,by{dimension}"
        if not _compact(section[0]).startswith(title):
            raise LayoutError("unexpected Assembly table")
        index, = [i for i, line in enumerate(section) if _compact(line).startswith("allvoters")]
        header = _compact("\n".join(section[1:index]))
        if not header.endswith(HEADER) or "labor" in header[:-len(HEADER)]:
            raise LayoutError("unexpected RedBridge columns")
        number = r"(\d{1,3}(?:\.\d{1,2})?)"
        fields = _one(r"^all\s*voters\s+" + r"\s+".join([number] * 5) + "$",
                      section[index].lower())
        rows.append([Decimal(v) for v in fields])
    if rows[0] != rows[1]:
        raise LayoutError("statewide figures disagree")
    return rows[0]


def _extract(doc):
    if doc.media_type != "application/pdf" or not re.fullmatch(
        r"https://redbridgegroup\.com\.au/wp-content/uploads/\d{4}/(?:0[1-9]|1[0-2])/"
        r"NSW-state-vote-intention(?:-\d+)?\.pdf", doc.url
    ):
        raise LayoutError("expected RedBridge NSW PDF citation")
    lines = [s.strip() for s in doc.text.splitlines() if s.strip()]
    if (_compact(lines[0]) != "nswstatevoteintention"
            or _compact(lines[1]) != "aredbridgestatepublicopinionsnapshot"):
        raise LayoutError("unexpected report title")
    begin, = [i for i, line in enumerate(lines) if _compact(line) == "methodology"]
    stop = next(i for i in range(begin + 1, len(lines)) if _compact(lines[i]) == "statevoteintention")
    method = _compact("\n".join(lines[begin:stop]))
    start, end = _dates(lines, method)
    sample, = _one(r"sampleofn=(\d{1,3}(?:,\d{3})+|\d+)nswvotersaged18andolder", method)
    effective, = _one(r"effectivesamplesizeof(\d+)\.", method)
    excluded, = _one(r"leanermadeup([a-z]+|\d+)percentofthesample,andwereexcludedfrom"
                     r"publishedvoteintentionfigures\.", method)
    undecided = int(excluded) if excluded.isdigit() else NUMBERS.index(excluded)
    if ("recruitedoveronlinepanel" not in method or "rimweightingwasused" not in method
            or "undecidedrespondentswereaskedaleanerquestion" not in method):
        raise LayoutError("review changed survey methodology")
    sample = int(sample.replace(",", ""))
    if not 0 < int(effective) <= sample or undecided >= 100:
        raise LayoutError("inconsistent sample or exclusions")
    labor, coalition, greens, others, tpp = _totals(lines)
    # Only Labor's 2PP is printed. Its complement is not a primary vote.
    row = dict(pollster="RedBridge", scope="NSW_STATE", house="ASSEMBLY", url=doc.url,
               field_start=start.isoformat(), field_end=end.isoformat(),
               sample_size=sample, effective_size=int(effective), mode="online",
               population="NSW voters aged 18+", weighting="Rim weighting",
               questionnaire="RedBridge NSW Assembly first preference",
               undecided_method="Include leaners, exclude remaining non-responses",
               wave_id=f"redbridge-nsw-assembly-{start}-{end}",
               estimates={"primary": {"Labor": float(labor), "Coalition": float(coalition),
                                      "Greens": float(greens), "Others": float(others)},
                          "2pp": {"Labor": float(tpp), "Coalition": float(100 - tpp)},
                          "undecided": {"Undecided": undecided}})
    # The cover date does not establish the actual publication timestamp.
    tier, reason, evidence = assess(row)
    if tier != "PROVISIONAL" or not evidence:
        raise LayoutError(reason)
    return row


def read_snapshot(doc):
    try:
        return _extract(doc)
    except LayoutError:
        raise
    except (ValueError, IndexError, StopIteration) as exc:
        raise LayoutError("unrecognised RedBridge NSW layout") from exc


if __name__ == "__main__":
    from .http import decode, LIMIT

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--url", required=True, help="Original PDF citation, never fetched")
    args = parser.parse_args()
    with args.file.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT or not raw.startswith(b"%PDF-"):
        parser.error("expected a PDF within the collector size limit")
    mime = "application/pdf"
    print(json.dumps(read_snapshot(Document(args.url, raw, mime, decode(raw, mime))), indent=2))
