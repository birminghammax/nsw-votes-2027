// Read-only production acceptance check. No cloud login, model inputs or saved browser state.
// node continuous/check.mjs --hosted  |  node continuous/check.mjs --local http://127.0.0.1:8787
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { chromium } from "@playwright/test";
import { digest, checkHistory } from "../check-history.mjs";
import {
  changes,
  geometry,
  publicOrigin,
  query,
  validate,
  version as original,
} from "../app/scenarios/contract.ts";
import { forecastSummary } from "../app/scenarios/choices.ts";
import { delta, pc } from "../app/scenarios/format.ts";
import { descriptor, latestPublished, sydney } from "../app/scenarios/publication.ts";

const [mode, address, ...extra] = process.argv.slice(2);
const hosted = mode === "--hosted";
assert.ok(
  !extra.length &&
    (hosted
      ? address === undefined
      : mode === "--local" && /^http:\/\/(127\.0\.0\.1|localhost|\[::1\]):\d+\/?$/.test(address)),
  "Use --hosted or --local with a loopback origin",
);
const origin = hosted ? publicOrigin : new URL(address).origin;
const benchmark = "df8e1ff4fd6ea194f9a5481b1300f9fcfe05ba0283906fdbfa0004f0d87a7413";
const first = "historical-five-proportional",
  second = "historical-five-Coalition50";
const paths = new Set();
async function get(path, expected = 200) {
  const response = await fetch(origin + path, {
    redirect: "manual",
    signal: AbortSignal.timeout(25000),
    cache: "no-store",
  });
  assert.equal(response.status, expected, path + " returned " + response.status);
  paths.add(path);
  const body = Buffer.from(await response.arrayBuffer());
  if (expected === 200) {
    assert.ok(
      !/\.local-data\/|\/review-data|x-review-key|postgres(?:ql)?:\/\/|PATH_A_KEY|PATH_A_INPUTS|BEGIN PRIVATE KEY/i.test(
        body.toString(),
      ),
      "Unexpected private material at " + path,
    );
  }
  return { body, headers: response.headers };
}

async function snapshot(hash, version) {
  assert.match(hash, /^[a-f0-9]{64}$/);
  if (version === original) assert.equal(hash, benchmark);
  const { body, headers } = await get("/snapshots/" + hash + ".json");
  assert.equal(digest(body), hash);
  assert.match(headers.get("content-type") ?? "", /application\/json/);
  assert.match(headers.get("link") ?? "", /<\/sources>/);
  assert.equal(headers.get("x-content-type-options"), "nosniff");
  return validate(JSON.parse(body), version, names);
}

