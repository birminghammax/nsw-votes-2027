from hashlib import sha256
import json

import pytest
import shapely
from shapely.geometry import box, mapping, shape

from nsw_votes.display_map import display_copy


@pytest.mark.skipif(not hasattr(shapely, "coverage_clean") or shapely.geos_version < (3, 14, 0),
                    reason="requires the optional map dependencies")
def test_display_preserves_names_source_and_shared_edges():
    features = []
    for i in range(93):
        x, y = 142 + (i % 31) / 4, -35 + (i // 31) / 4
        features.append(dict(type="Feature", properties={"name": str(i)},
                             geometry=mapping(box(x, y, x + .25, y + .25))))
    raw = json.dumps(dict(type="FeatureCollection", features=features)).encode()
    display = json.loads(display_copy(raw))
    assert display["sourceDigest"] == sha256(raw).hexdigest()
    assert [f["properties"] for f in display["features"]] == [f["properties"] for f in features]
    polygons = [shape(f["geometry"]) for f in display["features"]]
    assert shapely.coverage_is_valid(polygons)
    assert all(p.equals(shape(f["geometry"])) for p, f in zip(polygons, features, strict=True))
