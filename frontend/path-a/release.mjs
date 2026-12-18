import assert from "node:assert/strict";
import { lstatSync, readFileSync } from "node:fs";
import { readFile, mkdir, writeFile, cp, readdir } from "node:fs/promises";
import { dirname, join, relative, resolve } from "node:path";
import { digest } from "../check-history.mjs";
import { recovery } from "../history-recovery.mjs";
import {
  validate,
  version,
  demoVersion,
  geometry,
} from "../app/scenarios/contract.ts";
import { fixture } from "./fixture.mjs";
import { forecastSummary } from "../app/scenarios/choices.ts";

export const root = "../.local-data/path-a";
export const reviewedHash =
  "df8e1ff4fd6ea194f9a5481b1300f9fcfe05ba0283906fdbfa0004f0d87a7413";
export const clearances = Object.freeze([
  "sourcePermissions",
  "derivedOutputs",
  "attribution",
  "editorial",
  "privacy",
  "accessibility",
  "workersFree",
]);
// Each beta record binds the exact shell, data, target, scope and previous version.
const forecastBetaDigests = new Set([
  "7e4088a6b9343992041b0c72d81aa2048cf18bf5cf4b592601fa76bbc1ac857a", // Initial forecast
  "a373cf1dbd33efe44131ec7646e2e080da627a45a7d125ea09736ccf5dee9fe7", // Mobile navigation
]);
const approvedDecisions = new Set();
const evidenceDirs = new WeakMap();
export const decisionDigest = (record) => digest(JSON.stringify(record));
export function readDecision(path) {
  assert.ok(lstatSync(path).isFile());
  const record = JSON.parse(readFileSync(path, "utf8"));
  evidenceDirs.set(record, dirname(resolve(path)));
  return record;
}

function timestamp(value) {
  assert.equal(typeof value, "string");
  assert.match(
    value,
    /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{3})?(?:Z|[+-]\d\d:\d\d)$/,
  );
  const time = Date.parse(value);
  assert.ok(Number.isFinite(time));
  assert.equal(
    new Date(value.slice(0, 19) + "Z").toISOString().slice(0, 19),
    value.slice(0, 19),
  );
  return time;
}
export function permission(record, hash, site) {
  if (record?.decision === "publish-forecast-beta") {
    assert.equal(record.target, "nsw-votes-2027");
    assert.equal(record.version, version);
    assert.equal(record.monthlyCost, 0);
    assert.equal(record.site, site);
    assert.equal(record.payload, hash);
    assert.equal(hash, reviewedHash);
    assert.ok(evidenceDirs.has(record), "No beta release record");
    assert.ok(forecastBetaDigests.has(decisionDigest(record)), "Unrecognised beta release");
    return;
  }
  assert.equal(record?.decision, "approve-public-scenarios");
  assert.equal(record.version, version);
  assert.equal(record.payload, hash);
  assert.equal(record.site, site);
  assert.equal(record.monthlyCost, 0);
  assert.deepEqual(Object.keys(record.evidence).sort(), [...clearances].sort());
  const now = Date.now();
  for (const key of clearances) {
    const review = record.evidence[key];
    assert.equal(review.approved, true);
    assert.match(review.documentHash, /^[a-f0-9]{64}$/);
    assert.ok(review.reviewer.trim() && review.scope.trim());
    assert.ok(timestamp(review.reviewedAt) <= now, key + " future review");
    assert.ok(timestamp(review.expiresAt) > now, key + " expired");
    const dir = evidenceDirs.get(record);
    assert.ok(dir, "No reviewed evidence directory");
    const file = join(dir, key + ".json");
    assert.ok(lstatSync(file).isFile());
    const bytes = readFileSync(file);
    assert.equal(digest(bytes), review.documentHash, key + " changed");
    const doc = JSON.parse(bytes);
    assert.equal(doc.area, key);
    for (const field of ["site", "version", "payload"])
      assert.equal(doc[field], record[field], key + " " + field);
    for (const field of [
      "approved",
      "reviewer",
      "reviewedAt",
      "expiresAt",
      "scope",
    ])
      assert.equal(doc[field], review[field], key + " " + field);
    assert.ok(doc.findings.trim(), key + " findings");
  }
  assert.ok(
    approvedDecisions.has(decisionDigest(record)),
    "No reviewed release decision",
  );
}
export async function base(site) {
  const saved = await recovery(site);
  const config = JSON.parse(await readFile(saved.config));
  assert.deepEqual(config.vars, {
    REQUIRE_DATABASE: "1",
    STAGING_HISTORY_ONLY: "1",
  });
  const history = await readFile(saved.history);
  assert.equal(
    digest(history),
    "8cc3fcbcc7bd94cca50c172de2db73823911551c478e458b37c420bfdd094724",
  );
  const names = JSON.parse(history).data.districts.map((d) => d.name);
  const script = await readFile(saved.script, "utf8");
  assert.ok(script.includes("nswScenarios") && !script.includes(reviewedHash));
  assert.equal(
    digest(
      await readFile(
        join(saved.assets, "maplibre/districts-" + geometry + ".geojson"),
      ),
    ),
    geometry,
  );
  return { site, names, config, script, assets: saved.assets };
}
export function enable(shell, mode, bytes, record) {
  assert.ok(["public", "private", "fixture"].includes(mode));
  const hash = digest(bytes);
  if (mode === "fixture")
    assert.equal(hash, digest(JSON.stringify(fixture(shell.names))));
  else {
    assert.equal(hash, reviewedHash);
    if (mode === "public") permission(record, hash, shell.site);
  }
  const data = validate(
    JSON.parse(bytes),
    mode === "fixture" ? demoVersion : version,
    shell.names,
  );
  // Only the public release gets two server-rendered examples. No research archive.
  const script =
    "globalThis.nswScenarios=" +
    JSON.stringify({ mode, hash }) +
    ";\n" +
    (mode === "public"
      ? "globalThis.nswForecast=" + JSON.stringify(forecastSummary(data)) + ";\n"
      : "") +
    shell.script;
  return { script, hash, data };
}

