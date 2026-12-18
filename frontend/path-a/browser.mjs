import { chromium } from "@playwright/test";
import { existsSync } from "node:fs";
import { mkdtemp, mkdir, writeFile, rm } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { createRequire } from "node:module";
import assert from "node:assert/strict";
import { start, localRelease, emulate } from "./server.mjs";
import { root as fallback, current } from "./release.mjs";
import { checkHistory } from "../check-history.mjs";
import { geometry, ids, example } from "../app/scenarios/contract.ts";

import { pc } from "../app/scenarios/format.ts";
const root = process.env.SCENARIO_EVIDENCE_DIR || fallback;
const chrome = existsSync(
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
)
  ? "chrome"
  : undefined;
const widths = [1280, 768, 360, 320];
const axe = createRequire(import.meta.url).resolve("axe-core/axe.min.js");
const errors = [];
async function inspect(page, label, save = true) {
  await page.addScriptTag({ path: axe });
  for (const width of widths) {
    await page.setViewportSize({ width, height: 950 });
    const over = await page.evaluate(
      () => document.documentElement.scrollWidth - innerWidth,
    );
    if (over > 1) errors.push([label, width, over]);
    if (width === 1280 || width === 360) {
      if (save)
        await page.screenshot({
          path: root + "/" + label + "-" + width + ".png",
          fullPage: true,
        });
      const issues = await page.evaluate(async () =>
        (
          await axe.run({
            runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"],
          })
        ).violations.map((v) => [
          v.id,
          v.nodes.slice(0, 3).map((n) => n.target),
        ]),
      );
      if (issues.length) errors.push([label, width, issues]);
    }
  }
  console.log(label, "checked", JSON.stringify(errors.slice(-2)));
  await page.setViewportSize({ width: 1280, height: 950 });
}

