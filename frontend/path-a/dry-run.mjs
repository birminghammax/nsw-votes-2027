import { current, candidate, root } from "./release.mjs";
import { configuration, dryRun, inventory } from "./package.mjs";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { digest } from "../check-history.mjs";

// Synthetic only. Rehearse the same configuration and no-bundle path without
// a production target, real payload, release decision or public entry.
const shell = await current();
const built = await candidate(shell);
const config = "local.jsonc";
await writeFile(
  join(built.dir, config),
  JSON.stringify(configuration(shell, true), null, 2) + "\n",
);
await dryRun(built.dir, config, join(root, "fixture-dry-run"));
const manifest =
  JSON.stringify(
    { mode: "fixture", site: shell.site, files: await inventory(built.dir) },
    null,
    2,
  ) + "\n";
await writeFile(
  join(process.env.SCENARIO_EVIDENCE_DIR || root, "fixture-manifest.json"),
  manifest,
);
console.log("Synthetic manifest SHA-256", digest(manifest));
