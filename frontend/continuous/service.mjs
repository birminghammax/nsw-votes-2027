// The runner can submit data only. It has no Cloudflare account token.
import { DurableObject } from "cloudflare:workers";
import { validate, version as original } from "../app/scenarios/contract.ts";
import { forecastSummary } from "../app/scenarios/choices.ts";
import calendar from "./calendar.json";
import { health } from "./health.mjs";

const benchmark = "df8e1ff4fd6ea194f9a5481b1300f9fcfe05ba0283906fdbfa0004f0d87a7413";
const districts = "3ae1160bdb3c22ef585d21b8d8dcd6efa020b78cf1d8838f5f9aa21a97a680f6";
const snapshot = /^\/snapshots\/([a-f0-9]{64})\.json$/;
const encode = s => new TextEncoder().encode(s);
const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const digest = async s => Array.from(
  new Uint8Array(await crypto.subtle.digest("SHA-256", encode(s))),
  n => n.toString(16).padStart(2, "0")).join("");
const reply = (data, status = 200) => Response.json(data, {
  status, headers: { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" }
});
const missing = () => reply(null, 404);
const conflict = () => reply(null, 409);

async function signed(request, path, key) {
  const stamp = request.headers.get("X-Time");
  const signature = request.headers.get("X-Signature");
  if (!/^\d{10}$/.test(stamp) || Math.abs(Date.now()/1000 - Number(stamp)) > 120 ||
      !signature || signature.length !== 88 ||
      Number(request.headers.get("Content-Length")) > 3000000) return false;
  const body = await request.clone().text();
  if (body.length > 3000000) return false;
  const message = ["nsw-votes-2027", stamp, request.method, path, await digest(body)].join("\n");
  const pub = await crypto.subtle.importKey("raw", bytes(key), "Ed25519", false, ["verify"]);
  return crypto.subtle.verify("Ed25519", pub, bytes(signature), encode(message));
}

export default {
  async fetch(request, env) {
    const { pathname: path } = new URL(request.url);
    const read = request.method === "GET";
    if (!(read && (snapshot.test(path) || path === "/forecast.json" || path === "/health.json" || /^\/archive\/\d{8}-(v1|[a-f0-9]{16})$/.test(path)))) {
      if (!(read && path === "/private" || request.method === "POST" &&
          ["/store", "/publish", "/confirm", "/rollback", "/monitor"].includes(path))) return missing();
      try {
        if (!await signed(request, path, env.PUBLISHER_PUBLIC_KEY)) return missing();
      } catch { return missing(); }
    }
    return env.ARCHIVE.getByName("path-a-2027").fetch(request);
  }
};

function check(ok) { if (!ok) throw Error("Invalid release"); }
function date(s) {
  return typeof s === "string" && /^\d{4}-\d\d-\d\d$/.test(s) &&
    new Date(s).toISOString().slice(0, 10) === s;
}
function instant(s) {
  return typeof s === "string" && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$/.test(s)
    && Number.isFinite(Date.parse(s)) && Date.parse(s) <= Date.now() + 120000;
}
function credit({pollster, published, reported, url, credit}, cutoff) {
  check(date(published) && date(reported) && published <= cutoff && reported <= cutoff);
  check(typeof pollster === "string" && pollster.length > 0 && pollster.length <= 90);
  if (url !== null) {
    const u = new URL(url);
    check(u.protocol === "https:" && !u.username && !u.password && url.length <= 600);
  }
  check(credit === null || typeof credit === "string" && credit.length <= 200);
  return {pollster, published, reported, url, credit};
}

// Revalidate the same closed aggregate consumed by the browser. Never reflect a
// supplied summary, source extension, private receipt or executable payload.
async function prepare(body, old) {
  const {checked, partial, aggregate, updated, average, sources} = body;
  check(typeof partial === "boolean");
  check(!old && checked === null || instant(checked) && (!old?.checked || Date.parse(checked) > Date.parse(old.checked)));
  const id = crypto.randomUUID();
  if (aggregate === undefined) {
    check(old);
    return {...old, id, checked, partial};
  }
  check(typeof aggregate === "string" && aggregate.length <= 2000000);
  const hash = await digest(aggregate);
  const data = JSON.parse(aggregate);
  const {version, cutoff} = data;
  if (!old) check(hash === benchmark && version === original && updated === cutoff);
  else check(/^\d{8}-[0-9a-f]{16}$/.test(version) && version !== old.version &&
    cutoff >= old.cutoff && instant(updated) && Date.parse(updated) >= Date.parse(old.updated));
  check(await digest(JSON.stringify(data.districts)) === districts);
  validate(data, version, data.districts.map(d => d.name));
  check(Array.isArray(average) && average.length === 5 && average.every(x => Number.isFinite(x) && x >= 0 && x <= 1)
    && Math.abs(average.reduce((a,b) => a+b,0)-1) < 1e-8);
  check(Array.isArray(sources) && sources.length > 0 && sources.length <= 150);
  const previous = old ? {version:old.version, updated:old.updated, summary:old.summary} : null;
  return {id, hash, version, cutoff, checked, updated, partial, previous, average,
    sources:sources.map(s => credit(s, cutoff)), summary:forecastSummary(data)};
}

export class Archive extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec("CREATE TABLE IF NOT EXISTS intake(rev INTEGER PRIMARY KEY, encrypted TEXT NOT NULL)");
    this.sql.exec("CREATE TABLE IF NOT EXISTS snapshots(hash TEXT PRIMARY KEY, payload TEXT NOT NULL)");
    this.sql.exec("CREATE TABLE IF NOT EXISTS releases(seq INTEGER PRIMARY KEY, id TEXT UNIQUE, hash TEXT, info TEXT, status TEXT, deadline INTEGER)");
    this.sql.exec("CREATE INDEX IF NOT EXISTS by_hash ON releases(hash,status)");
    this.sql.exec("CREATE TABLE IF NOT EXISTS monitor(ts INTEGER PRIMARY KEY, status TEXT)");
  }
  one(sql, ...args) { return this.sql.exec(sql, ...args).toArray()[0]; }
  revision() { return this.one("SELECT max(rev) AS n FROM intake").n ?? 0; }
  current() {
    return this.one("SELECT * FROM releases WHERE status!='withdrawn' ORDER BY seq DESC LIMIT 1");
  }
  expire() {
    const head = this.current();
    if (head?.status === "pending" && head.deadline <= Date.now())
      this.sql.exec("UPDATE releases SET status='withdrawn' WHERE seq=?", head.seq);
  }
  health(heartbeat) {
    const last = this.one("SELECT info FROM releases WHERE status='verified' ORDER BY seq DESC LIMIT 1");
    return health(calendar, Date.now(), heartbeat, last && JSON.parse(last.info));
  }
  async alarm() {
    // One alarm per Durable Object. A pending rollback always takes precedence.
    this.expire();
    const head = this.current();
    if (head?.status === "pending") return this.ctx.storage.setAlarm(head.deadline);
    const now = Date.now();
    const report = this.health(now);
    this.sql.exec("INSERT OR REPLACE INTO monitor VALUES (?,?)", now, report.status);
    if (report.status === "overdue") console.error("NSW collection overdue", report.due);
    if (now < Date.parse(calendar.close)) await this.ctx.storage.setAlarm(now + 15 * 60_000);
  }
  async fetch(request) {
    this.expire();
    const path = new URL(request.url).pathname;
    const match = path.match(snapshot);
    if (match) {
      const row = this.one("SELECT payload FROM snapshots WHERE hash=? AND EXISTS (SELECT 1 FROM releases WHERE hash=? AND status!='withdrawn')", match[1], match[1]);
      if (!row) return missing();
      return new Response(row.payload, {headers:{
        "Content-Type":"application/json", "X-Content-Type-Options":"nosniff",
        "Cache-Control":"public, max-age=300, immutable", Link:'</sources>; rel="describedby"'
      }});
    }
    if (path === "/forecast.json") {
      const head = this.current();
      return head ? reply(JSON.parse(head.info)) : missing();
    }
    if (path === "/health.json") {
      const report = this.health(this.one("SELECT max(ts) AS ts FROM monitor").ts);
      return reply(report, ["unavailable", "overdue", "monitor delayed"].includes(report.status) ? 503 : 200);
    }
    if (path.startsWith("/archive/")) {
      const version = path.slice(9);
      const head = this.current();
      if (head && JSON.parse(head.info).version === version) return reply(JSON.parse(head.info));
      const row = this.one("SELECT info FROM releases WHERE status='verified' AND json_extract(info,'$.version')=? ORDER BY seq DESC LIMIT 1", version);
      return row ? reply({...JSON.parse(row.info), archived:true}) : missing();
    }
    if (path === "/private") {
      const last = this.one("SELECT * FROM intake ORDER BY rev DESC LIMIT 1");
      const head = this.current();
      return reply({revision:this.revision(), encrypted:last?.encrypted ?? null,
        pending:head?.status === "pending" ? head.id : null});
    }
    const body = await request.json();
    const head = this.current();
    if (path === "/confirm" || path === "/rollback") {
      if (head?.status !== "pending" || body.id !== head.id) return conflict();
      this.sql.exec("UPDATE releases SET status=? WHERE seq=?",
        path === "/confirm" ? "verified" : "withdrawn", head.seq);
      return reply({ok:true});
    }
    if (head?.status === "pending" || this.revision() !== body.revision) return conflict();
    if (path === "/monitor") {
      await this.ctx.storage.setAlarm(Date.now() + 1000);
      return reply({ok:true});
    }
    if (path === "/store") {
      if (typeof body.encrypted !== "string" || body.encrypted.length > 1500000 ||
          !/^[a-zA-Z0-9+/]+=*$/.test(body.encrypted)) return reply(null, 422);
      const revision = body.revision + 1;
      this.sql.exec("INSERT INTO intake VALUES (?,?)", revision, body.encrypted);
      return reply({revision});
    }
    if (path !== "/publish" || (head?.id ?? null) !== body.expected) return conflict();
    return this.ctx.blockConcurrencyWhile(async () => {
      if (this.current()?.id !== head?.id || this.revision() !== body.revision) return conflict();
      let next;
      try { next = await prepare(body, head && JSON.parse(head.info)); }
      catch { return reply(null, 422); }
      // Set the watchdog before exposing the candidate. A lost runner, broken
      // page or missed confirmation automatically restores the previous head.
      const deadline = Date.now() + 300000;
      await this.ctx.storage.setAlarm(deadline);
      this.ctx.storage.transactionSync(() => {
        if (body.aggregate) this.sql.exec("INSERT OR IGNORE INTO snapshots VALUES(?,?)", next.hash, body.aggregate);
        this.sql.exec("INSERT INTO releases(id,hash,info,status,deadline) VALUES(?,?,?,'pending',?)",
          next.id, next.hash, JSON.stringify(next), deadline);
      });
      return reply(next);
    });
  }
}
