// Read-only checks common to an already built fixture and an approved release.
import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import { join, relative, sep } from "node:path";
import { checkHistory, digest } from "../check-history.mjs";
import { recovery } from "../history-recovery.mjs";
import { slug } from "../app/types.ts";
import {
  attribution,
  browse,
  forecastHeading,
  production,
  geoPath,
} from "./public-browser.mjs";
import { geometry } from "../app/scenarios/contract.ts";

export async function checkSurface(bundle, origin) {
  assert.ok(
    origin === production || /^http:\/\/127\.0\.0\.1:\d+$/.test(origin),
  );
  const fixture = bundle.config.name === "nsw-votes-fixture-local";
  if (fixture) assert.notEqual(origin, production);
  else assert.equal(bundle.config.name, "nsw-votes-2027");
  const old = await recovery(bundle.site);
  const expected = JSON.parse(await readFile(old.history)).data;
  for (const d of expected.districts)
    d.results[0].url =
      "https://elections.nsw.gov.au/elections/past-results/state-election-results/2023-nsw-state-election-results";
  const scores = JSON.parse(await readFile("app/scenarios/evaluation.json"));
  const restricted = [
    scores.reduce((n, row) => n + row[1], 0) + " of 372",
    ...scores.map((r) => String(r[2]).slice(1)),
    "Three tests the model missed",
    "Historical validation · Development evidence",
    "/review-data",
    "/review-wording",
    "x-review-key",
    "study-key",
    "% of the model weight",
    ".local-data/path-a",
    "private-preview/",
    "pass4b/conditional-",
  ].map((s) => s.toLowerCase());
  function inspect(text, path) {
    const body = text.toLowerCase();
    assert.ok(
      !restricted.some((key) => body.includes(key)),
      "Restricted material in " + path,
    );
    assert.ok(
      !/postgres(?:ql)?:\/\/(?!base(?:\\)?["'])/.test(body),
      "Connection string in " + path,
    );
  }
  inspect(bundle.script, "Worker");
  async function get(path, status = 200) {
    const response = await fetch(origin + path, {
      redirect: "manual",
      signal: AbortSignal.timeout(30000),
    });
    assert.equal(
      response.status,
      status,
      path + " returned " + response.status,
    );
    const bytes = Buffer.from(await response.arrayBuffer());
    const body = bytes.toString();
    // A 404 can echo the requested path in its Next router tree.
    if (status === 200) inspect(body, path);
    return { bytes, body, headers: response.headers };
  }
  function credits(headers, path) {
    assert.match(
      headers.get("link") ?? "",
      /<\/sources>;\s*rel="describedby"/i,
      path,
    );
  }
  function checkNotice(body, path) {
    // Check server-rendered content before hydration, excluding Next's scripts.
    const html = body.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, "");
    assert.ok(
      html.includes('data-study="' + (fixture ? "fixture" : "public") + '"'),
      path,
    );
    if (fixture) {
      assert.ok(html.includes("DEMONSTRATION DATA"), path);
      assert.ok(!html.includes(attribution), path);
      return;
    }
    const note = html.match(
      /<[^>]+class="[^"]*\bstudy-notice\b[^"]*"[^>]*>([\s\S]*?)<\/div>/,
    )?.[0];
    assert.ok(note, "No forecast notice on " + path);
    assert.ok(
      note.includes('role="note"') && note.includes('href="/sources"'),
      path,
    );
    const text = note.replace(/<[^>]+>/g, "").replace(/\s+/g, " ");
    assert.match(text, /Work in progress/i, path);
    assert.ok(text.includes(attribution), path);
    assert.doesNotMatch(text, /no (?:election )?forecast/i, path);
  }
  for (const path of ["/admin", "/api/admin", "/api/admin/backup"]) {
    const { headers } = await get(path, 401);
    assert.ok(headers.has("www-authenticate"), path);
    assert.match(headers.get("cache-control") ?? "", /no-store/, path);
  }
  for (const path of [
    "/review-data",
    "/review-wording",
    "/api/draws?id=1",
    "/api/scenarios",
    "/draws.json",
    "/aggregate.json",
    "/.local-data/path-a/aggregate.json",
    "/manifest.json",
    "/worker.js",
    "/worker.js.map",
    "/staging.js.map",
    "/_headers",
    "/scenarios/evaluation.json",
    "/evaluation.json",
    "/app/scenarios/evaluation.json",
    "/validation/evaluation.json",
    "/private-preview",
    "/snapshots/aggregate.json",
  ])
    await get(path, 404);
  const api = {};
  for (const key of [
    "overview",
    "districts",
    "boundaries",
    "polls",
    "forecast",
    "history",
    "reports",
    "sources",
  ]) {
    const path = "/api/" + key;
    const { body, headers } = await get(path);
    if (["overview", "districts", "boundaries"].includes(key)) {
      credits(headers, path);
      assert.match(
        headers.get("x-attribution") ?? "",
        /NSW Electoral Commission/,
        path,
      );
      assert.ok(
        headers
          .get("link")
          .includes("https://creativecommons.org/licenses/by/4.0/"),
        path,
      );
    }
    api[key] = JSON.parse(body);
    if (key === "boundaries") assert.equal(digest(body), geometry, path);
    else
      assert.deepEqual(
        api[key],
        key === "overview" ? expected : { demo: false, [key]: expected[key] },
        path,
      );
  }
  checkHistory(api.overview, api.boundaries);

  let count = 0;
  const snapshots = [];
  let mapVerified = false;
  for (const f of await readdir(bundle.assets, {
    recursive: true,
    withFileTypes: true,
  })) {
    if (f.isDirectory()) continue;
    assert.ok(f.isFile());
    const file = join(f.parentPath, f.name);
    const path =
      "/" +
      relative(bundle.assets, file)
        .split(sep)
        .map(encodeURIComponent)
        .join("/");
    if (path === "/_headers") continue;
    assert.doesNotMatch(path, /\.map$|evaluation|private-preview|draws/i);
    const { bytes, headers } = await get(path);
    assert.equal(digest(bytes), digest(await readFile(file)), path);
    if (path === geoPath) {
      assert.equal(digest(bytes), geometry);
      assert.ok(
        headers
          .get("link")
          ?.includes("https://creativecommons.org/licenses/by/4.0/"),
        "Missing direct map licence",
      );
      mapVerified = true;
    }
    if (path === geoPath || path === bundle.path) {
      credits(headers, path);
      assert.equal(headers.get("x-content-type-options"), "nosniff", path);
    }
    if (path.startsWith("/snapshots/")) {
      snapshots.push(path);
      assert.equal(path, "/snapshots/" + digest(bytes) + ".json");
      assert.match(headers.get("content-type") ?? "", /application\/json/i);
      for (const directive of ["public", "max-age=300", "immutable"])
        assert.ok(
          headers
            .get("cache-control")
            ?.toLowerCase()
            .split(/\s*,\s*/)
            .includes(directive),
          directive,
        );
    }
    if (/\/app\/(scenarios|validation)\/.*\.js$/.test(path))
      await get(path + ".map", 404);
    count++;
  }
  assert.ok(mapVerified, "No direct credited map asset");
  assert.deepEqual(snapshots, [bundle.path]);
  console.log(
    count,
    "served assets match, APIs, access controls and credits passed",
  );
  for (const path of [
    "/",
    "/scenarios",
    "/sources",
    "/methodology",
    "/about",
    "/map",
    "/validation",
    "/pendulum",
    "/electorates",
    "/road",
    "/polls",
    "/distribution",
    "/watch",
    "/simulator",
    "/history",
    "/scorecard",
    "/weekly",
    "/database",
    "/preferences",
    "/tipping",
  ]) {
    const { body, headers } = await get(path);
    checkNotice(body, path);
    assert.ok(
      body.includes('id="content"') && !body.includes('id="__next_error__"'),
      path,
    );
    if (path === "/validation") {
      assert.ok(
        body.includes("<h1>Historical validation</h1>") &&
          body.includes("How to read the scores"),
      );
      for (const year of [2011, 2015, 2019, 2023])
        assert.ok(body.includes("<h2>" + year + "</h2>"));
    }
    if (path === "/sources") {
      for (const host of [
        "demosau.com",
        "www.theaustralian.com.au",
        "www.pollbludger.net",
        "www.brisbanetimes.com.au",
        "www.roymorgan.com",
        "elections.nsw.gov.au",
        "www.parliament.nsw.gov.au",
        "electiontracker.au",
        "creativecommons.org",
      ])
        assert.ok(
          body.includes('href="https://' + host + "/"),
          "Missing credit for " + host,
        );
      for (const district of ["barwon", "wakehurst"])
        assert.ok(
          body.includes(
            'href="https://electiontracker.au/elections/nsw/2027/districts/' +
              district +
              '"',
          ),
        );
    }
    if (path === "/scenarios" || path === "/") {
      const heading =
        path === "/" && !fixture ? forecastHeading : "Scenario Explorer · Beta";
      assert.ok(body.includes(heading), path);
      assert.equal(headers.get("referrer-policy"), "no-referrer", path);
    }
  }
  for (const { name } of expected.districts) {
    const { body } = await get("/electorates/" + slug(name));
    checkNotice(body, name);
    assert.ok(
      body.includes("<h1>" + name + "</h1>") &&
        body.includes("percentage points") &&
        body.includes("2023 election result") &&
        !body.includes('id="__next_error__"'),
      name,
    );
  }
  console.log("20 sections and 93 historical profiles passed");
}

// Optional dry rehearsal of the common checks only. Require existing synthetic
// output for the exact site and never create, edit or repackage release files.
if (import.meta.main) {
  const { base, enable, root, assetHeaders } = await import("./release.mjs");
  const { configuration } = await import("./package.mjs");
  const { fixture } = await import("./fixture.mjs");
  const { emulate } = await import("./server.mjs");
  assert.ok(
    [3, 4].includes(process.argv.length),
    "Expected existing fixture site ID [manifest-path]",
  );
  const shell = await base(process.argv[2]);
  const bytes = Buffer.from(JSON.stringify(fixture(shell.names)));
  const { script, hash } = enable(shell, "fixture", bytes);
  const dir = join(root, "fixture", digest(script));
  const assets = join(dir, "assets");
  const path = "/snapshots/" + hash + ".json";
  assert.equal(digest(await readFile(join(dir, "worker.js"))), digest(script));
  assert.equal(digest(await readFile(join(assets, path))), hash);
  assert.equal(
    await readFile(join(assets, "_headers"), "utf8"),
    assetHeaders(),
  );
  const config = JSON.parse(await readFile(join(dir, "local.jsonc")));
  assert.deepEqual(config, configuration(shell, true));
  if (process.argv[3]) {
    const raw = await readFile(process.argv[3]);
    const manifest = JSON.parse(raw);
    assert.equal(manifest.site, shell.site);
    assert.equal(manifest.mode, "fixture");
    const inventory = [];
    for (const f of await readdir(dir, {
      recursive: true,
      withFileTypes: true,
    })) {
      if (f.isDirectory()) continue;
      assert.ok(f.isFile());
      const file = join(f.parentPath, f.name),
        body = await readFile(file);
      inventory.push({
        name: relative(dir, file).split(sep).join("/"),
        bytes: body.length,
        sha256: digest(body),
      });
    }
    const byName = (a, b) => a.name.localeCompare(b.name);
    assert.deepEqual(inventory.sort(byName), manifest.files.sort(byName));
    console.log(
      "Independent synthetic package manifest check",
      digest(raw),
      inventory.length,
      "files",
    );
  }
  const bundle = { ...shell, config, assets, script, path };
  const app = await emulate(bundle);
  try {
    await checkSurface(bundle, app.origin);
    await browse(app, bundle, JSON.parse(bytes));
    console.log(
      "Synthetic checks only, site",
      shell.site,
      "fixture Worker",
      digest(script),
    );
  } finally {
    await app.close();
  }
}
