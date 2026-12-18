// Fully isolated failure injection. No remote HTTP client or configured key.
// From frontend run node continuous/rehearse.mjs with the December export present.
import assert from "node:assert/strict";
import { generateKeyPairSync, sign } from "node:crypto";
import { readFile } from "node:fs/promises";
import { build } from "esbuild";
import { Miniflare, convertV4MiniflareOptions } from "miniflare";
import { digest } from "../check-history.mjs";
import { reviewedHash } from "../path-a/release.mjs";

const original = await readFile("../.local-data/path-a/aggregate.json", "utf8");
assert.equal(digest(original), reviewedHash);
const {privateKey, publicKey} = generateKeyPairSync("ed25519");
const key = Buffer.from(publicKey.export({format:"jwk"}).x, "base64url").toString("base64");
const result = await build({
  entryPoints:["continuous/service.mjs"], bundle:true, format:"esm", write:false,
  external:["cloudflare:workers"],
});
const worker = new Miniflare(convertV4MiniflareOptions({
  host:"127.0.0.1", port:0, script: result.outputFiles[0].text, scriptPath:"service.js",
  modules:true, compatibilityDate:"2026-12-01", bindings:{PUBLISHER_PUBLIC_KEY:key},
  durableObjects:{ARCHIVE:{className:"Archive",useSQLite:true}},
}));

async function request(path, data, expected=200, authorized=true) {
  const method = data === undefined ? "GET" : "POST";
  const body = JSON.stringify(data);
  const at = Math.floor(Date.now()/1000).toString();
  const message = ["nsw-votes-2027", at, method, path, digest(body??"")].join("\n");
  const signature = sign(null, Buffer.from(message), privateKey).toString("base64");
  const headers = authorized ? {"X-Time":at, "X-Signature":signature} : {};
  const response = await worker.dispatchFetch("http://127.0.0.1" + path, {method, headers, body});
  assert.equal(response.status, expected, method+" "+path);
  return response.json();
}
try {
  assert.equal((await worker.ready).hostname,"127.0.0.1");
  await request("/private", undefined, 404, false);
  await request("/publish", {}, 404, false);
  await request("/forecast.json", undefined, 404);
  const revision = 1;
  const state = {revision:0, encrypted:Buffer.from("isolated-test").toString("base64")};
  await request("/store", state);
  await request("/store", state, 409);
  const day = "2026-12-18";
  const seed = {aggregate:original, revision, expected:null, checked:null, updated:day, partial:false,
    sources:[{pollster:"Test only",reported:day,published:day,credit:null,url:null}],
    average:[.2,.2,.2,.2,.2]};
  const baseline = await request("/publish",seed);
  await request("/confirm",{id:baseline.id});
  const now = new Date().toISOString();
  const candidate = {...seed, expected:baseline.id, updated:now, checked:now};
  const study = {...JSON.parse(original), version:"20261218-aaaaaaaaaaaaaaaa"};
  const push = data => ({...candidate, aggregate:JSON.stringify(data)});
  await request("/publish",push({...study,draws:50}),422);
  await request("/publish",push({...study,privateObservations:[]}),422);
  await request("/publish",push({...study,version:"fixture-v1"}),422);
  const first = await request("/publish",push(study));
  await request("/publish",push(study),409);
  await request("/confirm",{id:baseline.id},409);
  const head = () => request("/forecast.json",undefined,200,false);
  assert.equal((await head()).hash,first.hash);
  await request("/rollback",{id:first.id});
  assert.deepEqual(await head(),baseline);
  await request("/snapshots/"+first.hash+".json",undefined,404);
  await request("/archive/"+first.version,undefined,404);
  const published = await request("/publish",push(study));
  await request("/confirm",{id:published.id});
  const quiet = await request("/publish",{
    revision, expected:published.id, partial:true, checked:new Date(Date.now()+1000).toISOString(),
  });
  await request("/confirm",{id:quiet.id});
  const live = await head();
  assert.equal(live.updated,now);
  assert.equal(live.checked,quiet.checked);
  assert.equal(live.hash,published.hash);
  assert.equal(live.previous.version,baseline.version);
  assert.equal((await request("/archive/"+baseline.version)).archived,true);
  assert.ok(!JSON.stringify(live).includes(state.encrypted));
  await request("/monitor",{revision},404,false);
  await request("/monitor",{revision});
  await new Promise(done => setTimeout(done,2000));
  assert.ok((await request("/health.json")).lastMonitor);
  console.log("Isolated Worker verified signatures, validation, conflicts, rollback, archive and quiet checks");
} finally {
  await worker.dispose();
}
