import { cache } from "react";
import { Client, Pool } from "pg";
import { PGlite } from "@electric-sql/pglite";
import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import type { Data, Forecast, DrawMatrix, Boundaries } from "./types";
import * as sql from "./queries.ts";

async function initialise() {
  if (process.env.DATABASE_URL) {
    const config = {
      connectionString: process.env.DATABASE_URL,
      connectionTimeoutMillis: 5000,
      statement_timeout: 15000,
    };
    // Workers cannot share TCP sockets across requests. Pool.release(true)
    // starts closing asynchronously, which can outlive the request.
    if (process.env.REQUIRE_DATABASE === "1") {
      return async () => {
        const client = new Client(config);
        await client.connect();
        return { query: client.query.bind(client), release: () => client.end() };
      };
    }
    return new Pool({ ...config, max: 4 });
  }
  if (process.env.PGLITE_SNAPSHOT)
    return new PGlite({
      loadDataDir: new Blob([await readFile(process.env.PGLITE_SNAPSHOT)]),
    });
  if (process.env.REQUIRE_DATABASE === "1") throw Error("Database required");
  const db = new PGlite();
  const dir = path.resolve(process.cwd(), "../db/migrations");
  for (const name of (await readdir(dir))
    .filter((n) => n.endsWith(".sql"))
    .sort())
    await db.exec(await readFile(path.join(dir, name), "utf8"));
  return db;
}
let database: ReturnType<typeof initialise> | undefined;
export async function closeDatabase() {
  const db = await database;
  database = undefined;
  if (db instanceof PGlite) await db.close();
  else if (typeof db !== "function") await db?.end();
}
type ReadRows = <T>(query: string, args?: unknown[]) => Promise<T[]>;
async function read<T>(run: (rows: ReadRows) => Promise<T>) {
  const db = await (database ??= initialise());
  const work = async (
    query: (q: string, args: unknown[]) => Promise<{ rows: unknown[] }>,
  ) => {
    await query(
      "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY",
      [],
    );
    await query("SET LOCAL search_path=pg_catalog,votes", []);
    return run(async <T>(q: string, args: unknown[] = []) => {
      const { rows } = await query(
        "select coalesce(json_agg(x),'[]') as items from (" + q + ") x",
        args,
      );
      return (rows[0] as { items: T[] }).items;
    });
  };
  if (db instanceof PGlite)
    return db.transaction((tx) => work((q, a) => tx.query(q, a)));
  const client = typeof db === "function" ? await db() : await db.connect();
  try {
    await client.query("BEGIN");
    return await work((q, a) => client.query(q, a));
  } finally {
    try {
      await client.query("ROLLBACK");
    } finally {
      await client.release();
    }
  }
}
const safe = (url: string | null) =>
  url && /^https?:\/\//i.test(url) ? url : null;
export const getData = cache(async (): Promise<Data> =>
  read(async (rows) => {
    const history = await rows<Forecast>(sql.publications);
    const [selection] = await rows<Record<string, string>>(
      "select * from active_override",
    );
    const latest = (kind: Forecast["kind"]) =>
      history.find(
        (f) =>
          f.kind === kind &&
          (!selection || selection[kind.toLowerCase()] === f.id),
      ) ?? null;
    const forecast = latest("ELECTION_DAY"),
      nowcast = latest("NOWCAST"),
      average = latest("POLLING_AVERAGE");
    const polls = await rows<Data["polls"][number]>(sql.polls, [
      forecast?.id ?? null,
    ]);
    for (const p of polls) p.links = p.links.filter(safe);
    const districts = await rows<Data["districts"][number]>(sql.districts);
    for (const d of districts) for (const r of d.results) r.url = safe(r.url);
    const sources = await rows<Data["sources"][number]>(
      "select name,category,homepage from sources order by name",
    );
    for (const s of sources) s.homepage = safe(s.homepage);
    const events = await rows<Data["events"][number]>(
      "select event_day as day,label,url from public_events join retrievals on retrieval_id=id where tier='VERIFIED' and url is not null",
    );
    const reports = await rows<{
      published_at: string;
      body: string;
      comparisons: unknown[];
      id: string;
    }>(
      "select published_at,body,comparisons,forecast_id::text id from weekly_reports where published_at<=now() order by published_at desc",
    );
    const [{ checked, digest }] = await rows<{ checked: string | null; digest: string | null }>(
      `select max(last_checked_at) checked, (
        select t.digest from boundary_sets b join retrievals t on t.id=b.geometry_source
        where b.code='NSW-2021' and t.tier='VERIFIED' and b.district_count=93
          and (select count(*) from district_geometries g where g.retrieval_id=t.id
               and g.boundary_code=b.code)=93
      ) digest from sources`,
    );
    return {
      history,
      forecast,
      nowcast,
      average,
      districts,
      polls,
      sources,
      checked,
      boundaryDigest: digest,
      fieldwork:
        polls
          .flatMap((p) => (p.field_end ? [p.field_end] : []))
          .sort()
          .at(-1) ?? null,
      demo: [forecast, nowcast, average].some((f) => f?.demo),
      events: events.filter((e) => safe(e.url)),
      reports: reports.flatMap((r) =>
        history
          .filter((f) => f.id === r.id)
          .map((f) => ({ ...r, demo: f.demo })),
      ),
    };
  }),
);
export const getHistoricalCoverage = () =>
  read((rows) => rows<{ year: string; districts: number }>(sql.historicalCoverage));

export const getBoundaries = () =>
  read(
    async (rows) =>
      ({
        type: "FeatureCollection",
        features: await rows(sql.boundaries),
      }) as Boundaries,
  );
export const getDraws = (id: string) =>
  read(async (rows) => (await rows<DrawMatrix>(sql.matrix, [id]))[0] ?? null);
