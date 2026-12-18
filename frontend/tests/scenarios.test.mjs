import assert from "node:assert/strict";
import test from "node:test";
import { fixture } from "../path-a/fixture.mjs";
import { enable, permission } from "../path-a/release.mjs";
import {
  ids,
  changes,
  query,
  readView,
  publicLink,
  demoVersion,
  validate,
  version,
} from "../app/scenarios/contract.ts";
import {
  coalitionShare,
  choiceLabel,
  forecastSummary,
  presets,
} from "../app/scenarios/choices.ts";
import { incumbents, unmatched } from "../app/scenarios/incumbents.ts";
import { leaders, delta, pc } from "../app/scenarios/format.ts";

const names = Array.from({ length: 93 }, (_, i) => "Example " + i);
const d = fixture(names);
test("forecast examples and deep link use the same pair of settings", () => {
  const { examples, link } = forecastSummary(d);
  const [a, b] = examples.map((entry) => entry.id);
  assert.equal(a, "historical-five-proportional");
  assert.equal(b, "historical-five-Coalition50");
  assert.equal(link, "/scenarios" + query(d, { a, b }));
  for (const row of examples) {
    const m = d.matrices[d.settings[row.id].matrix];
    assert.deepEqual(row.outcomes, [0, 4, 1].map((i) => m.outcomes[i] / d.draws));
    assert.equal(row.share, pc(coalitionShare(d, row.id)));
    assert.equal(row.seats.length, 6);
    row.seats.forEach(({ mean, low, high }, i) => {
      assert.equal(mean, m.seats[i].toFixed(1));
      assert.deepEqual([low, high], m.intervals[i].slice(1, 3));
    });
  }
});
test("synthetic schema and all aligned comparisons round trip", () => {
  validate(d, demoVersion, names);
  assert.equal(ids.length, 72);
  const pairs = new Set();
  for (const a of ids)
    for (const b of ids) {
      const v = { a, b, seat: d.districts[12].id };
      assert.deepEqual(readView(d, query(d, v)), v);
      const i = d.settings[a].matrix,
        j = d.settings[b].matrix;
      const p = changes(d, i, j);
      assert.deepEqual(p, changes(d, j, i));
      if (i === j) assert.ok(!p.some(Boolean));
      else pairs.add(p);
    }
  assert.equal(pairs.size, 1540);
  assert.deepEqual(leaders([0, 1, 1, 0, 0, 1]), [1, 2, 5]);
  assert.equal(delta(0), "0.0");
});
test("reject unknown, mixed, incomplete and inconsistent data before rendering", () => {
  for (const breakIt of [
    (x) => x.schema++,
    (x) => x.seed++,
    (x) => (x.version += "x"),
    (x) => (x.cutoff = "2026-12-19"),
    (x) => x.draws--,
    (x) => (x.geometry = "unknown"),
    (x) => x.blocs.reverse(),
    (x) => x.districts.reverse(),
    (x) => (x.districts[0] = x.districts[1]),
    (x) => x.districts[12].present.pop(),
    (x) => (x.settings.original = {}),
    (x) => delete x.settings[ids[3]],
    (x) => (x.settings[ids[0]].matrix = 56),
    (x) => (x.settings[ids[0]].input = null),
    (x) => (x.settings[ids[1]].recipient = null),
    (x) => (x.settings[ids[3]].primary[0] = 1),
    (x) => (x.settings[ids[0]].raw = []),
    (x) => x.pairs.pop(),
    (x) => x.pairs[0].pop(),
    (x) => (x.pairs[0][3] = 50001),
    (x) => x.pairs[0].fill(0),
    (x) => x.matrices[0].wins[0][2]++,
    (x) => x.matrices[0].seats[1]++,
    (x) => x.matrices[0].intervals[0].reverse().fill(-1),
    (x) => x.matrices[0].outcomes[1]++,
    (x) => (x.matrices[0].entry[0] = 0.5),
    (x) => (x.matrices[0].wins[92] = [0, 0, 0, 50000, 0, 0]),
  ]) {
    const copy = structuredClone(d);
    breakIt(copy);
    assert.throws(() => validate(copy, demoVersion, names), String(breakIt));
  }
  assert.throws(() => validate(d, version, names));
});
test("share only canonical live-origin links with validated IDs", () => {
  const v = { a: ids[6], b: ids[15] },
    origin = "https://nsw-votes-2027.maxfbirmingham.workers.dev";
  const link = query(d, v);
  for (const invalid of [
    "?b=bad",
    link + "&b=bad",
    link + "&token=private",
    link + "&seat=missing",
    link + "&seat=",
    link.replace(v.a, "historical-4b-original"),
  ])
    assert.equal(readView(d, invalid), null);
  const real = { ...d, version };
  for (const mode of ["private", "fixture"])
    assert.equal(publicLink(real, v, mode, origin), null);
  assert.equal(publicLink(d, v, "public", origin), null);
  for (const bad of [
    "http://127.0.0.1",
    origin + "/private",
    "file://",
    origin + ".example.com",
  ])
    assert.equal(publicLink(real, v, "public", bad), null);
  assert.equal(
    publicLink(real, v, "public", origin),
    origin + "/scenarios" + query(real, v),
  );
});
test("no implicit public decision and no accidental substitution between modes", () => {
  const shell = { script: "", names, site: "synthetic" };
  const bytes = Buffer.from(JSON.stringify(d));
  assert.ok(enable(shell, "fixture", bytes).script.includes("fixture"));
  for (const mode of ["staging", "private", "public"])
    assert.throws(() => enable(shell, mode, bytes));
  assert.throws(() =>
    enable(shell, "fixture", Buffer.concat([bytes, Buffer.from(" ")])),
  );
  const evidence = Object.fromEntries(
    [
      "sourcePermissions",
      "derivedOutputs",
      "attribution",
      "editorial",
      "privacy",
      "accessibility",
      "workersFree",
    ].map((k) => [
      k,
      {
        approved: true,
        reviewer: "fixture",
        documentHash: "a".repeat(64),
        reviewedAt: "2026-12-18T00:00:00Z",
        expiresAt: "2099-01-01T00:00:00Z",
        scope: "fixture",
      },
    ]),
  );
  const record = {
    evidence,
    version,
    monthlyCost: 0,
    decision: "approve-public-scenarios",
    payload: "a",
    site: "b",
  };
  assert.throws(() => permission(record, "a", "b"), /No reviewed/);
  assert.throws(() => permission(record, "changed", "b"));
  assert.throws(() => permission({ ...record, monthlyCost: 1 }, "a", "b"));
  assert.throws(() => permission({ ...record, evidence: {} }, "a", "b"));
});

