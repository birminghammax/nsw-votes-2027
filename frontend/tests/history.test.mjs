import test from "node:test";
import assert from "node:assert/strict";
import { checkHistory } from "../check-history.mjs";

function fixture() {
  const districts = Array.from({ length: 93 }, (_, i) => ({
    name: "District " + i,
    candidates: [],
    places: [],
    census: [],
    region: "North",
    results: [
      {
        year: "2023",
        formal: 10,
        candidates: [
          { elected: true, primary: 6 },
          { elected: false, primary: 4 },
        ],
      },
    ],
  }));
  const boundaryDigest = "a".repeat(64);
  const data = {
    districts,
    boundaryDigest,
    sources: [{ name: "Fixture", category: "test", homepage: null }],
    checked: null,
    fieldwork: null,
    demo: false,
    forecast: null,
    nowcast: null,
    average: null,
    history: [],
    reports: [],
    polls: [],
    events: [],
  };
  const geometry = {
    sourceDigest: boundaryDigest,
    features: districts.map(({ name }) => ({ properties: { name } })),
  };
  return { data, geometry };
}

test("historical release accepts a complete reconciled snapshot", () => {
  const { data, geometry } = fixture();
  checkHistory(data, geometry);
});

for (const [reason, change] of Object.entries({
  forecast: (d) => (d.forecast = {}),
  poll: (d) => d.polls.push({}),
  "unreviewed field": (d) => (d.simulations = []),
  "candidate announcement": (d) => d.districts[0].candidates.push({}),
  "wrong election": (d) => (d.districts[0].results[0].year = "2027"),
  "missing district": (d) => d.districts.pop(),
  "duplicate district": (d) => (d.districts[1].name = d.districts[0].name),
  "different map": (d) => (d.boundaryDigest = "b".repeat(64)),
  "mislabelled geometry": (_, g) =>
    (g.features[1].properties.name = "Elsewhere"),
  "wrong total": (d) => d.districts[0].results[0].formal++,
  "two winners": (d) =>
    (d.districts[0].results[0].candidates[1].elected = true),
})) {
  test("reject historical snapshot with " + reason, () => {
    const { data, geometry } = fixture();
    change(data, geometry);
    assert.throws(() => checkHistory(data, geometry), assert.AssertionError);
  });
}
