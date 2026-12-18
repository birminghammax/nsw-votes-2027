import { readFile, writeFile } from "node:fs/promises";
import assert from "node:assert/strict";
import { checkSnapshot, digest } from "./check-history.mjs";

// Rehearse the December staging release without any database credentials.
const bytes = await readFile("../.local-data/readiness-history.json");
assert.equal(
  digest(bytes),
  "8cc3fcbcc7bd94cca50c172de2db73823911551c478e458b37c420bfdd094724",
);
await checkSnapshot(bytes);
await writeFile(".open-next/history.json", bytes, { flag: "wx" });
