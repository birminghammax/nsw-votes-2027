"""One-time seed of the encrypted archive and exact existing public snapshot."""
import json
import os
from datetime import datetime
from pathlib import Path

from auto_model import benchmark, polling_average
from auto_poll import rows, seed, sources
from pipeline.schedule import SYDNEY
from .transport import Archive, encode, fingerprint


def mean(average):
    order = ["Labor", "Coalition", "Greens", "One Nation", "Rest"]
    return [average["mean"][average["groups"].index(k)] for k in order]


def initialise(archive, root: Path):
    old, pending = archive.load()
    raw = json.loads((root / "reviewed-nsw.json").read_bytes())["2027"]
    if fingerprint(raw) != "09c9113a034fb666af94891224f16d2672ca517701e517687f4c020b074dc23e":
        raise ValueError("benchmark evidence mismatch")
    frozen = benchmark(root / "path-a" / "aggregate.json")
    polls = seed(raw)
    at = datetime(2026, 12, 18, 23, 59, tzinfo=SYDNEY)
    average = polling_average(rows(polls, at), frozen["cutoff"])
    initial = dict(polls=polls, slot=None, waiting=None, published=fingerprint(frozen))
    if pending or archive.current() or (old and old != initial):
        raise ValueError("archive already initialised")
    if not old:
        archive.save(initial)
    release = archive.publish(None, dict(
        checked=None, updated=frozen["cutoff"], partial=False, aggregate=encode(frozen).decode(),
        sources=sources(polls, at), average=mean(average)))
    archive.verify_retry(release, pages=False)
    archive.request("/confirm", {"id": release["id"]})
    if archive.load() != (initial, None) or archive.current() != release:
        raise ValueError("archive readback mismatch")
    print("Verified original release", release["version"], release["hash"])


if __name__ == "__main__":
    initialise(Archive(os.environ["PATH_A_KEY"]), Path(".local-data"))
