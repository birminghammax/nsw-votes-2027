import { current, candidate, root } from "./release.mjs";
import { writeFile } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import { join, resolve } from "node:path";

// Only the generated synthetic candidate can reach this local Wrangler rehearsal.
const built = await candidate(await current());
const name = "nsw-votes-fixture-local";
const config = join(built.dir, "local.jsonc");
await writeFile(
  config,
  JSON.stringify({
    name,
    main: "worker.js",
    no_bundle: true,
    workers_dev: false,
    preview_urls: false,
    compatibility_date: built.config.compatibility_date,
    compatibility_flags: built.config.compatibility_flags,
    vars: built.config.vars,
    services: [{ binding: "WORKER_SELF_REFERENCE", service: name }],
    assets: { directory: "assets", binding: "ASSETS" },
  }),
);
execFileSync(
  process.execPath,
  [
    "node_modules/wrangler/bin/wrangler.js",
    "deploy",
    "--dry-run",
    "-c",
    config,
    "--outdir",
    resolve(root, "fixture-dry-run"),
  ],
  {
    windowsHide: true,
    stdio: "inherit",
    env: {
      ...process.env,
      WRANGLER_LOG_PATH: resolve(root),
      WRANGLER_SEND_METRICS: "false",
    },
  },
);
