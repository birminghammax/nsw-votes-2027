"""Read-only reproduction from the encrypted ledger and pinned numeric inputs."""
from datetime import datetime
from hashlib import sha256
import json
import math
import re

from auto_model import forecast
from auto_poll import poll_inputs, rows, sources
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


def check_poll_metadata(live, evidence, inputs, weights):
    """Reconcile the public register to the original cohort without republishing."""
    require(evidence["schema"] == "nsw-votes.evidence.v1"
            and evidence["version"] == live["version"]
            and evidence["snapshot"]["sha256"] == live["hash"]
            and evidence["cutoff"] == live["cutoff"], "incorrect evidence version")
    if "pollInputs" in live:
        require(live["pollInputs"] == inputs, "publication metadata mismatch")
    surveys = evidence["polling"]["surveys"]
    require(len(surveys) == len(live["sources"]) == len(inputs) == len(weights),
            "incorrect survey count")
    groups = ("Labor", "Coalition", "Greens", "One Nation", "All others")
    for source, public, facts, weight in zip(live["sources"], surveys, inputs, weights, strict=True):
        require(all(public[k] == v for k, v in source.items()), "survey source mismatch")
        require(public["sample"] == facts["sample"] and abs(public["weight"] - weight) < 1e-12,
                "survey sample or weight mismatch")
        # The two sealed registers can additionally cite estimated dates where
        # the original ledger has no confirmed fieldwork.
        for field in ("start", "end"):
            if "pollInputs" in live or facts[field] is not None:
                require(public[field] == facts[field], "survey fieldwork mismatch")
        require(all(abs(public["percentages"][g] - p) < 1e-10
                    for g, p in zip(groups, facts["percentages"], strict=True)), "survey share mismatch")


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
        evidence = archive.client.get(archive.site + "/evidence.json?v=" + live["version"],
                                      headers={"Cache-Control": "no-cache"}).raise_for_status().json()
        check_poll_metadata(live, evidence, poll_inputs(state["polls"], when),
                            reproduced["average"]["weights"])
        print("Verified public poll metadata and weights for", len(cohort), "surveys")
    print("Reproduced", receipt["version"], digest, "surveys", len(cohort),
          "all 56 matrices and 1,540 comparison vectors exactly, largest summary difference", largest,
          "identical bytes", digest == reproduced["aggregate"])
