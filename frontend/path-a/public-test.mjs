// From frontend: node path-a/public-test.mjs <decision-path> <manifest-sha256> [--hosted]
// Both modes require the same verified public package. No build, pin or upload.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { digest } from "../check-history.mjs";
import { validate } from "../app/scenarios/contract.ts";
import { reviewedHash } from "./release.mjs";
import { verifyPackage } from "./package.mjs";
import { checkSurface } from "./public-surface.mjs";
import { emulate } from "./server.mjs";

import { browse, production } from "./public-browser.mjs";
const version = "20261218-v1";
const [decision, hash, flag, ...extra] = process.argv.slice(2);
assert.ok(
  decision &&
    /^[a-f0-9]{64}$/.test(hash) &&
    !extra.length &&
    [undefined, "--hosted"].includes(flag),
  "Expected <decision-path> <manifest-sha256> [--hosted]",
);
const bundle = await verifyPackage(decision, hash);
assert.equal(bundle.path, "/snapshots/" + reviewedHash + ".json");
assert.ok(
  bundle.script.startsWith(
    'globalThis.nswScenarios={"mode":"public","hash":"' +
      reviewedHash +
      '"};\n',
  ),
);
const bytes = await readFile(join(bundle.assets, bundle.path));
assert.equal(digest(bytes), reviewedHash);
const data = validate(JSON.parse(bytes), version, bundle.names);
const local = flag ? null : await emulate(bundle);
try {
  await checkSurface(bundle, local?.origin ?? production);
  await browse(local, bundle, data);
  await verifyPackage(decision, hash);
  console.log(
    local ? "Local public package passed" : "Hosted public release passed",
    hash,
  );
} finally {
  await local?.close();
}
