"""Read Resolve's own column in its local 2023 NSW comparison PDF."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re

from nsw_votes.polls import assess
from .base import Document, LayoutError


URL = ("https://resolvestrategic.com/__static/778c380de8275a56b0a468d6d4ca91f2/"
       "nswelection-2023-accuracy-88-count.pdf")
HEADER = "Essential” Roy Morgan Resolve Freshwater Newspoll-YouGov Election 2023*"
DATES = "(12 Sep) (10-14 Mar) (14-19 Mar) (19-21 Mar) (18-23 Mar) (25 Mar)"
VALUE = r"(\d{1,3}\.\d)%"
PAIR = VALUE + r" \((\d{1,3})%\)"
RESULT = r"\d{1,3}\.\d% \(\d{1,3}%\)"


def _match(pattern, line):
    match = re.fullmatch(pattern, line)
    if not match:
        raise LayoutError("unexpected Resolve table layout")
    return match.groups()


def read_snapshot(doc):
    if doc.media_type != "application/pdf" or doc.url not in (URL, URL + "?dl=1"):
        raise LayoutError("expected Resolve NSW 2023 comparison PDF")
    lines = [line.strip() for line in doc.text.splitlines() if line.strip()]
    if (lines[:1] != ["NSW 2023 Vote & Polling Results"]
            or lines.count("PRIMARY VOTE") != 1
            or lines.count("TPP VOTE (Optional Preferences)") != 1):
        raise LayoutError("missing or ambiguous NSW comparison")
    i = lines.index("PRIMARY VOTE")
    table = lines[i-1:i+18]
    # The one reviewed release has identical fieldwork in both sections.
    if (len(table) != 19
            or table[:3] != [HEADER.replace("Resolve", "Resolve~"), "PRIMARY VOTE", DATES]
            or table[9:12] != [HEADER, "TPP VOTE (Optional Preferences)", DATES]
            or table[17] != "Collection Method On-line SMS On-line / CATI On-line On-line"
            or not table[18].startswith("* With 88% counted.")):
        raise LayoutError("unexpected Resolve columns, dates or method")

    # In pdfplumber's text, merged cells occupy a separate line between
    # Independents and Others. Only Resolve and the election split those votes.
    _match(r"\d+% \d+% \d+% \d+%", table[7])
    primary = {}
    for index, party in enumerate(("Coalition", "Labor", "Greens"), 3):
        pattern = party + r" \d+% \d+% " + PAIR + r" \d+% \d+% " + RESULT
        primary[party] = _match(pattern, table[index])
    primary["Independents"] = _match("Independents " + PAIR + " " + RESULT + r" \d+\.\d%", table[6])
    primary["Others"] = _match("Others " + PAIR + " " + RESULT + r" \(\d+%\)", table[8])
    for value, rounded in primary.values():
        if Decimal(value).quantize(Decimal(1), rounding=ROUND_HALF_UP) != int(rounded):
            raise LayoutError("inconsistent Resolve primary rounding")

    # The first firm's merged N/A leaves Resolve second among numeric cells.
    tpp = {}
    for label, line in zip(("Coalition ", "Labor N/A "), table[12:14]):
        value, = _match(label + r"\d+\.\d% " + VALUE + r"(?: \d+\.\d%){3}", line)
        tpp[label.split()[0]] = float(value)
    sample, = _match(r"Published Sample Size \(n\) [\d,]+ [\d,]+ (\d{1,3}(?:,\d{3})*) [\d,]+ [\d,]+",
                     table[15])
    row = dict(pollster="Resolve", scope="NSW_STATE", house="ASSEMBLY", url=doc.url,
               field_start="2023-03-14", field_end="2023-03-19", mode="online / CATI",
               wave_id="resolve-nsw-assembly-2023-03-14-2023-03-19",
               sample_size=int(sample.replace(",", "")),
               estimates={"primary": {k: float(v) for k, (v, _) in primary.items()}, "2pp": tpp})
    tier, reason, evidence = assess(row)
    if tier != "PROVISIONAL" or not evidence:
        raise LayoutError(reason)
    return row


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
