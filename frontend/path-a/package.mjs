// Offline only. Packaging and verification require the pinned decision for this
// exact history bundle and snapshot. A full review also requires all seven files.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { lstat, readFile, readdir, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { digest } from "../check-history.mjs";
import { publicOrigin } from "../app/scenarios/contract.ts";
import {
  assetHeaders,
  base,
  candidate,
  decisionDigest,
  enable,
  permission,
  publicDirectory,
  readDecision,
  reviewedHash,
  root,
} from "./release.mjs";

const target = "nsw-votes-2027";
const configFile = "scenarios.jsonc";
const manifestFile = "manifest.json";
const json = (x) => JSON.stringify(x, null, 2) + "\n";

export function configuration(shell, fixture = false) {
  const name = fixture ? "nsw-votes-fixture-local" : target;
  assert.equal(shell.config.name, target);
  return {
    name,
    main: "worker.js",
    no_bundle: true,
    workers_dev: !fixture,
    preview_urls: false,
    compatibility_date: shell.config.compatibility_date,
    compatibility_flags: shell.config.compatibility_flags,
    vars: shell.config.vars,
    services: [{ binding: "WORKER_SELF_REFERENCE", service: name }],
    assets: { directory: "assets", binding: "ASSETS", run_worker_first: false },
  };
}

export async function inventory(dir) {
  assert.ok((await lstat(dir)).isDirectory());
  const files = [];
  async function visit(prefix) {
    for (const entry of (await readdir(join(dir, prefix))).sort()) {
      const name = prefix + entry;
      const file = join(dir, name);
      const info = await lstat(file);
      if (info.isDirectory()) await visit(name + "/");
      else {
        assert.ok(info.isFile(), "Unexpected package entry " + name);
        const bytes = await readFile(file);
        files.push({ name, bytes: bytes.length, sha256: digest(bytes) });
      }
    }
  }
  await visit("");
  return files;
}

async function inspect(shell, decision, script, dir) {
  const config = configuration(shell);
  const files = (await inventory(dir)).filter((f) => f.name !== manifestFile);
  const reference = new Map([
    ["worker.js", digest(script)],
    [configFile, digest(json(config))],
    ["assets/_headers", digest(assetHeaders())],
    ["assets/snapshots/" + reviewedHash + ".json", reviewedHash],
  ]);
  for (const f of await inventory(shell.assets)) {
    assert.doesNotMatch(
      f.name,
      /(^|\/)(?:_headers|_redirects|snapshots|manifest\.json)(?:\/|$)|\.map$/i,
    );
    reference.set("assets/" + f.name, f.sha256);
  }
  assert.equal(files.length, reference.size);
  for (const f of files) assert.equal(f.sha256, reference.get(f.name), f.name);
  return json({
    target,
    origin: publicOrigin,
    site: shell.site,
    version: decision.version,
    payload: reviewedHash,
    decision: decisionDigest(decision),
    files,
  });
}

async function inputs(path) {
  const decision = readDecision(path);
  permission(decision, reviewedHash, decision.site);
  const shell = await base(decision.site);
  const bytes = await readFile(join(root, "aggregate.json"));
  return { shell, release: { bytes, decision } };
}

// Verification never regenerates a missing file, even if the history archive
// is intact. The caller supplies the previously recorded manifest digest.
export async function verifyPackage(path, hash) {
  assert.match(hash, /^[0-9a-f]{64}$/);
  const {
    shell,
    release: { bytes, decision },
  } = await inputs(path);
  const { script } = enable(shell, "public", bytes, decision);
  const dir = publicDirectory(script, decision);
  const stored = await readFile(join(dir, manifestFile), "utf8");
  assert.equal(digest(stored), hash, "Manifest changed");
  assert.equal(stored, await inspect(shell, decision, script, dir));
  return {
    ...shell,
    script,
    dir,
    assets: join(dir, "assets"),
    config: configuration(shell),
    path: "/snapshots/" + reviewedHash + ".json",
  };
}

async function seal(file, content) {
  try {
    await writeFile(file, content, { flag: "wx" });
  } catch (e) {
    if (e.code !== "EEXIST") throw e;
  }
  assert.equal(await readFile(file, "utf8"), content);
}

export async function dryRun(dir, config, out) {
  execFileSync(
    process.execPath,
    [
      "node_modules/wrangler/bin/wrangler.js",
      "deploy",
      "--dry-run",
      "--no-bundle",
      "-c",
      join(dir, config),
      "--outdir",
      resolve(out),
    ],
    {
      windowsHide: true,
      stdio: "inherit",
      env: {
        ...process.env,
        WRANGLER_LOG_PATH: process.env.WRANGLER_LOG_PATH || resolve(root),
        WRANGLER_SEND_METRICS: "false",
      },
    },
  );
  assert.equal(
    digest(await readFile(join(out, "worker.js"))),
    digest(await readFile(join(dir, "worker.js"))),
    "Wrangler changed Worker",
  );
}

if (import.meta.main) {
  const [path, hash, ...extra] = process.argv.slice(2);
  assert.ok(
    path && !extra.length,
    "Expected <decision-path> [manifest-sha256]",
  );
  if (hash !== undefined) {
    await verifyPackage(path, hash);
    console.log("Verified unchanged release", hash);
  } else {
    const { shell, release } = await inputs(path);
    const { dir, script } = await candidate(shell, release);
    await seal(join(dir, configFile), json(configuration(shell)));
    const manifest = await inspect(shell, release.decision, script, dir);
    await seal(join(dir, manifestFile), manifest);
    const id = digest(manifest);
    await verifyPackage(path, id);
    await dryRun(dir, configFile, join(root, "public-dry-run", id));
    await verifyPackage(path, id);
    console.log("Offline package", dir, "manifest SHA-256", id);
  }
}
