import test from "node:test";
import assert from "node:assert/strict";
import { GET, POST } from "../app/api/admin/route.ts";
import { GET as backup } from "../app/api/admin/backup/route.ts";
import { transaction } from "../admin-db.ts";
const origin = "http://localhost:3169";
const password = "test-only!".repeat(4);
delete process.env.ADMIN_DATABASE_URL;
Object.assign(process.env, {
  ADMIN_USER: "fixture",
  ADMIN_PASSWORD: password,
  ADMIN_TEST_MEMORY: "1",
  ADMIN_ORIGIN: origin,
});
const headers = {
  authorization:
    "Basic " + Buffer.from("fixture:" + password).toString("base64"),
  host: "localhost:3169",
  origin,
  "x-nsw-admin": "1",
  "content-type": "application/json",
};
const get = (extra = {}) =>
  new Request(origin + "/api/admin", { headers: { ...headers, ...extra } });
const post = (payload, extra = {}) =>
  POST(
    new Request(origin + "/api/admin", {
      method: "POST",
      headers: { ...headers, ...extra },
      body: JSON.stringify(payload),
    }),
  );
test("Admin routes reject bad credentials and cross-origin or unmarked mutations", async () => {
  for (const handler of [GET, backup]) {
    assert.equal((await handler(get({ authorization: "" }))).status, 401);
    assert.equal((await handler(get({ host: "bad.invalid" }))).status, 401);
  }
  assert.equal(
    (await post({ action: "preview" }, { authorization: "Basic abc" })).status,
    401,
  );
  for (const h of [{ origin: "https://bad.invalid" }, { "x-nsw-admin": "0" }])
    assert.equal((await post({ action: "preview" }, h)).status, 403);
});
test("Reject malformed submissions before touching storage", async () => {
  for (const payload of [
    { action: "preview", unknown: true },
    { action: "upload", source: "YouGov", format: "pdf", base64: "bm8=" },
    {
      action: "settings",
      paused: false,
      email_enabled: false,
      threshold_pp: 1,
      model: { draws: 25 },
    },
    {
      action: "review",
      tier: "VERIFIED",
      duplicate_of: "1",
      poll_id: "2",
      reason: "fixture",
      revision: 1,
    },
    {
      action: "poll",
      source: "YouGov",
      poll: { pollster: "YouGov", scope: "FEDERAL" },
    },
  ])
    assert.equal((await post(payload)).status, 400);
});
test("Audited changes, queue, duplicate exclusion, snapshot export and private response", async () => {
  const res = await GET(get());
  assert.equal(res.status, 200);
  assert.match(res.headers.get("cache-control"), /no-store/);
  const data = await res.json();
  assert.equal(data.sources.length, 20);
  const { last_checked_at, ...source } = data.sources.find(
    (s) => s.name === "YouGov",
  );
  for (const payload of [
    { ...source, action: "source", min_interval_seconds: 30 },
    {
      action: "settings",
      paused: true,
      email_enabled: false,
      threshold_pp: 4,
      model: { house_bias: { YouGov: { Labor: 0.01 } } },
    },
    { action: "preview" },
    {
      action: "upload",
      format: "csv",
      source: "YouGov",
      base64: Buffer.from("scope,house").toString("base64"),
    },
  ]) {
    assert.equal((await post(payload)).status, 200);
  }
  await transaction(async (q) => {
    const [firm] = await q("SELECT id FROM sources WHERE name='YouGov'");
    for (const wave of ["1", "2"]) {
      const [t] = await q(
        "INSERT INTO retrievals(source_id,url,method,tier) VALUES ($1,'https://fixture.invalid/','UPLOAD','PROVISIONAL') RETURNING id",
        [firm.id],
      );
      const [p] = await q(
        "INSERT INTO polls(pollster,wave_key,jurisdiction,house) VALUES ($1,repeat($2,64),'NSW_STATE','ASSEMBLY') RETURNING id",
        [firm.id, wave],
      );
      await q(
        `INSERT INTO poll_revisions(poll_id,revision,published_at,field_start,field_end,sample_size,mode,population,questions,estimates,parser_version,change_reason,primary_retrieval)
 VALUES ($1,1,'2024-01-03','2024-01-01','2024-01-02',100,'test','test','{"questionnaire":"test","partial":false}','{"primary":{"Labor":0.5,"Coalition":0.5}}','test','test',$2)`,
        [p.id, t.id],
      );
      await q(
        "INSERT INTO reviews(poll_id,revision,tier,reviewer,reason) VALUES ($1,1,'PROVISIONAL','test','test')",
        [p.id],
      );
    }
  });
  const review = {
    action: "review",
    poll_id: "1",
    tier: "VERIFIED",
    reason: "test",
    revision: 1,
  };
  assert.equal((await post(review)).status, 200);
  assert.equal(
    (
      await post({
        ...review,
        poll_id: "2",
        tier: "EXCLUDED",
        duplicate_of: "1",
      })
    ).status,
    200,
  );
  const after = await (await GET(get())).json();
  assert.equal(after.settings.paused, true);
  assert.equal(after.polls[0].tier, "EXCLUDED");
  assert.equal(after.jobs.length, 2);
  assert.equal(after.audit.length, 6);
  const download = await backup(get());
  assert.equal(download.status, 200);
  const snapshot = await download.json();
  assert.equal(snapshot.tables.sources.length, 20);
  assert.equal(snapshot.tables.audit_log.length, 7);
  assert.equal(snapshot.tables.electorates.length, 93);
  assert.ok(snapshot.sequences.length);
});
