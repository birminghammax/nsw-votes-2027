import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { checkHistory, checkSnapshot } from "../check-history.mjs";
import { slug } from "../app/types.ts";
import { createRequire } from "node:module";
import { existsSync } from "node:fs";
import { recovery } from "../history-recovery.mjs";

async function checkBrowser(baseURL) {
  const { chromium } = await import("@playwright/test");
  const browser = await chromium.launch({
    args: ["--enable-unsafe-swiftshader"],
    channel:
      process.env.CHROME_CHANNEL ??
      (existsSync("C:/Program Files/Google/Chrome/Application/chrome.exe")
        ? "chrome"
        : undefined),
  });
  try {
    const page = await browser.newPage({ baseURL });
    const issues = [];
    page.on("pageerror", (e) => issues.push(e.message));
    page.setDefaultTimeout(10000);
    for (const path of [
      "/",
      "/electorates",
      "/electorates/albury",
      "/pendulum",
      "/about",
      "/map",
      "/sources",
      "/methodology",
      "/validation",
    ]) {
      await page.goto(path);
      if (path === "/map") {
        await page.locator('main a[href^="/electorates/"]').first().waitFor();
        assert.equal(
          await page.locator('main a[href^="/electorates/"]').count(),
          93,
        );
      }
      await page.keyboard.press("Tab");
      assert.ok(await page.locator("a.skip:focus").count(), path);
      await page.keyboard.press("Enter");
      assert.ok(await page.locator("main:focus").count(), path);
      assert.ok(
        (await page.locator("main").ariaSnapshot()).includes("[level=1]"),
        path,
      );
      if (path === "/about")
        assert.equal(
          await page
            .locator('a[href="mailto:maxfbirmingham@gmail.com"]')
            .count(),
          1,
        );
      await page.addScriptTag({
        path: createRequire(import.meta.url).resolve("axe-core/axe.min.js"),
      });
      for (const width of [320, 360, 768, 1280]) {
        await page.setViewportSize({ width, height: 900 });
        if (
          await page.evaluate(
            () => document.documentElement.scrollWidth > innerWidth + 1,
          )
        )
          issues.push([path, width, "horizontal overflow"]);
        if (width === 360 || width === 1280) {
          const errors = await page.evaluate(async () =>
            (
              await axe.run({
                runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"],
              })
            ).violations.map((v) => v.id),
          );
          if (errors.length) issues.push([path, width, errors]);
        }
      }
    }
    await page.goto("/");
    await page.getByRole("link", { name: /Find an electorate/ }).click();
    await page.waitForURL("**/electorates");
    await page
      .getByPlaceholder("Electorate, suburb or postcode")
      .fill("Albury");
    assert.equal(
      await page.locator("header [role=status]").innerText(),
      "One match. Albury",
    );
    await page.keyboard.press("Tab");
    assert.equal(await page.locator(":focus").innerText(), "Albury");
    await page.keyboard.press("Enter");
    await page.getByRole("heading", { name: "Albury", exact: true }).waitFor();
    const profile = await page.locator("main").ariaSnapshot();
    assert.ok(
      profile.includes("CLANCY Justin") &&
        profile.includes("16.33 percentage points"),
    );
    assert.ok(!profile.includes("2027 candidates"));
    await page.goto("/map");
    // Wait for hydration. The maps insert their navigation and attribution
    // controls before the district list as each pane becomes ready.
    await page.locator("#atlas canvas").first().waitFor();
    await page.locator("main input[type=search]").fill("Albury");
    await page.waitForFunction(() =>
      document.querySelectorAll("main a[href^='/electorates/']").length === 1);
    for (let i = 0; i < 30; i++) {
      await page.keyboard.press("Tab");
      if (
        await page.locator("main a:focus[href='/electorates/albury']").count()
      )
        break;
    }
    assert.equal(
      await page.locator(":focus").getAttribute("href"),
      "/electorates/albury",
    );
    await page.keyboard.press("Enter");
    await page.waitForURL("**/electorates/albury");
    await page.goto("/about");
    await page.locator('a[href^="mailto:"]').focus();
    assert.equal(
      await page.locator(":focus").getAttribute("href"),
      "mailto:maxfbirmingham@gmail.com",
    );
    assert.deepEqual(issues, []);
    console.log("Chrome layout, accessibility and district search passed");
  } finally {
    await browser.close();
  }
}

const hosted = process.argv.includes("--hosted");
const production = process.argv.includes("--production");
const recover = process.argv.indexOf("--recover");
if (recover !== -1) assert.ok(production && !hosted, "Recovery is local only");
const saved = recover === -1 ? null : await recovery(process.argv[recover + 1]);
const candidate = !hosted || production;
const origin = hosted
  ? production
    ? "https://nsw-votes-2027.maxfbirmingham.workers.dev"
    : "https://nsw-votes-2027-staging.maxfbirmingham.workers.dev"
  : "http://localhost";
