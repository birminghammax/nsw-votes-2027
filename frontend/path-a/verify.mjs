import { readFile, readdir } from "node:fs/promises";
import { join } from "node:path";
import { gzipSync } from "node:zlib";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { digest } from "../check-history.mjs";
import {
  ids,
  changes,
  N,
  geometry,
  query,
  readView,
} from "../app/scenarios/contract.ts";
import { candidate, current, enable, root, reviewedHash } from "./release.mjs";

execFileSync(".venv/Scripts/python.exe", ["-B", "engine/path_a_review.py"], {
  cwd: "..",
  windowsHide: true,
});
const shell = await current();
const raw = await readFile(root + "/aggregate.json");
const { data, script } = enable(shell, "private", raw);
const rehearsal = await candidate(shell);
assert.throws(() => enable(shell, "public", raw));
assert.throws(() => enable(shell, "private", raw.subarray(1)));
const index = (id) => data.settings[id].matrix;
const half = "historical-five-Coalition50";
const outcome = (id, k = 0) => data.matrices[index(id)].outcomes[k] / N;
const checks = [
  outcome("historical-five-proportional"),
  data.settings[half].recipient,
  outcome(half),
  outcome(half, 4),
  outcome("announced-five-Coalition50"),
  outcome("full-five-proportional"),
];
// Fingerprint of the six requested snapshot-only regression values, in prompt order.
assert.equal(
  digest(checks.map((x) => (x * 100).toFixed(3)).join("|")),
  "4302a69b219527a3b2091b10f685d4ec5006a6f2c3c08e66308366db352c32b3",
);
for (const a of ids)
  for (const b of ids) {
    const v = { a, b, seat: "albury" };
    assert.deepEqual(readView(data, query(data, v)), v);
    const p = changes(data, index(a), index(b));
    assert.deepEqual(p, changes(data, index(b), index(a)));
    if (
      a === b ||
      (a.startsWith("full-") &&
        a.split("-").slice(0, 2).join("-") ===
          b.split("-").slice(0, 2).join("-"))
    )
      assert.ok(!p.some(Boolean));
  }
const markers = [
  ...new Set(
    [
      data.settings[half].recipient,
      data.settings[half].input,
      ...data.matrices
        .slice(0, 3)
        .map((m) => JSON.stringify(m.wins.slice(0, 3))),
      "decision/3ad48fad",
      "pass4b/conditional-",
      "/review-data",
      "/review-wording",
      "study-key",
      "% of the model weight",
      "331 of 372",
      "0.166971",
      "Three tests the model missed",
      "2011,83,0.170099",
    ].map(String),
  ),
];
function scan(bytes, path) {
  // pg-connection-string parses relative paths using the literal postgres://base.
  assert.ok(
    !/postgres(?:ql)?:\/\/(?!base(?:\\)?["'])/i.test(bytes.toString()),
    "Unexpected database URL in " + path,
  );
  for (const s of markers)
    assert.ok(
      !bytes.includes(s),
      "Unexpected research or connection marker in " + path,
    );
  assert.notEqual(digest(bytes), reviewedHash);
}
scan(script, "loopback shell");
let files = 0;
for (const dir of [
  ".next/static",
  ".next/server",
  ".open-next/assets",
  "../.local-data/history-rehearsal",
  "../.local-data/rehearsal",
  shell.assets,
  rehearsal.dir,
  root + "/fixture-dry-run",
]) {
  for (const f of await readdir(dir, { recursive: true, withFileTypes: true }))
    if (f.isFile()) {
      const path = join(f.parentPath, f.name);
      scan(await readFile(path), path);
      files++;
    }
}
assert.equal(
  digest(await readFile(root + "/fixture-dry-run/worker.js")),
  digest(rehearsal.script),
);
console.log(
  "Private regressions, 5,184 pairs and bundle checks passed",
  files,
  "files",
);
for (const [label, bytes] of [
  ["aggregate", raw],
  [
    "map",
    await readFile(
      join(shell.assets, "maplibre/districts-" + geometry + ".geojson"),
    ),
  ],
  ["fixture Worker", Buffer.from(rehearsal.script)],
  ["fixture", await readFile(join(rehearsal.assets, rehearsal.path))],
]) {
  console.log(
    label,
    bytes.length,
    "bytes,",
    gzipSync(bytes, { level: 9 }).length,
    "gzip",
  );
}