async function contracts(app, local) {
  const get = async (path, status = 200, options = {}) => {
    const res = await fetch(app.origin + path, {
      redirect: "manual",
      ...options,
    });
    assert.equal(res.status, status, path);
    if (local) assert.match(res.headers.get("cache-control"), /no-store/);
    return res;
  };
  const data = await (await get("/api/overview")).json();
  checkHistory(data, await (await get("/api/boundaries")).json());
  for (const key of ["forecast", "polls", "history", "reports"])
    assert.deepEqual(await (await get("/api/" + key)).json(), {
      demo: false,
      [key]: data[key],
    });
  for (const path of [
    "/api/draws?id=1",
    "/api/scenarios",
    "/review-data",
    "/review-wording",
    "/aggregate.json",
    "/manifest.json",
    "/.local-data/path-a/aggregate.json",
  ])
    await get(path, 404);
  for (const path of ["/admin", "/api/admin", "/api/admin/backup"])
    await get(path, 401);
  if (!local) {
    const asset = await get(app.path);
    assert.match(asset.headers.get("cache-control"), /immutable/);
    for (const response of [
      asset,
      await get("/maplibre/districts-" + geometry + ".geojson"),
    ])
      assert.match(
        response.headers.get("link") ?? "",
        /<\/sources>; rel="describedby"/,
      );
    assert.equal((await asset.json()).version, "fixture-v1");
  } else {
    const key = new URL(app.url).pathname.slice(1);
    for (const headers of [
      { "x-review-key": "bad" },
      { "x-review-key": key, origin: "https://example.com" },
      { "x-review-key": key, "sec-fetch-site": "cross-site" },
    ])
      await get("/review-data", 404, { headers });
    await get("/review-data", 405, {
      method: "POST",
      headers: { "x-review-key": key },
    });
    await get("/review-data?extra", 404, { headers: { "x-review-key": key } });
    assert.equal(
      (
        await (
          await get("/review-data", 200, { headers: { "x-review-key": key } })
        ).json()
      ).version,
      app.data.version,
    );
  }
}
async function run(browser, app, local) {
  const page = await browser.newPage({
    baseURL: app.origin,
    viewport: { width: 1280, height: 950 },
    reducedMotion: "reduce",
  });
  page.setDefaultTimeout(6500);
  page.on("pageerror", (e) => errors.push(e.message.slice(0, 160)));
  page.on("console", (m) => {
    if (m.type() === "error" && !m.text().includes("Failed to load resource"))
      console.log("Browser error", m.text().slice(0, 130));
  });
  const started = Date.now();
  await page.goto(app.url ?? "/scenarios");
  const controls = page.locator(".assumptions select");
  const ready = async () => {
    await controls.first().waitFor();
    await page.locator(".district-map path").first().waitFor();
  };
  await ready();
  console.log(
    local ? "Private" : "Rehearsal",
    "load to usable map",
    Date.now() - started,
    "ms",
  );
  assert.equal(new URL(page.url()).pathname, "/scenarios");
  assert.equal(await page.getByText("Copy public link").count(), 0);
  assert.equal(await page.locator(".district-map path").count(), 93);
  assert.equal(await page.locator(".scroll tbody tr").count(), 93);
  if (local)
    assert.match(await page.locator(".study-notice").innerText(), /Private/);
  else
    assert.equal(
      await page.locator(".demo").innerText(),
      "DEMONSTRATION DATA — NOT A REAL ELECTION FORECAST.",
    );
  await page.keyboard.press("Tab");
  assert.equal(await page.locator("a.skip:focus").count(), 1);
  await page.keyboard.press("Enter");
  assert.equal(await page.locator("main:focus").count(), 1);
  await page.keyboard.press("Tab");
  assert.ok(
    await page
      .locator(":focus-visible")
      .evaluate((e) => getComputedStyle(e).outlineStyle !== "none"),
  );
  for (let i = 0; i < 4; i++) await page.keyboard.press("Tab");
  assert.match(await page.locator(":focus").innerText(), /Pin as A/);
  await page.keyboard.press("Enter");
  await page.getByText("Swap A and B").waitFor();
  for (
    let i = 0;
    i < 11 &&
    !(await controls.nth(1).evaluate((el) => el === document.activeElement));
    i++
  )
    await page.keyboard.press("Tab");
  assert.ok(
    await controls.nth(1).evaluate((el) => el === document.activeElement),
  );
  await page.keyboard.press("End");
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("ArrowUp");
  assert.equal(await controls.nth(1).inputValue(), "Coalition50");
  const compare = await page.locator(".insight").innerText();
  if (local) assert.match(compare, /Labor majority to a hung parliament/);
  await page.locator(".detail input").fill("Drummoyne");
  await page.keyboard.press("Enter");
  await page.locator(".detail h3").getByText("Drummoyne").waitFor();
  await page
    .getByRole("button", { name: "Sydney", exact: true })
    .first()
    .click();
  await page.evaluate(() => window.scrollTo(0, 0));
  await inspect(page, local ? "comparison" : "fixture");
  if (local) {
    await page.locator("#settings").evaluate((e) => e.scrollIntoView());
    await page.screenshot({ path: root + "/desktop.png" });
    await page.locator("#districts").evaluate((e) => e.scrollIntoView());
    await page.screenshot({ path: root + "/sydney.png" });
    await page.setViewportSize({ width: 360, height: 850 });
    await page.locator("#results").evaluate((e) => e.scrollIntoView());
    await page.screenshot({ path: root + "/mobile.png" });
    await page.setViewportSize({ width: 320, height: 900 });
    await page.locator(".detail").screenshot({ path: root + "/detail320.png" });
    await controls.first().selectOption("announced");
    await page.getByText("Swap A and B").click();
    await page.getByText("Swap A and B").click();
    await controls.first().selectOption("historical");
    await page.setViewportSize({ width: 1280, height: 950 });
  }
  const saved = page.url();
  if (local) {
    assert.ok(!saved.includes(new URL(app.url).pathname.slice(1)));
    const expected =
      app.data.matrices[
        app.data.settings[new URL(saved).searchParams.get("b")].matrix
      ];
    const cells = await page.locator(".odds tbody td b").allInnerTexts();
    assert.deepEqual(
      cells,
      [0, 4, 1, 2, 3].map((i) => pc(expected.outcomes[i] / 50000)),
    );
  }
  await page.reload();
  await ready();
  assert.equal(await page.locator(".insight").innerText(), compare);
  assert.equal(await page.locator(".detail h3").innerText(), "Drummoyne");
  await page.getByText("Swap A and B").click();
  assert.equal(await controls.nth(1).inputValue(), "proportional");
  await page.goBack();
  await page.waitForURL(saved);
  await page.waitForFunction(
    () =>
      document.querySelectorAll(".assumptions select")[1]?.value ===
      "Coalition50",
  );
  await page.goForward();
  await page.waitForFunction(
    () =>
      document.querySelectorAll(".assumptions select")[1]?.value ===
      "proportional",
  );
  await page.getByText("Reset", { exact: true }).click();
  await controls.first().selectOption("full");
  assert.ok(await controls.nth(1).isDisabled());
  await page.getByText(/All nine rules/).waitFor();
  await page.getByText("Pin as A & compare").click();
  await page.getByText(/Identical settings/).waitFor();
  await controls.nth(2).selectOption("4b");
  assert.equal(
    new URL(page.url()).searchParams.get("b"),
    "full-4b-proportional",
  );
  await page.getByText("Unpin A").click();
  const presets = page.locator(".presets button");
  const requests = [];
  const track = (r) => requests.push(new URL(r.url()).pathname);
  page.on("request", track);
  await presets.nth(0).click();
  assert.equal(await controls.nth(2).inputValue(), "five");
  await page.getByText("Pin as A & compare").click();
  await presets.nth(1).click();
  const announcements = page.locator(
    '.study .sr-only[role="status"][aria-atomic="true"]',
  );
  assert.match(await announcements.innerText(), /A pinned. Editing B/);
  assert.equal(await controls.nth(1).inputValue(), "Coalition50");
  assert.equal(new URL(page.url()).searchParams.get("a"), example.b);
  assert.equal(
    await controls.nth(1).locator("option:checked").innerText(),
    await presets.nth(1).innerText(),
  );
  await presets.nth(2).click();
  assert.ok(await controls.nth(1).isDisabled());
  assert.match(await announcements.innerText(), /replacement is inactive/);
  page.off("request", track);
  assert.deepEqual(requests, [], "Setting changes must remain local");
  await page.getByText("Reset", { exact: true }).click();
  for (const [field, missing] of [
    ["4b", 7],
    ["five", 2],
  ]) {
    await controls.nth(2).selectOption(field);
    assert.equal(
      await page.locator('.district-map path[fill="url(#unmatched)"]').count(),
      missing,
    );
    assert.equal(await page.locator(".scroll .omission").count(), missing);
  }
  for (const [seat, name] of [
    ["Barwon", "Roy Butler"],
    ["Pittwater", "Jacqui Scruby"],
  ]) {
    await page.locator(".detail input").fill(seat);
    await page.keyboard.press("Enter");
    await page
      .locator(".detail .caution")
      .getByText(name, { exact: false })
      .first()
      .waitFor();
    assert.match(await page.locator(".detail .caution").innerText(), /Unnamed/);
  }
  await page.getByText("Reset", { exact: true }).click();
  for (const media of ["screen", "print"]) {
    await page.emulateMedia({ media });
    const visual = await page.evaluate(() => {
      const strip = document.querySelector(".strip");
      const spans = [...strip.children];
      const keys = [...document.querySelectorAll(".legend .key")];
      const visible = (el) => {
        const css = getComputedStyle(el);
        return (
          css.printColorAdjust === "exact" &&
          (css.backgroundColor !== "rgba(0, 0, 0, 0)" ||
            css.backgroundImage !== "none") &&
          el.offsetHeight >= 12
        );
      };
      return [
        spans.length,
        keys.length,
        [...spans, ...keys].every(visible),
        Math.abs(
          spans.reduce((n, el) => n + el.getBoundingClientRect().width, 0) -
            strip.clientWidth,
        ) < 1,
        getComputedStyle(strip, "::before").backgroundImage.includes(
          "repeating-linear-gradient",
        ),
        getComputedStyle(document.querySelector(".assumptions")).position,
      ];
    });
    assert.deepEqual(visual, [
      6,
      8,
      true,
      true,
      true,
      media === "print" ? "static" : "sticky",
    ]);
  }
  await page.emulateMedia({ media: "screen" });
  const times = [];
  for (const id of ids) {
    const [m, f, r] = id.split("-");
    const elapsed = await page.evaluate(
      async ({ m, f, r }) => {
        const t = performance.now(),
          [one, two, three] = document.querySelectorAll(".assumptions select");
        function change(el, v) {
          el.value = v;
          el.dispatchEvent(new Event("change", { bubbles: true }));
        }
        change(one, m);
        change(three, f);
        if (m !== "full") change(two, r);
        await new Promise((r) =>
          requestAnimationFrame(() => requestAnimationFrame(r)),
        );
        return Math.round(performance.now() - t);
      },
      { m, f, r },
    );
    times.push(elapsed);
    assert.ok(!/\d+\.\d{2,}%/.test(await page.locator(".study").innerText()));
    if (local && m !== "full") {
      const x = app.data.settings[id];
      const base = app.data.settings["full-" + f + "-proportional"];
      const share = (x.primary[1] - base.primary[1]) / x.displaced;
      if (r.startsWith("Coalition"))
        assert.ok(Math.abs(share - x.recipient) < 1e-9);
      assert.ok(
        (
          await controls.nth(1).locator("option:checked").innerText()
        ).startsWith(pc(Math.round(share * 1e9) / 1e9) + " Coalition"),
      );
    }
    if (m !== "full")
      assert.equal(new URL(page.url()).searchParams.get("b"), id);
  }
  console.log(
    "Switch + two frames ms median / p95",
    times.sort((x, y) => x - y)[36],
    times[68],
  );
  // Universal coverage disables the selector but all nine IDs must round trip.
  for (const id of ids.filter((id) => id.startsWith("full-"))) {
    const field = id.split("-")[1];
    const anchor = "full-" + field + "-proportional";
    const version = local ? app.data.version : "fixture-v1";
    await page.goto("/scenarios?v=" + version + "&a=" + anchor + "&b=" + id);
    await ready();
    assert.equal(await controls.nth(1).inputValue(), id.split("-")[2]);
    assert.ok(await controls.nth(1).isDisabled());
    assert.match(
      await page.locator(".insight").innerText(),
      /unchanged.*0\.0%/,
    );
  }
  await page.getByText("Reset", { exact: true }).click();
  await page.getByRole("button", { name: "Inner Sydney", exact: true }).click();
  const svg = page.locator("svg.district-map");
  await svg.click({ position: { x: 180, y: 190 } });
  await page.locator(".detail h3").waitFor();
  await page.getByText("Reverse order").click();
  assert.equal(
    await page.locator(".scroll tbody button").first().innerText(),
    "Wyong",
  );
  await page.locator(".scroll tbody button").first().click();
  assert.equal(await page.locator(".detail h3").innerText(), "Wyong");
  await page.goto("/scenarios?v=old&b=" + example.b);
  await page.getByText(/retired snapshot/).waitFor();
  await page.getByText("Open the dated example").click();
  await ready();
  if (local) {
    await page.evaluate(() => window.scrollTo(0, 0));
    await inspect(page, "example");
    await page.route("**/districts-" + geometry + ".geojson", (r) => r.abort());
    await page.reload();
    await page.getByText("Retry map").waitFor();
    assert.equal(await page.locator(".scroll tbody tr").count(), 93);
    await page.unrouteAll();
    await page.getByText("Retry map").click();
    await ready();
    await page.route("**/review-data", (r) => r.fulfill({ status: 503 }));
    await page.reload();
    await page.getByText(/snapshot is unavailable/).waitFor();
    await page.unrouteAll();
    await page.route("**/review-data", (r) =>
      r.fulfill({ status: 200, body: "{}" }),
    );
    await page.getByText("Retry", { exact: true }).click();
    await page.getByText(/could not be loaded and verified/).waitFor();
    await page.unrouteAll();
    await page.getByText("Retry", { exact: true }).click();
    await ready();
  }
  for (const path of [
    "/",
    "/methodology",
    "/validation",
    "/sources",
    "/about",
    "/electorates/albury",
    "/map",
    "/simulator",
  ]) {
    await page.goto(path);
    assert.equal(await page.locator("h1").count(), 1);
    if (!local || path === "/simulator") {
      const notice = page.locator(".demo:visible");
      assert.equal(await notice.count(), 1);
      assert.equal(
        await notice.innerText(),
        "DEMONSTRATION DATA — NOT A REAL ELECTION FORECAST.",
      );
    }
    if (path === "/methodology" && local)
      await page.getByText(/% of the model weight/).waitFor();
    if (path === "/validation") {
      const validation = await page.locator("main").innerText();
      assert.match(validation, /Historical validation/);
      assert.doesNotMatch(validation, /331 of 372|0\.166971|Pass 4b/i);
    }
    if (local && ["/", "/methodology", "/validation"].includes(path))
      await inspect(page, path.slice(1) || "overview", false);
    if (path === "/") {
      await page.getByText("Explore scenarios →").click();
      await ready();
    }
  }
  await page.locator("nav > a[href='/scenarios']").click();
  await ready();
  await page.close();
}

