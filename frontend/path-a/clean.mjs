// Build from an allow-list with no sibling research tree, generated manifests or maps.
import { mkdtemp, cp, mkdir, symlink, readFile } from "node:fs/promises";
import { resolve, join } from "node:path";
import { existsSync } from "node:fs";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
const temp = await mkdtemp(resolve("../.local-data/path-a/ordinary-"));
const site = join(temp, "frontend");
await mkdir(site);
for (const file of [
  "package.json",
  "package-lock.json",
  "next.config.ts",
  "open-next.config.ts",
  "postcss.config.mjs",
  "tsconfig.json",
  "proxy.ts",
  "admin-contract.ts",
  "admin-auth.ts",
  "admin-db.ts",
  "prepare-validation.mjs",
  "prepare-map.mjs",
  "app",
  "../docs/backtest-results.md",
]) {
  await cp(file, join(site, file), {
    recursive: true,
    filter: (p) => !p.endsWith("generated.json"),
  });
}
assert.ok(!existsSync(join(temp, ".local-data")));
await symlink(resolve("node_modules"), join(site, "node_modules"), "junction");
const options = {
  cwd: site,
  stdio: "inherit",
  windowsHide: true,
  env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1" },
};
for (const script of ["prepare-validation.mjs", "prepare-map.mjs"])
  execFileSync(process.execPath, [script], options);
assert.equal(
  await readFile(join(site, "app/map/generated.json"), "utf8"),
  "null",
);
execFileSync(
  process.execPath,
  ["node_modules/next/dist/bin/next", "build", "--webpack"],
  options,
);
console.log("Isolated production build without archives passed");
