"""One-time offline export from the original, pinned Path A checkout.

Run python -B -m auto_model.freeze at the repository root with PYTHONPATH=engine.
The scheduled runner uses only the numeric inputs, never the source archive.
"""
from dataclasses import asdict
from gzip import compress
from hashlib import sha256

import numpy as np

import path_a
from ballot import controls
from model.counts import require
from pass4.fit import inputs, recruitment
from pass4.draws import stream


def export():
    path_a.run(check_only=True)
    meta, fields, ds, weights, masks, params = controls.prepare()
    prior = controls.frozen.load(controls.frozen.OUT / "pre-nomination.json")
    slates = inputs(2027)[2]
    for mode in controls.MODES:
        entry = recruitment(prior["rates"], prior["announced"], stream(controls.SEED, "entry"),
                            controls.N, mode, slates)
        require(all(np.array_equal(entry[d], masks[mode][d]) for d in ds), "changed recruitment")
    for data in fields.values():
        # Keep within-seat order and the labels used to key the regional streams.
        # Identity matching is already encoded in the two sets of candidate priors.
        del data["polls"]
        for seat in data["seats"].values():
            for i, slot in enumerate(seat["candidates"]):
                slot["id"] = str(i)
                del slot["identity"]
    raw = path_a.encode(dict(freeze=meta["freeze"], five=meta["five"], fields=fields,
                             weights=weights.tolist(), params=asdict(params), slates=slates,
                             rates=prior["rates"], announced=prior["announced"]))
    dest = path_a.DEST / "inputs-v1.json.gz"
    path_a.store(dest, compress(raw, compresslevel=9, mtime=0))
    print(dest, dest.stat().st_size, "bytes, uncompressed SHA-256", sha256(raw).hexdigest())


if __name__ == "__main__":
    export()