let worker;
async function request(path, status = 200) {
  const options = { redirect: "manual", signal: AbortSignal.timeout(30000) };
  const r = worker
    ? await worker.dispatchFetch(origin + path, options)
    : await fetch(origin + path, options);
  assert.equal(r.status, status, path + " returned " + r.status);
  if (
    candidate &&
    ["/api/overview", "/api/districts", "/api/boundaries"].includes(path)
  ) {
    assert.match(
      r.headers.get("x-attribution") ?? "",
      /NSW Electoral Commission/,
    );
    assert.match(
      r.headers.get("link") ?? "",
      /creativecommons.org\/licenses\/by\/4.0/,
    );
  }
  if (status === 401) {
    assert.match(r.headers.get("cache-control") ?? "", /no-store/);
    assert.ok(r.headers.get("www-authenticate"));
  }
  const body = await r.text();
  assert.ok(!/postgres(ql)?:\/\//i.test(body), path);
  return body;
}
try {
  if (!hosted) {
    const { Miniflare, convertV4MiniflareOptions, kCurrentWorker } =
      await import("miniflare");
    const config = JSON.parse(
      await readFile(
        saved?.config ??
          (production ? "wrangler.history.jsonc" : "wrangler.staging.jsonc"),
        "utf8",
      ),
    );
    assert.equal(
      config.name,
      production ? "nsw-votes-2027" : "nsw-votes-2027-staging",
    );
    assert.equal(config.services[0].service, config.name);
    assert.equal(config.main, "staging.mjs");
    assert.deepEqual(config.vars, {
      REQUIRE_DATABASE: "1",
      STAGING_HISTORY_ONLY: "1",
    });
    if (!saved) await checkSnapshot(await readFile(".open-next/history.json"));
    worker = new Miniflare(
      convertV4MiniflareOptions({
        host: "127.0.0.1",
        port: 0,
        modules: true,
        script: await readFile(
          saved?.script ??
            (production
              ? "../.local-data/history-rehearsal/staging.js"
              : "../.local-data/rehearsal/staging.js"),
          "utf8",
        ),
        scriptPath: "worker.js",
        compatibilityDate: config.compatibility_date,
        compatibilityFlags: config.compatibility_flags,
        bindings: config.vars,
        assets: {
          routerConfig: { has_user_worker: true },
          directory: saved?.assets ?? config.assets.directory,
          binding: "ASSETS",
        },
        serviceBindings: { WORKER_SELF_REFERENCE: kCurrentWorker },
      }),
    );
  }
  for (const path of ["/admin", "/api/admin", "/api/admin/backup"])
    await request(path, 401);
  const data = JSON.parse(await request("/api/overview"));
  if (saved) {
    const expected = JSON.parse(await readFile(saved.history, "utf8")).data;
    for (const district of expected.districts) {
      for (const result of district.results) {
        result.url =
          "https://elections.nsw.gov.au/elections/past-results/state-election-results/2023-nsw-state-election-results";
      }
    }
    assert.deepEqual(
      data,
      expected,
      "Restored Worker does not serve the saved snapshot",
    );
  }
  if (candidate)
    assert.ok(
      data.districts.every((d) =>
        d.results[0].url.endsWith("/2023-nsw-state-election-results"),
      ),
    );
  checkHistory(data, JSON.parse(await request("/api/boundaries")));
  for (const key of [
    "forecast",
    "history",
    "polls",
    "reports",
    "districts",
    "sources",
  ]) {
    const payload = JSON.parse(await request("/api/" + key));
    assert.ok(
      JSON.stringify(payload) ===
        JSON.stringify({ demo: false, [key]: data[key] }),
      key,
    );
  }
  await request("/api/draws?id=1", 404);
  if (candidate) {
    for (const path of ["/scenarios", "/api/scenarios", "/review-data", "/review-wording", "/snapshots/missing.json"])
      await request(path, 404);
    assert.ok(!(await request("/")).includes('href="/scenarios"'));
    assert.doesNotMatch(await request("/validation"), /331 of 372|0\.166971/);
  }
  console.log("Historical results, boundaries, APIs and authentication passed");
  const paths = [
    "",
    "road",
    "polls",
    "distribution",
    "map",
    "pendulum",
    "watch",
    "electorates",
    "simulator",
    "history",
    "scorecard",
    "weekly",
    "methodology",
    "about",
    "database",
    "preferences",
    "tipping",
    "validation",
    "sources",
  ];
  async function page(path) {
    const html = await request(path);
    assert.ok(
      html.includes('id="content"') && !html.includes('id="__next_error__"'),
      path,
    );
    if (candidate) assert.ok(html.includes("Historical results only."), path);
    return html;
  }
  for (const path of paths) {
    const html = await page("/" + path);
    if (candidate && !path)
      assert.ok(html.includes("Explore the 2023 election"));
  }
  console.log(paths.length, "section pages passed");
  for (const { name } of data.districts) {
    const html = await page("/electorates/" + slug(name));
    assert.ok(html.includes("<h1>" + name + "</h1>"), name);
    if (candidate)
      assert.ok(
        html.includes("percentage points") &&
          html.includes("2023 election result"),
        name,
      );
  }
  console.log("93 district profiles passed", origin);
  if (worker && process.argv.includes("--browser"))
    await checkBrowser((await worker.ready).href);
  if (worker && process.argv.includes("--review")) {
    const url = await worker.ready;
    assert.equal(url.hostname, "127.0.0.1");
    console.log(
      "Historical accessibility review",
      url.href,
      "Press Ctrl+C to stop.",
    );
    await new Promise((resolve) => process.once("SIGINT", resolve));
  }
} finally {
  await worker?.dispose();
}
