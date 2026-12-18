// Keep MapLibre's module worker at a stable same-origin URL across bundlers.
import { copyFile, mkdir } from "node:fs/promises";
const assets = "public/maplibre";
await mkdir(assets, { recursive: true });
for (const file of ["dist/maplibre-gl-worker.mjs", "LICENSE.txt"]) {
  await copyFile("node_modules/maplibre-gl/" + file, assets + "/" + file.split("/").at(-1));
}
