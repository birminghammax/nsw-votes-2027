import assert from "node:assert/strict";
import { readFile, mkdir, writeFile, cp, readdir } from "node:fs/promises";
import { join, relative } from "node:path";
import { digest } from "../check-history.mjs";
import { recovery } from "../history-recovery.mjs";
import {
  validate,
  version,
  demoVersion,
  geometry,
} from "../app/scenarios/contract.ts";
import { fixture } from "./fixture.mjs";

export const root = "../.local-data/path-a";
export const reviewedHash =
  "df8e1ff4fd6ea194f9a5481b1300f9fcfe05ba0283906fdbfa0004f0d87a7413";
const clearances = [
  "sourcePermissions",
  "derivedOutputs",
  "attribution",
  "editorial",
  "privacy",
  "accessibility",
  "workersFree",
];
// Future reviewed records require an explicit code review of their exact digest.
// Nothing in the checkout, environment or command line grants approval.
const approvedDecisions = new Set();
export function permission(record, hash, site) {
  assert.equal(record?.decision, "approve-public-scenarios");
  assert.equal(record.version, version);
  assert.equal(record.payload, hash);
  assert.equal(record.site, site);
  assert.equal(record.monthlyCost, 0);
  for (const key of clearances) {
    const review = record.evidence[key];
    assert.equal(review.approved, true);
    assert.match(review.documentHash, /^[a-f0-9]{64}$/);
    assert.ok(
      review.reviewer.trim() && Number.isFinite(Date.parse(review.reviewedAt)),
    );
  }
  assert.ok(
    approvedDecisions.has(digest(JSON.stringify(record))),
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
  // The Worker sees only a descriptor. It never loads the research archive.
  const script =
    "globalThis.nswScenarios=" +
    JSON.stringify({ mode, hash }) +
    ";\n" +
    shell.script;
  return { script, hash, data };
}

// Build isolated static assets from a fresh history bundle. No deploy command.
export async function candidate(shell, release) {
  const mode = release ? "public" : "fixture";
  const bytes =
    release?.bytes ?? Buffer.from(JSON.stringify(fixture(shell.names)));
  const { script, hash } = enable(shell, mode, bytes, release?.decision);
  const dir = join(root, mode, digest(script));
  const assets = join(dir, "assets");
  await mkdir(join(root, mode), { recursive: true });
  const path = "/snapshots/" + hash + ".json";
  const headers =
    "/snapshots/*\n  Cache-Control: public, max-age=31536000, immutable\n";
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