const [meta, historical, boundaries] = await Promise.all([
  get("/forecast.json"),
  get("/api/overview"),
  get("/api/boundaries"),
]);
assert.match(meta.headers.get("cache-control") ?? "", /no-store/);
assert.equal(digest(boundaries.body), geometry);
const history = JSON.parse(historical.body);
checkHistory(history, JSON.parse(boundaries.body));
const names = history.districts.map((d) => d.name);
const release = JSON.parse(meta.body);
descriptor(release);
assert.deepEqual(
  Object.keys(release).sort(),
  "average checked cutoff hash id partial previous sources summary updated version".split(" "),
);
const { hash, version, cutoff, checked, updated, sources, previous, average } = release;
assert.ok(
  sources.length > 0 &&
    new Set(sources.map((s) => s.pollster + "/" + s.reported)).size === sources.length,
);
for (const s of sources) {
  assert.deepEqual(Object.keys(s).sort(), ["credit", "pollster", "published", "reported", "url"]);
  assert.ok(
    s.published <= s.reported &&
      s.reported <= cutoff &&
      Date.parse(cutoff) - Date.parse(s.reported) <= 120 * 86400000,
  );
  if (s.url) assert.match(s.url, /^https:\/\//);
}
assert.ok(
  average.length === 5 &&
    average.every((x) => x >= 0 && x <= 1) &&
    Math.abs(average.reduce((a, b) => a + b) - 1) < 1e-8,
);
assert.ok(Date.parse(updated) <= Date.now() + 120000);
assert.ok(checked === null ? version === original : Date.parse(checked) <= Date.now() + 120000);
const day = new Intl.DateTimeFormat("en-CA", { timeZone: "Australia/Sydney" });
assert.ok(day.format(new Date(updated)) >= cutoff);
if (checked) assert.ok(day.format(new Date(checked)) >= cutoff);
const current = await snapshot(hash, version);
assert.equal(cutoff, current.cutoff);
assert.deepEqual(release.summary, forecastSummary(current));
assert.equal(release.summary.link, "/scenarios" + query(current, { a: first, b: second }));
for (const path of ["/admin", "/api/admin/backup"]) {
  const { headers } = await get(path, 401);
  assert.match(headers.get("cache-control") ?? "", /no-store/);
}
for (const path of [
  "/private",
  "/review-data",
  "/api/draws?id=1",
  "/draws.json",
  "/manifest.json",
  "/inputs-v1.json.gz",
])
  await get(path, 404);

const browser = await chromium.launch({
  channel: existsSync("C:/Program Files/Google/Chrome/Application/chrome.exe") ? "chrome" : undefined,
  args: ["--enable-unsafe-swiftshader", "--disable-background-networking"],
});
const errors = [],
  requests = [];
const button = (page, name) => page.getByRole("button", { name, exact: true });
async function open(options = {}) {
  const page = await browser.newPage({
    baseURL: origin,
    serviceWorkers: "block",
    reducedMotion: "reduce",
    ...options,
  });
  page.setDefaultTimeout(15000);
  page.on("pageerror", (e) => errors.push(e.name));
  page.on("response", (r) => {
    if (r.status() >= 400) errors.push([r.status(), new URL(r.url()).pathname]);
  });
  await page.context().route("**/*", (route) => {
    const req = route.request(),
      url = new URL(req.url());
    requests.push(url.pathname);
    if (
      url.origin !== origin ||
      req.method() !== "GET" ||
      req.headers()["x-review-key"] ||
      url.pathname.startsWith("/review-")
    ) {
      errors.push("Unexpected browser request");
      return route.abort();
    }
    return route.continue();
  });
  await page.addInitScript(() =>
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: async (text) => {
          window.copiedLink = text;
        },
      },
    }),
  );
  return page;
}
async function fits(page) {
  assert.ok(
    await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
    "Overflow on " + new URL(page.url()).pathname + " at " + page.viewportSize().width,
  );
}
async function live(page, path) {
  const response = await page.goto(path);
  assert.equal(response.status(), 200, path);
  assert.equal(
    await page.locator("main [data-forecast]").first().getAttribute("data-forecast"),
    hash,
    path,
  );
  assert.equal(await page.locator("body").getAttribute("data-study"), "public");
  assert.equal(await page.locator(".demo, #__next_error__").count(), 0);
  assert.match(
    await page.locator(".study-notice").innerText(),
    /Work in progress.*experimental 2027 forecast.*Further attribution/s,
  );
  assert.ok(await page.evaluate(() => !window.nswPrivateReview && !sessionStorage.getItem("study-key")));
  await fits(page);
}
async function dates(page) {
  const stamps = await page
    .locator(".evidence-dates dd")
    .evaluateAll((rows) => rows.map((row) => row.querySelector("time")?.dateTime ?? null));
  assert.deepEqual(stamps, [latestPublished(sources), updated, checked]);
  assert.equal(
    (await page.locator(".evidence-dates").innerText()).includes("Some sources could not be checked"),
    release.partial,
  );
}
async function metadata(page, path) {
  assert.equal(await page.locator('link[rel="canonical"]').getAttribute("href"), publicOrigin + path);
  assert.ok(
    (await page.locator('meta[name="description"]').getAttribute("content")).includes(
      "Polling cutoff " + sydney(cutoff),
    ),
  );
}
async function averages(page) {
  assert.deepEqual(await page.locator(".poll-average dd").allInnerTexts(), average.map(pc));
  assert.equal(await page.locator(".poll-average time").getAttribute("datetime"), cutoff);
}
async function records(page) {
  const shown = await page.locator(".poll-records li").evaluateAll((items) =>
    items.map((row) => ({
      pollster: row.querySelector("strong").firstChild.textContent,
      credit: row.querySelector("strong small")?.textContent ?? null,
      url: row.querySelector("a")?.href ?? null,
      published: row.querySelector("time").dateTime,
      reported: (row.querySelector("small time") ?? row.querySelector("time")).dateTime,
    })),
  );
  assert.deepEqual(
    shown,
    [...sources].sort((a, b) => b.published.localeCompare(a.published)),
  );
  for (const href of [
    "https://electiontracker.au/data/nsw2027/polls.json",
    "https://creativecommons.org/licenses/by/4.0/",
  ])
    assert.ok(await page.locator('#polling a[href="' + href + '"]').isVisible());
}
async function examples(page) {
  for (const example of release.summary.examples) {
    const { id, seats, outcomes } = example;
    const old = previous?.summary.examples.find((e) => e.id === id);
    const group = page.locator('[data-scenario="' + id + '"]');
    const odds = await group
      .locator("dd")
      .evaluateAll((cells) => cells.map((c) => c.firstChild.textContent));
    assert.deepEqual(odds, outcomes.map(pc));
    if (old)
      assert.deepEqual(
        await group.locator("dd small").allInnerTexts(),
        outcomes.map((x, i) => delta(100 * (x - old.outcomes[i])) + " pp"),
      );
    const rows = await group
      .locator("tbody tr")
      .evaluateAll((rs) => rs.map((r) => Array.from(r.cells, (c) => c.innerText)));
    assert.deepEqual(
      rows,
      seats.map(({ mean, low, high }, i) => [
        current.blocs[i],
        mean,
        ...(old ? [delta((Math.round(+mean * 10) - Math.round(+old.seats[i].mean * 10)) / 10)] : []),
        low === high ? String(low) : low + "–" + high,
      ]),
    );
  }
}
async function results(page, study, a = first, b = second) {
  await page.locator(".district-map path").first().waitFor();
  assert.equal(await page.locator('.district-map path:not([fill="none"])').count(), 93);
  assert.equal(await page.locator(".scroll tbody tr").count(), 93);
  const matrix = (id) => study.settings[id].matrix;
  const rows = await page.locator(".odds tbody tr").evaluateAll((rs) =>
    rs.map((r) =>
      Array.from(r.cells)
        .slice(1, 3)
        .map((c) => c.innerText),
    ),
  );
  assert.deepEqual(
    rows,
    [0, 4, 1, 2, 3].map((i) =>
      [a, b].map((id) => pc(study.matrices[matrix(id)].outcomes[i] / study.draws)),
    ),
  );
  const pair = changes(study, matrix(a), matrix(b));
  assert.ok((await page.locator(".insight").innerText()).includes(pc(pair[93] / study.draws)));
  await fits(page);
}

