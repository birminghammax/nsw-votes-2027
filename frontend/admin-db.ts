import { Client } from "pg";
import { PGlite } from "@electric-sql/pglite";
import { readFile, readdir } from "node:fs/promises";
import path from "node:path";

export type Query = (
  sql: string,
  args?: unknown[],
) => Promise<Record<string, any>[]>;

async function disposable() {
  const db = new PGlite();
  const root = path.resolve(process.cwd(), "../db/migrations");
  for (const file of (await readdir(root)).sort()) {
    if (file.endsWith(".sql"))
      await db.exec(await readFile(path.join(root, file), "utf8"));
  }
  return db;
}

const local = globalThis as typeof globalThis & {
  adminTestDb?: Promise<PGlite>;
};

export async function transaction<T>(fn: (q: Query) => Promise<T>): Promise<T> {
  const connectionString = process.env.ADMIN_DATABASE_URL;
  if (
    !connectionString &&
    process.env.ADMIN_TEST_MEMORY === "1" &&
    /^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(
      process.env.ADMIN_ORIGIN ?? "",
    )
  ) {
    const db = await (local.adminTestDb ??= disposable());
    return db.transaction(async (tx) => {
      await tx.query("SET LOCAL search_path=pg_catalog,votes");
      return fn(
        async (sql, args = []) =>
          (await tx.query<Record<string, any>>(sql, args)).rows,
      );
    });
  }
  if (!connectionString || connectionString === process.env.DATABASE_URL) {
    throw Error("Separate admin database credentials required");
  }
  const url = new URL(connectionString);
  if (!["postgres:", "postgresql:"].includes(url.protocol))
    throw Error("Invalid database URL");
  const client = new Client({
    user: decodeURIComponent(url.username),
    password: decodeURIComponent(url.password),
    host: url.hostname,
    port: Number(url.port || 5432),
    database: decodeURIComponent(url.pathname.slice(1)),
    ssl: { rejectUnauthorized: true },
    connectionTimeoutMillis: 5000,
    statement_timeout: 30000,
  });
  await client.connect();
  try {
    await client.query("BEGIN");
    await client.query("SET LOCAL search_path=pg_catalog,votes");
    const result = await fn(
      async (sql, args = []) => (await client.query(sql, args)).rows,
    );
    await client.query("COMMIT");
    return result;
  } catch (error) {
    await client.query("ROLLBACK");
    throw error;
  } finally {
    await client.end();
  }
}
