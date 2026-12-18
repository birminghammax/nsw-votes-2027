import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { digest } from "../check-history.mjs";
import { version } from "../app/scenarios/contract.ts";
import {
  clearances,
  decisionDigest,
  permission,
  readDecision,
  publicDirectory,
  reviewedHash,
} from "../path-a/release.mjs";
import { configuration } from "../path-a/package.mjs";

test("beta scope cannot authorise a new bundle, another snapshot or a new decision", (t) => {
  const dir = mkdtempSync(join(tmpdir(), "beta-decision-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const file = join(dir, "decision.json");
  const site = digest("unreviewed");
  const record = {
    decision: "publish-forecast-beta",
    version,
    target: "nsw-votes-2027",
    site,
    payload: reviewedHash,
    monthlyCost: 0,
  };
  writeFileSync(file, JSON.stringify(record));
  assert.throws(() => permission(record, reviewedHash, site), /No beta release/);
  const loaded = readDecision(file);
  assert.throws(() => permission(loaded, reviewedHash, site), /Unrecognised beta/);
  assert.throws(() => permission(loaded, reviewedHash, digest("another")));
  assert.throws(() => permission(loaded, digest("another"), site));
  loaded.monthlyCost = 1;
  assert.throws(() => permission(loaded, reviewedHash, site));
});

test("independent pin, evidence bytes, scope, date and site are all required", (t) => {
  const dir = mkdtempSync(join(tmpdir(), "scenario-gate-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const payload = digest("test payload"),
    site = digest("test shell");
  const record = {
    decision: "approve-public-scenarios",
    version,
    site,
    payload,
    monthlyCost: 0,
    evidence: {},
  };
  const file = join(dir, "synthetic-test.json");
  for (const area of clearances) {
    const review = {
      approved: true,
      reviewer: "Automated test only",
      scope: "synthetic",
      reviewedAt: "2020-01-01T00:00:00Z",
      expiresAt: "2099-01-01T00:00:00Z",
    };
    const content = JSON.stringify({
      ...review,
      area,
      version,
      site,
      payload,
      findings: "Synthetic negative test",
    });
    writeFileSync(join(dir, area + ".json"), content);
    record.evidence[area] = { ...review, documentHash: digest(content) };
  }
  writeFileSync(file, JSON.stringify(record, null, 2));
  const load = () => readDecision(file);
  const check = (r) => permission(r, payload, site);
  assert.equal(decisionDigest(load()), digest(JSON.stringify(record)));
  assert.throws(() => check(load()), /No reviewed release decision/);
  for (const [field, value, pattern] of [
    ["approved", false, /strictly equal/],
    ["scope", "different", /scope/],
    ["expiresAt", "2021-01-01T00:00:00Z", /expired/],
    ["reviewedAt", "2098-01-01T00:00:00Z", /future/],
    ["documentHash", digest("altered"), /changed/],
  ]) {
    const r = load();
    r.evidence.privacy[field] = value;
    assert.throws(() => check(r), pattern);
    assert.notEqual(
      publicDirectory("worker", r),
      publicDirectory("worker", record),
    );
  }
  const missing = load();
  delete missing.evidence.editorial;
  assert.throws(() => check(missing));
  const changed = load();
  writeFileSync(join(dir, "accessibility.json"), "{}");
  assert.throws(() => check(changed), /accessibility changed/);
});

test("assets first, production self-reference and no inherited credentials", () => {
  const config = {
    name: "nsw-votes-2027",
    compatibility_date: "2026-12-01",
    compatibility_flags: ["nodejs_compat"],
    vars: { REQUIRE_DATABASE: "1", STAGING_HISTORY_ONLY: "1" },
    d1_databases: [{}],
    triggers: { crons: ["* * * * *"] },
  };
  const result = configuration({ config });
  assert.equal(result.name, config.name);
  assert.equal(result.name, result.services[0].service);
  assert.equal(result.workers_dev, true);
  assert.equal(result.preview_urls, false);
  assert.equal(result.no_bundle, true);
  assert.equal(result.assets.run_worker_first, false);
  assert.ok(!result.triggers && !result.d1_databases);
  assert.equal(configuration({ config }, true).workers_dev, false);
});
