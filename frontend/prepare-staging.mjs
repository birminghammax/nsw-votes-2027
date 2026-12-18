import { writeFile, readFile } from "node:fs/promises";
import assert from "node:assert/strict";
import { checkSnapshot } from "./check-history.mjs";
import { getData, getHistoricalCoverage, closeDatabase } from "./app/data.ts";

process.env.STAGING_HISTORY_ONLY = "1";
process.env.REQUIRE_DATABASE = "1";
try {
  const { districts, sources, boundaryDigest } = await getData();
  const coverage = await getHistoricalCoverage();
  const years = ["2011", "2015", "2019", "2023"];
  assert.deepEqual(coverage.map((c) => String(c.year)).sort(), years);
  assert(coverage.every((c) => c.districts === 93));
  assert.equal(districts.length, 93);
  const map = JSON.parse(await readFile("app/map/generated.json", "utf8"));
  assert.equal(boundaryDigest, map.sourceDigest);
  const data = {
    boundaryDigest,
    sources,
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
    districts: districts.map(({ name, region, places, results, census }) => {
      assert(results.every((r) => years.includes(String(r.year))));
      return { name, region, places, results, census, candidates: [] };
    }),
  };
  const json = JSON.stringify({ data, coverage });
  await checkSnapshot(json);
  await writeFile(".open-next/history.json", json);
  console.log("Historical districts", districts.length, "years", years);
} finally {
  await closeDatabase();
}
