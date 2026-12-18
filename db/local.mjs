// Local PostgreSQL adapter. Only the disposable test mode accepts synthetic fixtures.
import { PGlite } from "@electric-sql/pglite";
import { readFile, readdir, mkdir } from "node:fs/promises";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";

const local = fileURLToPath(new URL("../.local-data/", import.meta.url));
const memory = process.argv[2] === "--memory";
if (!memory) await mkdir(local, { recursive: true });
const db = new PGlite(memory ? undefined : local + "postgres");
try {
  const dir = new URL("./migrations/", import.meta.url);
  await db.exec("CREATE TABLE IF NOT EXISTS public.applied (file text PRIMARY KEY)");
  for (const file of (await readdir(dir)).filter(f => f.endsWith(".sql")).sort()) {
    if ((await db.query("SELECT 1 FROM public.applied WHERE file=$1", [file])).rows.length) continue;
    const migration = await readFile(new URL(file, dir), "utf8");
    if (!/^[0-9]+_\w+\.sql$/.test(file) || !/COMMIT;\s*$/.test(migration)) throw Error(file);
    await db.exec(migration.replace(/COMMIT;\s*$/, `INSERT INTO public.applied VALUES ('${file}'); COMMIT;`));
  }
  await db.exec("BEGIN");
  for await (const line of createInterface({ input: process.stdin })) {
    try {
      const [sql, args] = JSON.parse(line);
      let i = 0;
      const result = await db.query(sql.replaceAll("%s", () => "$" + ++i), args, { rowMode: "array" });
      console.log(JSON.stringify({ rows: result.rows }, (_, v) => typeof v === "bigint" ? String(v) : v));
    } catch (error) {
      console.log(JSON.stringify({ error: error.message }));
    }
  }
} finally {
  await db.close();
}
