import { readFile, writeFile } from "node:fs/promises";

const text = await readFile(new URL("../docs/backtest-results.md", import.meta.url), "utf8");
await writeFile(new URL("./app/validation/generated.json", import.meta.url), JSON.stringify(text));
