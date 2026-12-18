import assert from "node:assert/strict";
import { join } from "node:path";
import { existsSync } from "node:fs";
import { createRequire } from "node:module";
import { chromium } from "@playwright/test";
import { pc } from "../app/scenarios/format.ts";
import { geometry } from "../app/scenarios/contract.ts";

export const production = "https://nsw-votes-2027.maxfbirmingham.workers.dev";
export const geoPath = "/maplibre/districts-" + geometry + ".geojson";
export const forecastHeading = "2027 NSW election forecast";
export const attribution =
  "Further attribution will be completed in the near future.";

const a = "historical-five-proportional",
  b = "historical-five-Coalition50";
const comparison = (version) =>
  "/scenarios?v=" + version + "&b=" + b + "&a=" + a;
const question = (version) => production + comparison(version) + "&seat=barwon";
const copy = "Copy public link";
const button = (page, name) => page.getByRole("button", { name, exact: true });
async function ready(page, fixture) {
  await page.locator(".district-map path").first().waitFor();
  // Selection and hover draw additional outlines above the filled districts.
  assert.equal(
    await page.locator('.district-map path:not([fill="none"])').count(),
    93,
  );
  assert.equal(await page.locator(".scroll tbody tr").count(), 93);
  assert.equal(
    await page.locator("body").getAttribute("data-study"),
    fixture ? "fixture" : "public",
  );
  assert.equal(await page.locator(".demo").count(), fixture ? 1 : 0);
  assert.ok(
    await page.evaluate(
      () => !window.nswPrivateReview && !sessionStorage.getItem("study-key"),
    ),
  );
}
async function metadata(page, path, fixture) {
  const title = await page.title();
  const heading =
    path === "/" && !fixture ? forecastHeading : "Scenario Explorer · Beta";
  assert.ok(title.includes(heading), title);
  assert.equal(
    (await page.locator("h1").innerText()).replace(/\s+/g, " "),
    heading,
  );
  if (fixture) {
    assert.equal(await page.locator("#forecast-comparison").count(), 0);
    assert.equal(await page.locator(".demo").count(), 1);
    assert.equal(await page.locator('link[rel="canonical"]').count(), 0);
    assert.match(
      await page.locator('meta[name="robots"]').getAttribute("content"),
      /noindex/,
    );
    return;
  }
  assert.equal(
    await page.locator('link[rel="canonical"]').getAttribute("href"),
    production + path,
  );
  const meta = (name) =>
    page
      .locator('meta[name="' + name + '"], meta[property="' + name + '"]')
      .getAttribute("content");
  assert.equal(await meta("og:url"), production + path);
  assert.equal(await meta("og:title"), title);
  assert.equal(await meta("twitter:title"), title);
  const description = await meta("description");
  assert.match(description, /18 December 2026/);
  assert.doesNotMatch(description, /no (?:election )?forecast/i);
  await notice(page);
  assert.equal(
    await page.locator("meta[name=robots][content*=noindex]").count(),
    0,
  );
}
async function notice(page) {
  const note = page.locator('.study-notice[role="note"]');
  assert.ok(await note.isVisible());
  const text = (await note.innerText()).replace(/\s+/g, " ");
  assert.match(text, /Work in progress/i);
  assert.ok(text.includes(attribution));
  assert.ok(await note.locator('a[href="/sources"]').isVisible());
}
async function forecast(page, data, local) {
  const area = page.locator("#forecast-comparison");
  const link = page.locator('main a[href^="/scenarios?v="]');
  await area.waitFor();
  assert.equal(await link.getAttribute("href"), comparison(data.version));
  await page.addScriptTag({
    path: createRequire(import.meta.url).resolve("axe-core/axe.min.js"),
  });
  for (const width of [320, 360, 768, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    await notice(page);
    assert.ok(await link.isVisible());
    for (const id of [a, b]) {
      const matrix = data.matrices[data.settings[id].matrix];
      const group = area.locator('[data-scenario="' + id + '"]');
      await group.waitFor();
      const figures = new Set((await group.innerText()).match(/\d+\.\d+%?/g));
      for (const expected of [
        pc(matrix.outcomes[0] / data.draws),
        pc(matrix.outcomes[4] / data.draws),
        matrix.seats[0].toFixed(1),
      ])
        assert.ok(figures.has(expected), id + " missing " + expected);
    }
    assert.ok(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      "Forecast homepage overflows at " + width,
    );
    if (width === 360 || width === 1280) {
      if (process.env.SCENARIO_EVIDENCE_DIR)
        await page.screenshot({
          path: join(process.env.SCENARIO_EVIDENCE_DIR,
            (local ? "local" : "hosted") + "-forecast-" + width + ".png"),
          fullPage: true,
        });
      const issues = await page.evaluate(async () => {
        const { violations } = await axe.run({
          runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"],
        });
        return violations.map((v) => [v.id, v.nodes.map((n) => n.target)]);
      });
      assert.deepEqual(issues, [], "Homepage accessibility at " + width);
    }
  }
  await link.click();
  await ready(page, false);
  await checkOutcomes(page, data, a, b);
  await page.goto("/");
  console.log(
    "Forecast examples, comparison link, notice, widths and axe passed",
  );
}
async function checkOutcomes(page, data, left, right) {
  const outcome = (id) => data.matrices[data.settings[id].matrix].outcomes;
  const rows = await page
    .locator(".odds tbody tr")
    .evaluateAll((rs) =>
      rs.map((r) =>
        [...r.querySelectorAll("td")].slice(0, 2).map((c) => c.innerText),
      ),
    );
  assert.deepEqual(
    rows,
    [0, 4, 1, 2, 3].map((i) =>
      [left, right].map((id) => pc(outcome(id)[i] / 50000)),
    ),
  );
}
async function checkComparison(page, data, left, right) {
  await checkOutcomes(page, data, left, right);
  assert.equal(await page.locator(".detail h3").innerText(), "Barwon");
  assert.match(
    await page.locator(".detail .caution").innerText(),
    /Roy Butler/,
  );
  assert.equal(await page.locator(".detail tbody tr").count(), 6);
  const idx = data.districts.findIndex((d) => d.id === "barwon");
  const i = data.settings[left].matrix,
    j = data.settings[right].matrix;
  const hi = Math.max(i, j);
  const pair = data.pairs[(hi * (hi - 1)) / 2 + Math.min(i, j)];
  assert.ok(
    (await page.locator(".detail").innerText()).includes(pc(pair[idx] / 50000)),
  );
  assert.ok(
    (await page.locator(".insight").innerText()).includes(pc(pair[93] / 50000)),
  );
}

export async function browse(local, bundle, data) {
  const version = data.version;
  const fixture = version === "fixture-v1";
  if (fixture) assert.ok(local, "Synthetic checks are loopback only");
  const shared = question(version);
  const browser = await chromium.launch({
    channel: existsSync("C:/Program Files/Google/Chrome/Application/chrome.exe")
      ? "chrome"
      : undefined,
    args: [
      "--enable-unsafe-swiftshader",
      ...(local
        ? ["--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"]
        : []),
    ],
  });
  const issues = [];
  const requests = [];
  async function open(baseURL = production, options = {}) {
    const page = await browser.newPage({
      ...options,
      baseURL,
      serviceWorkers: "block",
      reducedMotion: "reduce",
    });
    page.setDefaultTimeout(15000);
    // Capture the exact text without overwriting the operator's clipboard.
    await page.addInitScript(() => {
      Object.defineProperty(navigator, "clipboard", {
        value: {
          writeText: async (text) => {
            window.copiedURL = text;
          },
        },
      });
    });
    page.on("pageerror", (e) => issues.push(e.name));
    await page.context().route("**/*", async (route) => {
      const request = route.request(),
        url = new URL(request.url());
      requests.push(url.pathname);
      if (
        url.origin !== baseURL ||
        request.method() !== "GET" ||
        "x-review-key" in request.headers() ||
        url.pathname.startsWith("/review-")
      ) {
        issues.push("Unexpected browser request");
        return route.abort();
      }
      if (!local) return route.continue();
      // Exercise the real production-origin branch entirely on loopback.
      const response = await route.fetch({
        url: local.origin + url.pathname + url.search,
        maxRedirects: 0,
      });
      await route.fulfill({ response });
    });
    return page;
  }
  try {
    if (local) {
      const alt = await open(local.origin);
      await alt.goto("/scenarios");
      await ready(alt, fixture);
      assert.equal(await button(alt, copy).count(), 0);
      await alt.close();
    }
    const page = await open();
    await page.goto("/");
    await metadata(page, "/", fixture);
    if (!fixture) await forecast(page, data, local);
    assert.ok(await page.locator('nav > a[href="/scenarios"]').isVisible());
    await page.locator('main a[href="/scenarios"]').click();
    await ready(page, fixture);
    await metadata(page, "/scenarios", fixture);
    assert.ok(requests.includes(bundle.path) && requests.includes(geoPath));
    await page.waitForLoadState("networkidle");
    requests.length = 0;
    await button(page, "Proportional").click();
    await button(page, "Pin as A & compare").click();
    await page.locator(".presets button").nth(1).click();
    const announcements = page.locator('.study .sr-only[role="status"]');
    assert.match(
      await announcements.textContent(),
      /A pinned.*Editing B.*Coalition/,
    );
    assert.match(
      await page.locator(".assumptions").innerText(),
      /50%.*Coalition first.*proportionally.*Coalition/s,
    );
    const share = data.settings[b].recipient;
    assert.ok(share > 0.5 && share < 1);
    assert.equal(
      await page
        .locator(".coverage tbody tr:last-child td:last-child")
        .innerText(),
      pc(share),
    );
    await page.locator(".detail input").fill("Barwon");
    await page.keyboard.press("Enter");
    assert.equal(await page.locator("#detail:focus").count(), 1);
    assert.match(
      await page.locator(".detail [role=status]").innerText(),
      /Barwon selected/,
    );
    await checkComparison(page, data, a, b);
    assert.equal(page.url(), shared);
    if (fixture) assert.equal(await button(page, copy).count(), 0);
    else {
      await button(page, copy).click();
      assert.equal(await page.evaluate(() => window.copiedURL), shared);
    }
    await button(page, "Swap A and B").click();
    await checkComparison(page, data, b, a);
    await button(page, "Universal One Nation").click();
    assert.ok(await page.locator(".assumptions select").nth(1).isDisabled());
    assert.match(await announcements.textContent(), /replacement is inactive/i);
    await page.waitForTimeout(400);
    assert.deepEqual(
      requests,
      [],
      "Setting and district changes must stay offline",
    );
    await page.close();

    const fresh = await open();
    await fresh.goto(shared);
    await ready(fresh, fixture);
    await metadata(fresh, "/scenarios", fixture);
    await checkComparison(fresh, data, a, b);
    // Fragments (including arbitrary text) must never reach the copied URL.
    await fresh.goto(shared + "#districts");
    if (fixture) assert.equal(await button(fresh, copy).count(), 0);
    else {
      await button(fresh, copy).click();
      assert.equal(await fresh.evaluate(() => window.copiedURL), shared);
    }
    for (const bad of [
      shared.replace(version, "old"),
      shared + "&seat=barwon",
      shared + "&other=1",
      shared.replace("barwon", "not-a-seat"),
      shared.replace(a, "missing"),
      shared.replace(b, "missing"),
    ]) {
      await fresh.goto(bad);
      await fresh.getByText(/retired snapshot/).waitFor();
      assert.equal(await button(fresh, copy).count(), 0);
      assert.equal(await fresh.locator(".odds").count(), 0);
    }
    await button(fresh, "Open the dated example").click();
    await ready(fresh, fixture);
    assert.equal(
      fresh.url(),
      production + "/scenarios?v=" + version + "&b=" + a,
    );
    if (local) {
      // Keep all deliberate fault injection inside the local browser.
      await fresh.route("**" + bundle.path, (r) => r.fulfill({ status: 503 }), {
        times: 1,
      });
      await fresh.reload();
      await fresh.getByText(/snapshot is unavailable/).waitFor();
      await fresh.route("**" + bundle.path, (r) => r.fulfill({ body: "{}" }), {
        times: 1,
      });
      await button(fresh, "Retry").click();
      await fresh.getByText(/could not be loaded and verified/).waitFor();
      assert.equal(await fresh.locator(".odds").count(), 0);
      await fresh.route("**" + geoPath, (r) => r.fulfill({ body: "{}" }), {
        times: 1,
      });
      await button(fresh, "Retry").click();
      await button(fresh, "Retry map").waitFor();
      assert.equal(await fresh.locator(".scroll tbody tr").count(), 93);
      await button(fresh, "Retry map").click();
      await ready(fresh, fixture);
    }
    await fresh.goto("/methodology");
    assert.match(
      await fresh.locator("main").innerText(),
      /could not verify the wording|wording .*unknown/i,
    );
    await fresh.goto("/sources");
    const sources = await fresh.locator("main").innerText();
    for (const name of [
      "NSW Electoral Commission",
      "Election Tracker",
      "DemosAU",
      "Pyxis",
      "Resolve",
      "Roy Morgan",
    ])
      assert.ok(sources.includes(name), name);
    assert.match(sources, /does not endorse/i);
    for (const link of [
      "https://creativecommons.org/licenses/by/4.0/",
      "https://elections.nsw.gov.au/copyright",
    ])
      assert.ok(
        await fresh
          .locator('main a[href="' + link + '"]')
          .first()
          .isVisible(),
        link,
      );
    const links = await fresh
      .locator('main a[href^="https://"]')
      .evaluateAll((nodes) =>
        nodes.map((a) => ({
          href: a.href,
          target: a.target,
          rel: a.rel,
          visible: a.getClientRects().length > 0,
        })),
      );
    for (const link of links) {
      assert.ok(link.visible);
      if (new URL(link.href).hostname === "elections.nsw.gov.au") {
        assert.equal(link.target, "_blank");
        assert.ok(link.rel.includes("noreferrer"));
      }
    }
    console.log(
      links.length,
      "visible HTTPS source links, Commission link targets verified",
    );
    await fresh.goto("/about");
    const privacy = await fresh.locator("main").innerText();
    for (const term of [
      /district result/i,
      /browser history/i,
      /caches|cached pages/i,
      /saved copies/i,
    ])
      assert.match(privacy, term);
    assert.ok(
      await fresh
        .locator('a[href="mailto:maxfbirmingham@gmail.com"]')
        .isVisible(),
    );
    if (!fixture) {
      await fresh.goto("/electorates/albury");
      await fresh.locator('main a[href^="/scenarios?v="]').click();
      await ready(fresh, false);
      assert.equal(await fresh.locator(".detail h3").innerText(), "Albury");
      assert.equal(new URL(fresh.url()).hash, "#detail");
    }
    await fresh.goto("/map");
    await fresh.locator("#atlas canvas").first().waitFor();
    assert.equal(
      await fresh.locator('main a[href^="/electorates/"]').count(),
      93,
    );
    assert.match(
      await fresh.locator("#atlas small").innerText(),
      /NSW Electoral Commission.*CC BY 4.0/,
    );
    const mobile = await open(production, {
      viewport: { width: 390, height: 844 },
      isMobile: true,
      hasTouch: true,
    });
    await mobile.goto("/", { waitUntil: "networkidle" });
    const menu = mobile.locator("nav details");
    for (const [name, path] of [
      ["2023 map", "/map"],
      ["2023 margins", "/pendulum"],
      ["Overview", "/"],
    ]) {
      await menu.locator("summary").tap();
      await menu.getByRole("link", { name, exact: true }).tap();
      await mobile.waitForURL(production + path);
      if (path === "/map") await mobile.locator("#atlas canvas").first().waitFor();
      await menu.locator('a[aria-current="page"][href="' + path + '"]').waitFor({
        state: "attached",
      });
    }
    await mobile.close();
    console.log("Mobile menu opened the 2023 map, margins and Overview");
    assert.deepEqual(issues, []);
    console.log(
      "Canonical-origin controls, settings with zero requests, shared-state validation, map and disclosure checks passed",
      version,
    );
  } finally {
    await browser.close();
  }
}
