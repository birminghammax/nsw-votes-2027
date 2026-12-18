"""Write a private, replayable local run. Never replace an existing directory."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import platform

import numpy as np

from . import Config, instant, polling_average
from .simulation import simulate


def save(snapshot, output, kind):
    raw = snapshot.read_bytes()
    data = json.loads(raw)
    cfg = Config(**data.get("config", {}))
    if kind == "POLLING_AVERAGE":
        groups = data["groups"] if "groups" in data else sorted(data["prior"])
        summary = polling_average(data["polls"], groups, instant(data["as_of"]), cfg)
        run = None
    else:
        run = simulate(data, kind, cfg)
        summary = dict(kind=kind, average=run.average, districts=run.districts,
                       blocs=run.blocs, seats=run.seats, **run.road())
    output.mkdir(parents=True, exist_ok=False)
    (output/"inputs.json").write_bytes(raw)
    (output/"summary.json").write_text(json.dumps(summary, allow_nan=False), encoding="utf-8")
    if run:
        np.savez_compressed(output/"draws.npz", winners=run.winners, margins=run.margins)
    manifest = dict(version="3.0", kind=kind, config=asdict(cfg),
                    python=platform.python_version(), numpy=np.__version__,
                    code={p.name: sha256(p.read_bytes()).hexdigest()
                          for p in Path(__file__).parent.glob("*.py")},
                    files={p.name: sha256(p.read_bytes()).hexdigest() for p in output.iterdir()})
    (output/"manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False),
                                        encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("kind", choices=["POLLING_AVERAGE", "NOWCAST", "ELECTION_DAY"])
    save(**vars(parser.parse_args()))
