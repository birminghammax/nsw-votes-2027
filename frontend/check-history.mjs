import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";

export const digest = (bytes) =>
  createHash("sha256").update(bytes).digest("hex");

export function checkHistory(data, geometry) {
  const { districts, sources, boundaryDigest, ...rest } = data;
  assert.deepEqual(
    rest,
    {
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
    },
    "Unexpected live data or additional overview fields",
  );
  assert.ok(sources.length > 0);
  assert.match(boundaryDigest, /^[a-f0-9]{64}$/);
  assert.equal(boundaryDigest, geometry.sourceDigest);
  const names = districts.map((d) => d.name);
  assert.equal(names.length, 93);
  assert.equal(new Set(names).size, 93);
  assert.deepEqual(
    names.sort(),
    geometry.features.map((f) => f.properties.name).sort(),
  );
  for (const {
    name,
    region,
    places,
    results,
    census,
    candidates,
    ...extra
  } of districts) {
    assert.deepEqual(extra, {}, name);
    assert.deepEqual(candidates, [], name);
    assert.deepEqual(
      results.map((r) => r.year),
      ["2023"],
      name,
    );
    const [r] = results;
    assert.equal(r.candidates.filter((c) => c.elected).length, 1, name);
    assert.ok(Number.isSafeInteger(r.formal) && r.formal > 0, name);
    assert.ok(
      r.candidates.every(
        (c) => Number.isSafeInteger(c.primary) && c.primary >= 0,
      ),
      name,
    );
    assert.equal(
      r.candidates.reduce((sum, c) => sum + c.primary, 0),
      r.formal,
      name,
    );
  }
}

export async function checkSnapshot(
  bytes,
  manifest = "app/map/generated.json",
  assets = ".open-next/assets",
) {
  const map = JSON.parse(await readFile(manifest, "utf8"));
  assert.match(map.url, /^\/maplibre\/districts-[a-f0-9]{64}\.geojson$/);
  const geo = await readFile(assets + map.url);
  assert.equal(map.url, "/maplibre/districts-" + digest(geo) + ".geojson");
  const { data, coverage, ...extra } = JSON.parse(bytes);
  assert.deepEqual(extra, {});
  assert.equal(data.boundaryDigest, map.sourceDigest);
  checkHistory(data, JSON.parse(geo));
  assert.deepEqual(coverage.map((c) => c.year).sort(), [
    "2011",
    "2015",
    "2019",
    "2023",
  ]);
  assert.ok(coverage.every((c) => c.districts === 93));
  assert.doesNotMatch(String(bytes), /postgres(ql)?:\/\//i);
}
