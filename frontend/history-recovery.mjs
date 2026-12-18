// Local rehearsal only. Never load credentials or invoke a deployment command.
import assert from "node:assert/strict";
import { copyFile, lstat, mkdir, readFile, readdir } from "node:fs/promises";
import { dirname, join } from "node:path";
import { constants } from "node:fs";
import { digest, checkSnapshot } from "./check-history.mjs";

const store = "../.local-data/history-recovery";
const inputs = {
  "worker.js": "../.local-data/history-rehearsal/staging.js",
  "config.json": "wrangler.history.jsonc",
  "history.json": ".open-next/history.json",
  "map.json": "app/map/generated.json",
};

async function files(root, prefix = "") {
  const result = {};
  for (const entry of await readdir(root, { withFileTypes: true })) {
    const name = prefix + entry.name;
    const source = join(root, entry.name);
    if (entry.isDirectory())
      Object.assign(result, await files(source, name + "/"));
    else if (entry.isFile()) result[name] = source;
    else throw Error("Unsupported release file " + name);
  }
  return result;
}

export async function fingerprint(paths) {
  const hashes = [];
  for (const name of Object.keys(paths).sort()) {
    assert.ok((await lstat(paths[name])).isFile(), name);
    hashes.push([name, digest(await readFile(paths[name]))]);
  }
  return digest(JSON.stringify(hashes));
}

export async function verifyBundle(root, id) {
  assert.match(id, /^[a-f0-9]{64}$/);
  assert.ok((await lstat(root)).isDirectory());
  const paths = await files(root);
  assert.equal(await fingerprint(paths), id, "Recovery bundle has changed");
  return paths;
}

export async function recovery(id) {
  assert.match(id, /^[a-f0-9]{64}$/);
  const root = join(store, id);
  const paths = await verifyBundle(root, id);
  const assets = join(root, "assets");
  await checkSnapshot(
    await readFile(paths["history.json"]),
    paths["map.json"],
    assets,
  );
  return {
    config: paths["config.json"],
    script: paths["worker.js"],
    history: paths["history.json"],
    assets,
  };
}

if (import.meta.main) {
  const assets = await files(".open-next/assets", "assets/");
  const paths = { ...inputs, ...assets };
  const id = await fingerprint(paths);
  const root = join(store, id);
  await mkdir(store, { recursive: true });
  let fresh = true;
  try {
    await mkdir(root);
  } catch (error) {
    if (error.code !== "EEXIST") throw error;
    fresh = false;
  }
  if (fresh) {
    for (const [name, source] of Object.entries(paths)) {
      const dest = join(root, name);
      await mkdir(dirname(dest), { recursive: true });
      await copyFile(source, dest, constants.COPYFILE_EXCL);
    }
  }
  await recovery(id);
  console.log(
    "Verified historical bundle",
    id,
    Object.keys(assets).length,
    "assets",
  );
}