// Use Chrome's real default zoom in a disposable profile, verified in CSS pixels.
async function zoomCheck(app) {
  const dir = await mkdtemp(root + "/zoom-");
  await mkdir(dir + "/Default");
  const zoom = Math.log(2) / Math.log(1.2);
  await writeFile(
    dir + "/Default/Preferences",
    JSON.stringify({
      partition: {
        default_zoom_level: { x: zoom },
        per_host_zoom_levels: { x: { "127.0.0.1": { zoom_level: zoom } } },
      },
    }),
  );
  const ctx = await chromium.launchPersistentContext(dir, {
    channel: chrome,
    viewport: null,
    args: ["--window-size=1280,960"],
  });
  try {
    const page = ctx.pages()[0];
    await page.goto(app.url);
    await page.getByText("Pin as A & compare").click();
    await page
      .locator(".assumptions select")
      .nth(1)
      .selectOption("Coalition50");
    await page.locator(".detail input").fill("Ryde");
    await page.keyboard.press("Enter");
    await page.locator(".detail h3").getByText("Ryde").waitFor();
    assert.ok(
      await page.evaluate(
        () =>
          devicePixelRatio === 2 &&
          innerWidth <= 640 &&
          document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    await page.keyboard.press("Tab");
    assert.ok(await page.locator(":focus-visible").count());
    await page.locator(":focus-visible").scrollIntoViewIfNeeded();
    await page.evaluate(
      () =>
        new Promise((resolve) =>
          requestAnimationFrame(() => requestAnimationFrame(resolve)),
        ),
    );
    // A Playwright viewport clip is in unzoomed coordinates. Capture Chrome's
    // composited viewport without clipping at the scrolled CSS offset.
    const devtools = await ctx.newCDPSession(page);
    const frame = await devtools.send("Page.captureScreenshot", {
      format: "png",
      fromSurface: true,
    });
    const png = Buffer.from(frame.data, "base64");
    assert.ok(png.length > 10000, "Empty zoom screenshot");
    await writeFile(root + "/zoom.png", png);
    console.log("200% Chrome zoom passed");
  } finally {
    await ctx.close();
    // A temporary Chromium profile can retain tab history and the review key.
    assert.equal(dirname(resolve(dir)), resolve(root));
    await rm(dir, { recursive: true, maxRetries: 3 });
  }
}

const browser = await chromium.launch({
  channel: chrome,
  args: ["--enable-unsafe-swiftshader"],
});
try {
  for (const local of [true, false]) {
    const app = local ? await start() : await localRelease();
    try {
      await contracts(app, local);
      await run(browser, app, local);
      if (local) await zoomCheck(app);
    } finally {
      await app.close();
    }
  }
  const rollback = await emulate(await current());
  try {
    assert.equal((await fetch(rollback.origin + "/scenarios")).status, 404);
    assert.match(
      await (await fetch(rollback.origin)).text(),
      /Explore the 2023 election/,
    );
  } finally {
    await rollback.close();
  }
  assert.deepEqual(errors, []);
  console.log(
    "Explorer browser, privacy, accessibility and rollback checks passed",
  );
} finally {
  await browser.close();
}
