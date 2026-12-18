import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import { PGlite } from "@electric-sql/pglite";

// Isolated constraint fixtures only. Never connect to an external database.
test("migrate an empty PostgreSQL database and exercise integrity rules", async t => {
  const db = new PGlite();
  t.after(() => db.close());
  const sql = query => db.exec(query);
  for (const file of (await readdir("migrations")).filter(f => f.endsWith(".sql")).sort()) {
    await sql(await readFile("migrations/" + file, "utf8"));
  }
  await sql("SET search_path = votes, pg_catalog");
  const count = async table => (await db.query("SELECT count(*)::int AS n FROM " + table)).rows[0].n;
  assert.equal(await count("electorates"), 93);
  for (const year of [2023,2027]) {
    assert.equal(await count(`contests WHERE election='${year}' AND house='ASSEMBLY'`),93);
  }
  assert.equal(await count("contests WHERE house='COUNCIL' AND vacancies=21"),1);
  assert.equal(await count("sources WHERE enabled"),0);
  assert.equal(await count("elections WHERE polling_day='2027-03-13'"),1);
  await t.test("poll provenance, jurisdiction and revision history", async () => {
    await sql(`INSERT INTO sources(name,category) VALUES ('TEST','test');
      INSERT INTO retrievals(source_id,method,tier)
        SELECT id,'UPLOAD','PROVISIONAL' FROM sources WHERE name='TEST';
      INSERT INTO polls(pollster,wave_key,jurisdiction,house)
        SELECT source_id,'fixture','NSW_STATE','ASSEMBLY' FROM retrievals;`);
    await assert.rejects(sql("INSERT INTO polls(pollster,wave_key,jurisdiction,house) VALUES (1,'x','FED','ASSEMBLY')"),/check constraint/);
    const rev = (n,value) => sql(`INSERT INTO poll_revisions
      (poll_id,revision,estimates,parser_version,change_reason,primary_retrieval,published_at)
      VALUES(1,${n},'{"primary":{"fixture":${value}}}','test','test',1,now())`);
    await assert.rejects(rev(1,2),/Invalid share/);
    await rev(1,null);
    await assert.rejects(rev(3,null),/foreign key/);
    await rev(2,null);
    await assert.rejects(sql("DELETE FROM poll_revisions"),/append-only/);
    await sql("INSERT INTO reviews(poll_id,revision,tier,reviewer,reason) VALUES(1,2,'QUARANTINED','test','test')");
  });
  await t.test("publication requires reconciled simulations and complete district coverage", async () => {
    await sql(`INSERT INTO forecasts(election,house,kind,as_of,model_version,seed,manifest_key,manifest_hash,statewide)
      VALUES('2027','ASSEMBLY','NOWCAST',now(),'test',0,'fixture',repeat('0',64),'{}')`);
    const link = id => sql(`INSERT INTO forecast_polls(forecast_id,poll_id,review_id,weight) VALUES(1,1,${id},1)`);
    await assert.rejects(link(1),/foreign key/);
    await sql("INSERT INTO reviews(poll_id,revision,tier,reviewer,reason) VALUES(1,1,'VERIFIED','test','test')");
    await assert.rejects(link(2),/Ineligible/);
    await sql("INSERT INTO reviews(poll_id,revision,tier,reviewer,reason) VALUES(1,2,'VERIFIED','test','test')");
    await link(3);
    const publish = "INSERT INTO publications(forecast_id,snapshot_key,digest) VALUES(1,'test',repeat('0',64))";
    const sim = (n,h) => sql(`INSERT INTO simulations VALUES(1,${n},'test',repeat('0',64),0,0,0,${h},'{}')`);
    await assert.rejects(sim(49999,49999),/check constraint/);
    await assert.rejects(sim(50000,1),/check constraint/);
    await sim(50000,50000);
    const seats = (year,p) => sql(`INSERT INTO electorate_forecasts(forecast_id,contest_id,election,win_probabilities)
      SELECT 1,id,election,'{"fixture":${p}}' FROM contests WHERE election='${year}' AND house='ASSEMBLY'`);
    await assert.rejects(seats(2023,1),/foreign key/);
    await assert.rejects(seats(2027,0),/sum to one/);
    await assert.rejects(sql(publish),/93 districts/);
    await seats(2027,1);
    await sql(publish);
    await assert.rejects(seats(2027,1),/already published/);
    await assert.rejects(sql("UPDATE forecasts SET seed=1"),/append-only/);
    await assert.rejects(sql("TRUNCATE audit_log"),/append-only/);
  });
});
