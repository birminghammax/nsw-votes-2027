import test from "node:test";
import assert from "node:assert/strict";
import { Client } from "pg";
import { closeDatabase, getHistoricalCoverage } from "../app/data.ts";

test("hosted reads await shutdown even after a query failure", async (t) => {
  process.env.REQUIRE_DATABASE = "1";
  process.env.DATABASE_URL = "postgres://test@localhost/fixture";
  t.after(closeDatabase);
  const clients = new Set();
  const events = [];
  let fail = false;
  t.mock.method(Client.prototype, "connect", async function () {
    clients.add(this);
  });
  t.mock.method(Client.prototype, "query", async (sql) => {
    if (sql === "ROLLBACK") events.push("rollback");
    if (fail && sql.startsWith("select")) throw new Error("query failed");
    return { rows: [{ items: [] }] };
  });
  t.mock.method(Client.prototype, "end", async () => {
    await new Promise((resolve) => setImmediate(resolve));
    events.push("closed");
  });
  assert.deepEqual(await getHistoricalCoverage(), []);
  assert.deepEqual(events, ["rollback", "closed"]);
  fail = true;
  await assert.rejects(getHistoricalCoverage(), /query failed/);
  assert.deepEqual(events, ["rollback", "closed", "rollback", "closed"]);
  assert.equal(clients.size, 2);
});

test("history-only staging rejects unsafe snapshots before reading data", async (t) => {
  process.env.REQUIRE_DATABASE = "1";
  process.env.DATABASE_URL = "postgres://test@localhost/fixture";
  process.env.STAGING_HISTORY_ONLY = "1";
  t.after(async () => {
    delete process.env.STAGING_HISTORY_ONLY;
    await closeDatabase();
  });
  const queries = [];
  t.mock.method(Client.prototype, "connect", async () => {});
  t.mock.method(Client.prototype, "end", async () => {});
  t.mock.method(Client.prototype, "query", async (sql) => {
    queries.push(sql);
    return { rows: [{}] };
  });
  await assert.rejects(getHistoricalCoverage(), /Staging snapshot unavailable/);
  assert.match(queries[1], /REPEATABLE READ, READ ONLY/);
  assert.match(queries[3], /votes_staging.*votes_read.*votes\.publications.*votes\.weekly_reports/);
  assert.deepEqual(queries.slice(4), ["ROLLBACK"]);
});
