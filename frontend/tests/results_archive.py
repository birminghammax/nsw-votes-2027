"""Reconcile the historical release against the original local CSV conversion."""
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


root = Path(__file__).resolve().parents[2]
source = root / ".local-data/2023.csv"
if sha256(source.read_bytes()).hexdigest() != "40710f7415b6148ff020eaa9ec32dd29f156412881d8183fe90b8f4de02fab0f":
    raise ValueError("Unexpected 2023 results archive")
with source.open(encoding="utf-8-sig", newline="") as stream:
    expected = Counter(
        (r["district"], r["candidate"], r["party"] or None, int(r["primary"]),
         int(r["tcp"]) if r["tcp"] else None, bool(int(r["elected"])),
         int(r["formal"]), int(r["exhausted"]))
        for r in csv.DictReader(stream)
    )
snapshot = json.loads((root / "frontend/.open-next/history.json").read_bytes())
observed = Counter(
    (d["name"], c["name"], c["party"], c["primary"], c["tcp"], c["elected"],
     r["formal"], r["exhausted"])
    for d in snapshot["data"]["districts"] for r in d["results"] for c in r["candidates"]
)
if expected != observed or expected.total() != 562:
    raise ValueError(f"Missing or changed results in {sorted({r[0] for r in (expected-observed)+(observed-expected)})}")
print(f"Matched {observed.total()} candidates and {sum(r[3] for r in observed.elements()):,} formal votes")
