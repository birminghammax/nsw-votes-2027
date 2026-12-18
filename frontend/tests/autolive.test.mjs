import assert from "node:assert/strict";
import test from "node:test";
import { fixture } from "../path-a/fixture.mjs";
import { forecastSummary } from "../app/scenarios/choices.ts";
import {
  demoVersion,
  example,
  publicLink,
  publicOrigin,
  publicVersion,
  query,
  readView,
  validate,
  version as benchmark,
} from "../app/scenarios/contract.ts";
import {
  citation,
  descriptor,
  latestPublished,
  sydney,
} from "../app/scenarios/publication.ts";

// In-memory only. Never send synthetic studies to a Worker or a source.
const names = Array.from({ length: 93 }, (_, i) => "Test district " + i);
const copy = fixture(names);
const suffix = "abcdef1234567890";
const dated = (cutoff) => ({
  ...copy,
  cutoff,
  version: cutoff.replaceAll("-", "") + "-" + suffix,
});

test("public versions require a real Sydney calendar day in the forecast period", () => {
  for (const day of ["2026-12-18", "2027-02-28", "2027-03-13"]) {
    const study = dated(day);
    assert.equal(validate(study, study.version, names), study);
    for (const bad of [
      { ...study, cutoff: "2027-02-17" },
      { ...study, version: study.version + "0" },
      { ...study, version: study.version.toUpperCase() },
      { ...study, draws: 49999 },
    ]) assert.throws(() => validate(bad, bad.version, names));
  }
  for (const day of ["2026-12-17", "2027-00-15", "2027-02-29", "2027-03-14"]) {
    const study = dated(day);
    assert.equal(publicVersion(study.version, day), false);
    assert.throws(() => validate(study, study.version, names));
  }
  assert.equal(publicVersion(benchmark, "2026-12-18"), true);
  assert.equal(publicVersion(benchmark, "2027-02-28"), false);
  assert.equal(publicVersion(demoVersion, "2026-12-18"), false);
});

test("the public explorer receives only the verified version and aggregate digest", () => {
  const study = dated("2027-01-01");
  const hash = "f".repeat(64);
  const release = { ...study, hash, summary: forecastSummary(study), privateKey: "never" };
  assert.deepEqual(descriptor(release), { hash, version: study.version, mode: "public" });
  assert.throws(() => descriptor({ ...release, hash: "bad" }));
  assert.throws(() => descriptor({ ...release, version: demoVersion }));
  assert.throws(() => validate(study, demoVersion, names));
  assert.throws(() => validate(study, benchmark, names));
  const v = { ...example, seat: study.districts[6].id };
  const link = publicOrigin + "/scenarios" + query(study, v);
  assert.equal(publicLink(study, v, "public", publicOrigin), link);
  assert.equal(publicLink(study, v, "fixture", publicOrigin), null);
  assert.equal(publicLink(study, v, "private", publicOrigin), null);
  assert.equal(readView(dated("2027-01-02"), new URL(link).search), null);
  const view = readView(study, new URL(release.summary.link, publicOrigin).search);
  assert.deepEqual([view.a, view.b], release.summary.examples.map((row) => row.id));
});

test("poll publication, weighting and check dates remain distinct across midnight", () => {
  const reports = [
    { published: "2026-12-11", reported: "2026-12-15" },
    { published: "2026-12-10", reported: "2026-12-15" },
  ];
  assert.equal(latestPublished(reports), "2026-12-11");
  assert.equal(latestPublished([]), "");
  assert.equal(sydney("2026-12-11"), "11 December 2026");
  assert.match(sydney("2026-12-20T17:00:00Z"), /21 Dec 2026.*4:00/i);
  assert.match(sydney("2027-04-04T18:00:00Z"), /5 Apr 2027.*4:00/i);
});

test("source links must be absolute HTTPS URLs without credentials", () => {
  const href = "https://example.invalid/release";
  assert.equal(citation(href), href);
  for (const value of [
    "http://example.invalid/",
    "//example.invalid/",
    "javascript:alert(1)",
    "https://user:secret@example.invalid/",
    null,
  ]) assert.equal(citation(value), null);
});
