"""Check the original bytes without invoking any preparation or archive writer."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import verify_pass4b as frozen
from model.counts import ROOT, require
from model.replay import CFG
from pass4 import review
from pass4.evidence import write_once

FREEZE = "cb74b1e750f5d4c1d1ad0eb08dd70188f3de2e36364faf18e3c0409bf38f9e42"
PROTOCOL = "befccb7b38f47229bae8c3c7155ca927f291b122dbca7abe3b2328ed3f6bd9ce"
OUT = ROOT / "readiness"
DECISION = Path("docs/readiness-protocol.md")


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def verify():
    seal = frozen.OUT / "freeze.json"
    require(review.digest(seal) == FREEZE, "Pass 4b freeze changed")
    record = frozen.load(seal)
    for name, expected in record["hashes"].items():
        require(review.digest(frozen.OUT / name) == expected, f"Pass 4b archive changed {name}")
    files = frozen.inventory()
    require(json.loads(json.dumps(files)) == frozen.load(frozen.OUT / "inputs.json"),
            "Pass 4b model, inputs or environment changed")
    require(CFG.draws == 50000 and record["seeds"] == list(review.SEEDS)
            and CFG.seed == 4713 and len(files["parameters"]) == 5, "configuration")
    require(review.digest(DECISION) == PROTOCOL, "R1 protocol changed")
    return record["hashes"]


def begin(name, *scripts):
    verify()
    sys.addaudithook(review.guard)
    sources = {p: review.digest(Path("engine/readiness") / (p + ".py"))
               for p in ("lock", *scripts)}
    manifest = dict(sources=sources, protocol=PROTOCOL, parent=FREEZE)
    folder = OUT / name / digest(manifest)
    write_once(folder / "manifest.json", manifest)
    print(folder, flush=True)
    return folder


if __name__ == "__main__":
    print(len(verify()) + 1, "Pass 4b files, inventory and protocol verified")
    write_once(OUT / "protocol.json", dict(parent=FREEZE, protocol=PROTOCOL))
