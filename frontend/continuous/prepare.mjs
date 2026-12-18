// Build the shell once. Later verified releases only change the data service.
import { readFile, writeFile, mkdir, readdir } from "node:fs/promises";
import assert from "node:assert/strict";
import { digest, checkSnapshot } from "../check-history.mjs";
import { validate, version } from "../app/scenarios/contract.ts";
import { forecastSummary } from "../app/scenarios/choices.ts";
import { assetHeaders, reviewedHash } from "../path-a/release.mjs";

const history = await readFile(".open-next/history.json");
assert.equal(digest(history),"8cc3fcbcc7bd94cca50c172de2db73823911551c478e458b37c420bfdd094724");
await checkSnapshot(history);
const data = await readFile("../.local-data/path-a/aggregate.json");
assert.equal(digest(data), reviewedHash);
const names = JSON.parse(history).data.districts.map(d => d.name);
const study = validate(JSON.parse(data), version, names);
const fallback = {hash:reviewedHash, summary:forecastSummary(study)};
await writeFile(".open-next/benchmark.json", JSON.stringify(fallback));
const assets = ".open-next/assets";
await mkdir(assets + "/snapshots", {recursive:true});
await writeFile(assets + "/snapshots/" + reviewedHash + ".json", data);
await writeFile(assets + "/_headers", assetHeaders());
for (const file of await readdir(assets, {recursive:true, withFileTypes:true})) {
  if (file.isDirectory()) continue;
  assert.ok(file.isFile());
  const name = (file.parentPath + "/" + file.name).replaceAll("\\","/").split("assets/").at(-1);
  assert.ok(name.startsWith("_next/static/") || name.startsWith("maplibre/") ||
    ["icon.svg", "_headers", "snapshots/" + reviewedHash + ".json", "BUILD_ID"].includes(name), name);
  assert.doesNotMatch(name, /(\.map$|\.env|private|draws|receipts|\.gz$|\.dpapi$)/i);
}
console.log("Checked historical shell, display map and recovery snapshot", reviewedHash);
