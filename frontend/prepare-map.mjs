// Keep MapLibre's module worker at a stable same-origin URL across bundlers.
import { copyFile, mkdir, readFile, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";
import { existsSync } from "node:fs";
const assets = "public/maplibre";
await mkdir(assets, { recursive: true });
for (const file of ["dist/maplibre-gl-worker.mjs", "LICENSE.txt"]) {
  await copyFile("node_modules/maplibre-gl/" + file, assets + "/" + file.split("/").at(-1));
}

// Only package an explicitly prepared, attributed map. Fresh checkouts
// without private data still support the full-resolution API.
const display = "../.local-data/districts.display.geojson";
let manifest = null;
if (existsSync(display)) {
  const bytes = await readFile(display);
  const { sourceDigest, features } = JSON.parse(bytes);
  if (!/^[a-f0-9]{64}$/.test(sourceDigest) || features.length !== 93 ||
      new Set(features.map(f => f.properties.name)).size !== 93)
    throw Error("Invalid display map. Run python -m nsw_votes.display_map again.");
  const hash = createHash("sha256").update(bytes).digest("hex");
  const url = "/maplibre/districts-" + hash + ".geojson";
  await writeFile("public" + url, bytes);
  manifest = { sourceDigest, url };
}
await writeFile("app/map/generated.json", JSON.stringify(manifest));
