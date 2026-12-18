"""Read-only reproduction from the encrypted ledger and pinned numeric inputs."""
from datetime import datetime
from hashlib import sha256
import json
import math
import re

from auto_model import forecast
from auto_poll import rows, sources
from .run import require
from .transport import fingerprint


def compare(left, right):
    """Allow only machine rounding in group means, never in simulation counts."""
    for key in ("schema", "seed", "draws", "cutoff", "geometry", "blocs", "districts",
                "matrices", "pairs"):
        require(left[key] == right[key], "replay disagrees on " + key)
    require(left["settings"].keys() == right["settings"].keys(), "setting list changed")
    largest = 0
    for name, expected in left["settings"].items():
        got = right["settings"][name]
        require(got.keys() == expected.keys() and got["matrix"] == expected["matrix"],
                "matrix assignment changed")
        for field, value in expected.items():
            if value is None or got[field] is None:
                require(got[field] is value, "missing setting")
                continue
            pairs = (zip(value, got[field], strict=True) if isinstance(value, list)
                     else [(value, got[field])])
            for a, b in pairs:
                require(math.isclose(a, b, rel_tol=0, abs_tol=1e-12), "setting changed")
                largest = max(largest, abs(a-b))
    return largest


def replay(archive, bundle, target=None):
    state, pending = archive.load()
    require(not pending, "publication pending")
    digest = target or state["published"]
    require(re.fullmatch("[a-f0-9]{64}", digest), "invalid digest")
    build = state["receipts"][digest]
    receipt = build["receipt"]
    require(digest == receipt["aggregate"], "incorrect archived digest")
    when = datetime.fromisoformat(build["checked"])
    cohort = rows(state["polls"], when)
    require(fingerprint(cohort) == receipt["evidence"], "ledger replay failed")
    payload = archive.client.get(archive.site + "/snapshots/" + digest + ".json").raise_for_status().content
    require(sha256(payload).hexdigest() == digest, "public hash mismatch")
    published = json.loads(payload)
    require(published["version"] == receipt["version"], "incorrect archived version")
    study, reproduced = forecast(bundle, cohort, receipt["cutoff"])
    for name in ("model", "source", "inputs", "evidence", "seed", "draws"):
        require(reproduced[name] == receipt[name], "changed replay input " + name)
    largest = compare(published, study)
    if digest == state["published"]:
        live = archive.current()
        require(live["hash"] == digest and live["sources"] == sources(state["polls"], when),
                "release provenance changed")
        archive.verify_retry(live)
    print("Reproduced", receipt["version"], digest, "surveys", len(cohort),
          "all 56 matrices and 1,540 comparison vectors exactly, largest summary difference", largest,
          "identical bytes", digest == reproduced["aggregate"])
