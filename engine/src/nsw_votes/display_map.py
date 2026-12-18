"""Create an attributed display copy only. Keep full precision in PostgreSQL."""
from hashlib import sha256
import json
from pathlib import Path

import shapely
from shapely.geometry import shape

from .official import boundaries, require


def display_copy(raw: bytes) -> bytes:
    doc = json.loads(raw)
    names = {f["properties"]["name"] for f in doc["features"]}
    original = [shape(g) for g in boundaries(raw, names).values()]
    # Node the shared edges before simplification and again after rounding.
    # Simplifying districts independently would introduce gaps in the map.
    coverage = shapely.coverage_clean(original)
    simplified = shapely.coverage_simplify(coverage, 0.001)
    drawing = shapely.coverage_clean(shapely.set_precision(simplified, 0.000001))
    require(shapely.coverage_is_valid(drawing), "invalid shared borders")
    for feature, before, after in zip(doc["features"], original, drawing, strict=True):
        require(abs(after.area / before.area - 1) < 0.005, "area changed by over 0.5%")
        require(shapely.get_num_geometries(before) == shapely.get_num_geometries(after),
                "district component count changed")
        feature["geometry"] = json.loads(shapely.to_geojson(shapely.orient_polygons(after)))
    doc["sourceDigest"] = sha256(raw).hexdigest()
    doc["changes"] = doc.get("changes", "") + " Shared borders simplified for display."
    encoded = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    boundaries(encoded, names)
    return encoded


if __name__ == "__main__":
    root = Path(".local-data")
    data = (root / "districts.geojson").read_bytes()
    provenance = json.loads((root / "boundaries-provenance.json").read_bytes())
    require(sha256(data).hexdigest() == provenance["sha256"]["districts.geojson"],
            "boundary file differs from the reviewed source")
    output = display_copy(data)
    (root / "districts.display.geojson").write_bytes(output)
    print(f"93 districts, {len(data):,} original bytes, {len(output):,} display bytes")
