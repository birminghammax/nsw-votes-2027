"""Public-checkout tests use small artificial draws, never research archives."""
import numpy as np
import pytest

import path_a as export


def test_winning_bloc_pair_is_not_marginal_difference():
    # Seat 47 is decisive. Reverse its draws, keeping both marginal rates exactly fixed.
    a = np.full((93, 4), 4, dtype=np.int8)
    a[:46] = 0
    a[46] = [0, 0, 1, 1]
    b = a[:, ::-1]
    left = (a, export.exp.seat_counts(a)[1])
    right = (b, export.exp.seat_counts(b)[1])
    assert left[1].tolist() == [0, 0, 4, 4]
    assert right[1].tolist() == [4, 4, 0, 0]
    expected = [0]*46 + [4] + [0]*46 + [4]
    assert export.changes(left, right) == export.changes(right, left) == expected
    assert export.changes(left, left) == [0]*94
    with pytest.raises(ValueError, match="unaligned"):
        export.changes(left, (b[:, :3], right[1]))


def test_triangular_pair_order_exhaustively():
    order = [(i, j) for j in range(56) for i in range(j)]
    assert len(order) == 1540
    for x in range(56):
        for y in range(56):
            assert export.lookup(order, x, y) == ([0]*94 if x == y else (min(x, y), max(x, y)))


def test_reconcile_and_reject_unsupported_counts(monkeypatch):
    monkeypatch.setattr(export, "N", 4)
    winners = np.full((93, 4), 4, dtype=np.int8)
    winners[:47, 0] = 0
    winners[:47, 1] = 3
    winners[:47, 2] = 2
    winners[:46, 3] = 1
    state = winners, *export.exp.seat_counts(winners)
    entry = winners == 3
    present = np.ones((93, 6), dtype=bool)
    row = dict(seats=[47/4, 46/4, 47/4, 47/4, 185/4, 0],
               frequency=[.25, 0, .25, .25, .25],
               intervals=[[0, 0, 47, 47], [0, 0, 46, 46], [0, 0, 47, 47],
                          [0, 0, 47, 47], [46, 46, 47, 47], [0, 0, 0, 0]])
    record = export.aggregate(state, row, entry, present)
    assert record["wins"][46] == [1, 0, 1, 1, 1, 0]
    assert record["entry"] == [1]*47 + [0]*46
    assert record["outcomes"] == [1, 0, 1, 1, 1]
    with pytest.raises(ValueError, match="absent"):
        export.aggregate(state, row, ~entry, present)
    with pytest.raises(ValueError, match="dimensions"):
        export.aggregate(state, row, entry[:-1], present)
    for field in ("seats", "frequency", "intervals"):
        with pytest.raises(ValueError):
            export.aggregate(state, dict(row, **{field: []}), entry, present)
    present[0, 0] = False
    with pytest.raises(ValueError, match="district totals"):
        export.aggregate(state, row, entry, present)


def test_geometry_join_is_exact_and_bloc_ordered():
    slots = {"candidates": [{"party": p} for p in ["Nationals", "Liberal", "One Nation"]]}
    data = {"seats": {"A B": slots}}
    assert export.districts(data, ["A B"]) == [
        dict(name="A B", id="a-b", present=[False, True, False, True, False, False])]
    with pytest.raises(ValueError, match="differ"):
        export.districts(data, ["X"])
    data["seats"]["A-B"] = slots
    with pytest.raises(ValueError, match="duplicate"):
        export.districts(data, ["A B", "A-B"])
    slots["candidates"].append({"party": "Unmapped"})
    with pytest.raises(ValueError, match="unknown"):
        export.districts(data, ["A B", "A-B"])


def test_replacement_endpoints_and_missing_values():
    item = dict(capacity=1-1e-16, contests=93)
    row = dict(recipient=None, primary=[0, 0, 0, 0, 0, 1], displaced=0)
    result = export.setting(2, "full", "Coalition100", item, row, 0)
    assert result["recipient"] is None and result["capacity"] == 1
    with pytest.raises(ValueError, match="recipient"):
        export.setting(2, "expanded", "Labor25", item, row, 0)
    row.update(recipient=1+1e-15, displaced=.1)
    assert export.setting(2, "expanded", "Labor100", item, row, .1)["recipient"] == 1
    row.update(recipient=.99)
    with pytest.raises(ValueError, match="complete"):
        export.setting(2, "expanded", "Labor100", item, row, .1)


def test_snapshot_write_is_deterministic_and_immutable(tmp_path):
    path = tmp_path / "sample.json"
    for obj in ({"b": 1, "a": None}, {"a": None, "b": 1}):
        export.store(path, export.encode(obj))
    with pytest.raises(ValueError, match="differs"):
        export.store(path, export.encode({}))
    with pytest.raises(ValueError):
        export.encode({"n": float("nan")})
    assert path.read_bytes() == b'{"a":null,"b":1}'


def test_receipt_rejects_changed_snapshot_or_source(tmp_path, monkeypatch):
    fake = dict(manifest={"test": True}, errors={"test": 0})
    monkeypatch.setattr(export, "DEST", tmp_path)
    monkeypatch.setattr(export, "evidence", lambda: (fake, []))
    monkeypatch.setattr(export, "replay", lambda *args: {"test": True})
    monkeypatch.setattr(export, "verify", lambda: None)
    export.run(False)
    export.run(True)
    fake["manifest"]["test"] = False
    with pytest.raises(ValueError, match="snapshot mismatch"):
        export.run(True)
    fake["manifest"]["test"] = True
    (tmp_path/"aggregate.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="snapshot mismatch"):
        export.run(True)


def test_inputs_must_stay_fixed_during_replay(tmp_path, monkeypatch):
    evidence = iter([({"manifest": {}, "errors": {}}, ["A"]), ({}, ["B"])])
    monkeypatch.setattr(export, "DEST", tmp_path)
    monkeypatch.setattr(export, "evidence", lambda: next(evidence))
    monkeypatch.setattr(export, "replay", lambda *args: {})
    with pytest.raises(ValueError, match="changed inputs"):
        export.run(False)
    assert not list(tmp_path.iterdir())