// Build isolated static assets from a fresh history bundle. No deploy command.
export async function candidate(shell, release) {
  const mode = release ? "public" : "fixture";
  const bytes =
    release?.bytes ?? Buffer.from(JSON.stringify(fixture(shell.names)));
  const { script, hash } = enable(shell, mode, bytes, release?.decision);
  const dir = release
    ? publicDirectory(script, release.decision)
    : join(root, mode, digest(script));
  const assets = join(dir, "assets");
  await mkdir(dirname(dir), { recursive: true });
  const path = "/snapshots/" + hash + ".json";
  const headers = assetHeaders();
  const files = {
    "worker.js": script,
    ["assets" + path]: bytes,
    "assets/_headers": headers,
  };
  try {
    await mkdir(dir);
    await cp(shell.assets, assets, {
      recursive: true,
      force: false,
      errorOnExist: true,
    });
    await mkdir(join(assets, "snapshots"));
    for (const [file, content] of Object.entries(files))
      await writeFile(join(dir, file), content, { flag: "wx" });
  } catch (e) {
    if (e.code !== "EEXIST") throw e;
  }
  for (const [file, content] of Object.entries(files))
    assert.equal(digest(await readFile(join(dir, file))), digest(content));
  const list = async (path) =>
    (await readdir(path, { recursive: true })).sort();
  const original = await list(shell.assets);
  assert.deepEqual(
    await list(assets),
    [
      ...original,
      "_headers",
      "snapshots",
      join("snapshots", hash + ".json"),
    ].sort(),
  );
  for (const item of await readdir(shell.assets, {
    recursive: true,
    withFileTypes: true,
  })) {
    if (item.isDirectory()) continue;
    const src = join(item.parentPath, item.name);
    assert.equal(
      digest(await readFile(src)),
      digest(await readFile(join(assets, relative(shell.assets, src)))),
    );
  }
  return { ...shell, script, assets, path, dir };
}

export function assetHeaders() {
  const credit =
    '  Link: </sources>; rel="describedby"\n  X-Content-Type-Options: nosniff\n';
  return (
    "/snapshots/*\n  Cache-Control: public, max-age=300, immutable\n" +
    credit +
    "/maplibre/districts-" +
    geometry +
    ".geojson\n" +
    credit +
    '  Link: <https://creativecommons.org/licenses/by/4.0/>; rel="license"\n'
  );
}

export function publicDirectory(script, decision) {
  return join(root, "public", digest(script), decisionDigest(decision));
}

export async function current() {
  const site = (await readFile(root + "/site.txt", "utf8")).trim();
  return base(site);
}
if (import.meta.main) {
  const shell = await base(process.argv[2]);
  const result = await candidate(shell);
  await writeFile(root + "/site.txt", shell.site + "\n");
  console.log("Local rehearsal ready", result.dir);
}
