import test from "node:test";
import assert from "node:assert/strict";
import { PGlite } from "@electric-sql/pglite";
import { readFile, readdir, writeFile, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
  getData,
  getHistoricalCoverage,
  getDraws,
  getBoundaries,
  closeDatabase,
} from "../app/data.ts";
import * as sql from "../app/queries.ts";

test("public projection in disposable PostgreSQL", async (t) => {
  delete process.env.DATABASE_URL;
  t.after(closeDatabase);
  const db = new PGlite();
  const migrations = "../db/migrations";
  for (const name of (await readdir(migrations))
    .filter((n) => n.endsWith(".sql"))
    .sort())
    await db.exec(await readFile(join(migrations, name), "utf8"));
  await db.exec(`SET search_path=votes,pg_catalog;
 INSERT INTO sources(name,category,last_checked_at) VALUES ('Test firm','test',now());
 INSERT INTO retrievals(source_id,method,tier,digest,url)
 SELECT id,'UPLOAD','VERIFIED',repeat('1',64),'javascript:alert(1)' FROM sources WHERE name='Test firm';
 INSERT INTO localities SELECT 'NSW-2021',name,'Fixture','0000',1 FROM electorates ORDER BY name LIMIT 2;
 INSERT INTO polls(pollster,wave_key,jurisdiction,house)
 SELECT source_id,'fixture','NSW_STATE','ASSEMBLY' FROM retrievals;
 INSERT INTO poll_revisions(poll_id,revision,estimates,parser_version,change_reason,primary_retrieval,published_at,field_end)
 VALUES(1,1,'{"primary":{"Labor":0.5,"Coalition":0.5}}','test','test',1,now(),'2025-03-01');
 INSERT INTO reviews(poll_id,revision,tier,reviewer,reason) VALUES(1,1,'QUARANTINED','test','test');
 INSERT INTO forecasts(election,house,kind,as_of,model_version,seed,manifest_key,manifest_hash,statewide,synthetic)
 VALUES('2027','ASSEMBLY','ELECTION_DAY',now(),'test',0,'private',repeat('1',64),'{}',true);
 INSERT INTO electorate_forecasts(forecast_id,contest_id,election,win_probabilities,tcp_pairs,margin_intervals)
 SELECT 1,id,election,'{"Labor":0.5,"Coalition":0.5}','{"Labor v Coalition":1}','{"margin":0.01,"flip":0.5}' FROM contests
 WHERE election='2027' AND house='ASSEMBLY';`);
  assert.deepEqual((await db.query(sql.publications)).rows, []);
  assert.deepEqual((await db.query(sql.polls, [null])).rows, []);
  const counts = Array(94).fill(0);
  counts[0] = counts[93] = 25000;
  const distribution = {
    counts,
    mean: 46.5,
    mode: 0,
    quantiles: [0, 0, 0, 93, 93],
  };
  await db.query(
    "INSERT INTO simulations VALUES(1,50000,'private',repeat('2',64),25000,25000,0,0,$1)",
    [JSON.stringify({ Labor: distribution, Coalition: distribution })],
  );
  await db.exec(`INSERT INTO reviews(poll_id,revision,tier,reviewer,reason) VALUES(1,1,'VERIFIED','test','test');
 INSERT INTO public_draws SELECT 1,array_agg(name order by name),ARRAY['Labor','Coalition'],
 decode(repeat('00',2325000)||repeat('01',2325000),'hex') FROM electorates;
 INSERT INTO publications(forecast_id,snapshot_key,digest) VALUES(1,'private',repeat('1',64));`);
  const dir = await mkdtemp(join(tmpdir(), "votes-test-"));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const bytes = new Uint8Array(await (await db.dumpDataDir()).arrayBuffer());
  await db.close();
  process.env.PGLITE_SNAPSHOT = join(dir, "test.tar.gz");
  await writeFile(process.env.PGLITE_SNAPSHOT, bytes);
  if (process.env.SAVE_BROWSER_TEST === "1")
    await writeFile("../.local-data/browser-test.tar.gz", bytes);
  const data = await getData();
  assert.equal(data.districts.length, 93);
  assert.equal(data.boundaryDigest, null);
  assert.deepEqual(await getHistoricalCoverage(), []);
  assert.equal(data.districts.filter((d) => d.places.length).length, 2);
  assert.equal(data.demo, true);
  assert.equal(data.forecast.probabilities.Labor, 0.5);
  assert.equal(Object.keys(data.forecast.seats).length, 93);
  assert.equal(data.polls.length, 1);
  assert.deepEqual(data.polls[0].links, []);
  assert.equal(data.fieldwork, "2025-03-01");
  assert.ok(!JSON.stringify(data).includes("private"));
  assert.equal((await getBoundaries()).features.length, 0);
  assert.equal(await getDraws("2"), null);
  assert.equal(
    Buffer.from((await getDraws("1")).winners, "base64").length,
    4650000,
  );
});