try {
  const page = await open();
  await live(page, "/");
  await metadata(page, "/");
  await dates(page);
  await examples(page);
  await averages(page);
  assert.equal(await page.locator(".forecast-home").getAttribute("data-checked"), checked ?? "");
  for (const width of [320, 360, 768, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    await fits(page);
  }
  await page.locator('main a[href="' + release.summary.link + '"]').click();
  await page.waitForURL(origin + release.summary.link);
  await results(page, current);
  await metadata(page, "/scenarios");
  await dates(page);
  assert.ok(requests.includes("/snapshots/" + hash + ".json"));
  await page.waitForLoadState("networkidle");
  requests.length = 0;
  await page.locator(".detail input").fill("Barwon");
  await page.keyboard.press("Enter");
  assert.equal(await page.locator(".detail h3").innerText(), "Barwon");
  const copy = button(page, "Copy public link");
  if (hosted) {
    await copy.click();
    assert.equal(
      await page.evaluate(() => window.copiedLink),
      origin + release.summary.link + "&seat=barwon",
    );
  } else assert.equal(await copy.count(), 0);
  await button(page, "Swap A and B").click();
  await results(page, current, second, first);
  await button(page, "Universal One Nation").click();
  assert.ok(await page.locator(".assumptions select").nth(1).isDisabled());
  assert.deepEqual(requests, [], "District and scenario changes must be local");
  await page.goto("/scenarios?v=retired&b=" + first);
  await page.getByText(/retired snapshot/).waitFor();
  assert.equal(await page.locator(".odds").count(), 0);
  await button(page, "Open the dated example").click();
  await page.locator(".odds").waitFor();
  assert.equal(new URL(page.url()).searchParams.get("v"), version);
  for (const path of [
    "/sources",
    "/database",
    "/distribution",
    "/methodology",
    "/scorecard",
    "/history",
  ]) {
    await live(page, path);
    if (path === "/sources" || path === "/database") await records(page);
    if (path === "/distribution") await examples(page);
  }
  const links = await page
    .locator("main ol a")
    .evaluateAll((nodes) => nodes.map((a) => a.getAttribute("href")));
  const archive = new Set([version, previous?.version ?? original, original]);
  assert.deepEqual(
    links,
    [...archive].map((v) => "/scenarios" + query({ version: v }, { a: first, b: second })),
  );
  for (const link of links.slice(1)) {
    await page.goto(link);
    const v = new URL(page.url()).searchParams.get("v");
    const archived = await snapshot(await page.locator(".study").getAttribute("data-forecast"), v);
    if (v === previous?.version) assert.deepEqual(forecastSummary(archived), previous.summary);
    assert.match(await page.locator(".evidence-dates").innerText(), /Archived forecast/);
    await results(page, archived);
  }
  await page.goto("/electorates/albury");
  assert.equal(await page.locator("h1").innerText(), "Albury");
  assert.match(await page.locator("main").innerText(), /2023 election result/);
  const seat = new URL(
    await page.locator('main a[href^="/scenarios?v="]').first().getAttribute("href"),
    origin,
  );
  assert.equal(seat.searchParams.get("v"), version);
  assert.equal(seat.searchParams.get("seat"), "albury");
  await page.close();

  const mobile = await open({ viewport: { width: 360, height: 820 }, isMobile: true, hasTouch: true });
  await live(mobile, "/");
  for (const path of ["/polls", "/map", "/pendulum", "/"]) {
    const menu = mobile.locator("nav details");
    await menu.locator("summary").tap();
    await menu.locator('a[href="' + path + '"]').tap();
    await mobile.waitForURL(origin + path);
    await mobile.waitForLoadState("load");
    if (path === "/polls") {
      await dates(mobile);
      await records(mobile);
      await averages(mobile);
    }
    if (path === "/map") {
      await mobile.locator("#atlas canvas").first().waitFor();
      assert.equal(await mobile.locator('main a[href^="/electorates/"]').count(), 93);
    }
    await fits(mobile);
  }
  await mobile.locator('main a[href="' + release.summary.link + '"]').tap();
  await results(mobile, current);
  assert.deepEqual(errors, []);
  assert.equal(
    JSON.parse((await get("/forecast.json")).body).id,
    release.id,
    "Release changed during checks. Repeat to verify a consistent version.",
  );
  console.log(
    JSON.stringify(
      {
        origin,
        version,
        hash,
        cutoff,
        checked,
        updated,
        latestPoll: latestPublished(sources),
        partial: release.partial,
        polls: sources.length,
        settings: Object.keys(current.settings).length,
        districts: names.length,
        draws: current.draws,
        archive: [...archive],
        directPaths: paths.size,
        checks:
          "Verified homepage, examples, district map, comparison, archive, dates, attribution, privacy, touch navigation and historical results",
      },
      null,
      2,
    ),
  );
} finally {
  await browser.close();
}
