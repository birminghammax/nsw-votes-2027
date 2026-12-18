import assert from "node:assert/strict";
import { createHash, randomBytes } from "node:crypto";
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { build } from "esbuild";
import { compile } from "@tailwindcss/node";
import { geoIdentity, geoPath } from "d3";

const root = resolve(import.meta.dirname, "..");
const local = resolve(root, "../.local-data");
const seal = "cb74b1e750f5d4c1d1ad0eb08dd70188f3de2e36364faf18e3c0409bf38f9e42";
const sum = (xs) => xs.reduce((a, b) => a + b, 0);
const near = (x, y) =>
  assert(Math.abs(x - y) < 1e-8, "Inconsistent simulation totals");

async function verified(name, hash, folder = "pass4b") {
  const bytes = await readFile(resolve(local, folder, name));
  assert.equal(
    createHash("sha256").update(bytes).digest("hex"),
    hash,
    name + " failed freeze check",
  );
  return bytes;
}

function summarise({ road, seats, entry }, names) {
  const {
    draws,
    counts,
    seat_distribution: distribution,
    win,
    tipping_counts: tipping,
  } = road;
  assert.equal(draws, 50000);
  assert.equal(sum(Object.values(counts)), draws);
  assert.deepEqual(Object.keys(seats), names);
  for (const [group, d] of Object.entries(distribution)) {
    assert.equal(d.counts.length, 94);
    assert.equal(sum(d.counts), draws);
    near(sum(d.counts.map((n, i) => n * i)) / draws, d.mean);
    near(sum(win[group]), d.mean);
    const majorities = sum(d.counts.slice(47));
    if (group in counts) assert.equal(majorities, counts[group]);
    assert.equal(sum(tipping[group] ?? []), majorities);
  }
  assert.equal(sum(Object.values(tipping).flat()), draws - counts.Hung);
  near(sum(Object.values(distribution).map((d) => d.mean)), 93);
  const districts = names.map((name, i) => {
    const seat = seats[name];
    // Verify the district index against independent winner/runner counts before using it.
    const groups = Object.keys(win)
      .map((group) => {
        const wins = sum(
          seat.winner_runner_counts.map((row, j) =>
            seat.blocs[j] === group ? sum(row) : 0,
          ),
        );
        near(wins / draws, win[group][i]);
        return {
          group,
          wins,
          primary: sum(
            seat.primary.map((p, j) => (seat.blocs[j] === group ? p : 0)),
          ),
          tips: tipping[group]?.[i],
        };
      })
      .sort((a, b) => b.wins - a.wins);
    assert.equal(sum(groups.map((g) => g.wins)), draws);
    near(sum(groups.map((g) => g.primary)), 1);
    return { name, groups, entry: entry[name], exhaustion: seat.exhaustion };
  });
  return { draws, counts, distribution, districts };
}

export async function snapshot() {
  const freeze = JSON.parse(await verified("freeze.json", seal));
  const raw = {};
  for (const [name, hash] of Object.entries(freeze.hashes)) {
    const bytes = await verified(name, hash);
    if (name.startsWith("conditional-"))
      raw[name.slice(12, -5)] = JSON.parse(bytes);
  }
  const map = JSON.parse(
    await readFile(resolve(local, "districts.display.geojson")),
  );
  const names = map.features.map((f) => f.properties.name).sort();
  assert.equal(new Set(names).size, 93);
  const scenarios = {};
  const manifest = JSON.parse(
    await verified(
      "manifest.json",
      "c04a966f36997c5320759a4c6651973d54b9c771c9ff633feda4ab7d375db17b",
      "pass4d",
    ),
  );
  // Only the baseline audit uses the same candidate identities as frozen 4b.
  const audit = JSON.parse(
    await verified("baseline.json", manifest.files.baseline, "pass4d"),
  );
  const party = "One Nation";
  for (const key of ["historical", "announced", "expanded", "full"]) {
    scenarios[key] = summarise(raw[key], names);
    const { results, capacity, below_draw, contests } = audit[key];
    assert.deepEqual(results.frozen.outcomes, scenarios[key].counts);
    near(sum(Object.values(raw[key].entry)), contests);
    near(sum(results.frozen.votes), 1);
    const realised = results.frozen.votes[manifest.groups.indexOf(party)];
    assert.ok(realised >= 0 && realised <= capacity);
    scenarios[key].audit = {
      input: manifest.poll.mean[manifest.poll.groups.indexOf(party)],
      realised,
      capacity,
      impossible: below_draw,
    };
  }
  const path = geoPath(
    geoIdentity()
      .reflectY(true)
      .fitExtent(
        [
          [4, 4],
          [596, 446],
        ],
        map,
      ),
  );
  const paths = map.features.map((f) => ({
    name: f.properties.name,
    d: path(f),
  }));
  return { scenarios, paths, copyright: map.copyright, changes: map.changes };
}

export async function start() {
  const data = await snapshot();
  const js = await build({
    entryPoints: [resolve(import.meta.dirname, "dashboard.jsx")],
    bundle: true,
    write: false,
    minify: true,
    jsx: "automatic",
    define: { "process.env.NODE_ENV": '"production"' },
  });
  const css = await compile(
    await readFile(resolve(root, "app/globals.css"), "utf8"),
    { base: root, onDependency() {} },
  );
  const sources = await Promise.all(
    [
      "app/distribution/explorer.tsx",
      "app/forecast/shared.tsx",
      "private-preview/dashboard.jsx",
    ].map((p) => readFile(resolve(root, p), "utf8")),
  );
  const styles = css.build(sources.join(" ").split(/[^a-zA-Z0-9:-]+/));
  const files = new Map([
    [
      "",
      [
        "text/html",
        `<!doctype html><html lang="en-AU"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Private Pass 4b | NSW Votes 2027</title><link rel="stylesheet" href="style.css"><body><div id="root">Checking the private frozen snapshot…</div><script src="app.js"></script></body></html>`,
      ],
    ],
    ["app.js", ["text/javascript", js.outputFiles[0].contents]],
    ["style.css", ["text/css", styles]],
    ["summary", ["application/json", JSON.stringify(data)]],
  ]);
  const prefix = "/" + randomBytes(24).toString("hex") + "/";
  const server = createServer((req, res) => {
    const host = "127.0.0.1:" + server.address().port;
    res.setHeader("Cache-Control", "private, no-store");
    res.setHeader(
      "Content-Security-Policy",
      "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
    );
    res.setHeader("Referrer-Policy", "no-referrer");
    res.setHeader("Cross-Origin-Resource-Policy", "same-origin");
    res.setHeader("X-Content-Type-Options", "nosniff");
    const file =
      req.url.startsWith(prefix) && files.get(req.url.slice(prefix.length));
    if (
      req.headers.host !== host ||
      !file ||
      (req.headers.origin && req.headers.origin !== "http://" + host) ||
      (!(req.url === prefix && req.headers["sec-fetch-mode"] === "navigate") &&
        ![undefined, "none", "same-origin"].includes(
          req.headers["sec-fetch-site"],
        ))
    )
      return res.writeHead(404).end();
    if (req.method !== "GET") return res.writeHead(405).end();
    res
      .writeHead(200, { "Content-Type": file[0] + "; charset=utf-8" })
      .end(file[1]);
  });
  await new Promise((ok, fail) =>
    server.once("error", fail).listen(0, "127.0.0.1", ok),
  );
  return { server, url: "http://127.0.0.1:" + server.address().port + prefix };
}

if (import.meta.main)
  console.log("Private dashboard (Ctrl+C to stop)", (await start()).url);