test("round display only and distinguish rare events from zero and certainty", () => {
  assert.equal(pc(0), "0.0%");
  assert.equal(pc(1 / 50000), "<0.1%");
  assert.equal(pc(49999 / 50000), ">99.9%");
  assert.equal(pc(1), "100.0%");
  assert.equal(pc(0.12345), "12.3%");
  assert.equal(delta(-0.001), "↓<0.1");
});
test("replacement shares use the matching universal field and include the residual split", () => {
  for (const id of ids) {
    const value = coalitionShare(d, id);
    const label = choiceLabel(d, id);
    if (id.startsWith("full-")) {
      assert.equal(value, null);
      assert.equal(label, "No displaced votes");
      continue;
    }
    const rule = id.split("-")[2];
    const fraction = Number(rule.replace(/\D/g, "")) / 100;
    const expected =
      (rule.startsWith("Coalition") ? fraction : 0) +
      ((1 - fraction) * 0.29) / 0.85;
    assert.ok(Math.abs(value - expected) < 1e-9);
    assert.ok(label.includes(pc(value) + " Coalition"));
    if (rule.startsWith("Coalition"))
      assert.ok(Math.abs(value - d.settings[id].recipient) < 1e-9);
  }
  assert.equal(presets(d).length, 3);
  for (const [id] of presets(d)) assert.ok(ids.includes(id));
});
test("all nine sitting independents have an explicit treatment", () => {
  const seats = Object.keys(incumbents);
  assert.equal(seats.length, 9);
  assert.deepEqual(
    seats.filter((s) => unmatched(s, "five")),
    ["Barwon", "Pittwater"],
  );
  assert.deepEqual(
    seats.filter((s) => !unmatched(s, "4b")),
    ["Murray", "Orange"],
  );
  assert.equal(unmatched("Terrigal", "five"), false);
});
