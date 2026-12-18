import { chromium } from "@playwright/test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { setTimeout as delay } from "node:timers/promises";
import { existsSync } from "node:fs";
const require = createRequire(import.meta.url);
const demo = process.argv.includes("--demo");
const port = demo ? 3168 : 3167;
const baseURL = "http://127.0.0.1:" + port;
const env = { ...process.env };
delete env.DATABASE_URL;
delete env.PGLITE_SNAPSHOT;
delete env.ADMIN_PASSWORD;
delete env.ADMIN_DATABASE_URL;
delete env.REQUIRE_DATABASE;
if (demo) env.PGLITE_SNAPSHOT = "../.local-data/browser-test.tar.gz";
const server = spawn(
  process.execPath,
  [
    require.resolve("next/dist/bin/next"),
    "start",
    "-H",
    "127.0.0.1",
    "-p",
    String(port),
  ],
  { env, stdio: "inherit", windowsHide: true },
);
const issues = [];
let browser;
try {
  for (let i = 0; i < 60; i++) {
    if (server.exitCode !== null) throw Error("Server exited");
    try {
      if ((await fetch(baseURL + "/api/districts")).ok) break;
    } catch {}
    await delay(250);
  }
  browser = await chromium.launch({
    args: ["--enable-unsafe-swiftshader"],
    channel:
      process.env.CHROME_CHANNEL ??
      (existsSync("C:/Program Files/Google/Chrome/Application/chrome.exe")
        ? "chrome"
        : undefined),
  });
  const page = await browser.newPage({ baseURL });
  page.on("console",m=>{if(m.type()==="error") console.log(m.text().slice(0,300))})
  page.on("pageerror", (e) => issues.push(e.message.slice(0, 180)));
  page.setDefaultTimeout(8000);
  const api = await page.request.get("/api/overview");
  for (const url of ["/admin", "/api/admin", "/api/admin/backup"]) {
    const unauthenticated = await page.request.get(url);
    assert.equal(unauthenticated.status(), 401, url);
    assert.match(unauthenticated.headers()["cache-control"], /no-store/);
  }
  assert.equal(api.status(), 200);
  const data = await api.json();
  assert.equal(data.demo, demo);
  assert.equal(data.districts.length, 93);
  assert.equal((await page.request.post("/api/overview")).status(), 405);
  assert.equal((await page.request.get("/api/draws?id=invalid")).status(), 400);
  const mobile = await browser.newPage({
    baseURL,
    viewport: { width: 360, height: 740 },
    isMobile: true,
    hasTouch: true,
  });
  mobile.setDefaultTimeout(8000);
  await mobile.goto("/", { waitUntil: "networkidle" });
  const summary = mobile.locator("nav summary");
  const mapLink = mobile.locator('nav details a[href="/map"]');
  await summary.tap();
  await mobile.locator(".mast").tap({ position: { x: 5, y: 5 } });
  await mapLink.waitFor({ state: "hidden" });
  await summary.tap();
  await mobile.locator("#lookup").focus();
  await mapLink.waitFor({ state: "hidden" });
  await summary.tap();
  await mobile.locator("nav details a").first().focus();
  await mobile.keyboard.press("Escape");
  await mapLink.waitFor({ state: "hidden" });
  assert.ok(await summary.evaluate((el) => document.activeElement === el));
  await summary.tap();
  await summary.focus();
  // Some touch browsers blur the summary without focusing the tapped link.
  await mapLink.evaluate((link) => {
    link.addEventListener("mousedown", () => document.activeElement.blur(), {
      once: true,
    });
  });
  await mapLink.tap();
  await mobile.waitForURL("**/map");
  await mobile.getByRole("heading", { name: "NSW electoral map" }).waitFor();
  await summary.tap();
  await mobile.locator('nav details a[href="/"]').tap();
  await mobile.waitForURL(baseURL + "/");
  await mobile.close();
  const paths = ["/", "/electorates/albury", "/electorates/blue-mountains"];
  await page.goto("/");
  await page.keyboard.press("Tab");
  assert.equal(await page.locator(".skip:focus").count(), 1);
  await page.keyboard.press("Enter");
  await page.locator("#content:focus").waitFor();
  const titles = new Set();
  paths.push(
    ...(await page
      .locator("nav details a")
      .evaluateAll((as) => as.map((a) => a.pathname))),
  );
  for (const path of new Set(paths)) {
    await page.setViewportSize({ width: 1280, height: 920 });
    const res = await page.goto(path);
    assert.equal(res.status(), 200, path);
    await page.locator("main h1").first().waitFor();
    await page.waitForFunction(() => document.title.includes("NSW Votes 2027"));
    const title = await page.title();
    assert.ok(!titles.has(title), path + " repeats " + title);
    titles.add(title);
    assert.ok(await page.locator('meta[name="description"]').first().getAttribute("content"));
    assert.equal(await page.locator("main table:not(:has(caption))").count(), 0, path);
    assert.equal(
      await page.locator("body > .demo").count(),
      Number(demo),
      path,
    );
    await page.addScriptTag({ path: require.resolve("axe-core/axe.min.js") });
    for (const width of [1280, 768, 360, 320]) {
      await page.setViewportSize({ width, height: 900 });
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - innerWidth,
      );
      if (overflow > 1) issues.push([path, width, "overflow", overflow]);
      if (width === 360 || width === 1280) {
        const violations = await page.evaluate(async () =>
          (
            await axe.run({
              runOnly: {
                type: "tag",
                values: [
                  "wcag2a",
                  "wcag2aa",
                  "wcag21a",
                  "wcag21aa",
                  "wcag22aa",
                ],
              },
            })
          ).violations.map((v) => [
            v.id,
            v.nodes.slice(0, 2).map((n) => n.target),
          ]),
        );
        if (violations.length) issues.push([path, width, violations]);
        if (
          process.env.PREVIEW_DIR &&
          ["/", "/simulator", "/map"].includes(path)
        )
          await page.screenshot({
            path:
              process.env.PREVIEW_DIR +
              "/" +
              (path.slice(1) || "home") +
              width +
              ".png",
          });
      }
    }
    console.log(path, issues.length);
  }
  await page.goto("/");
  await page.locator("#lookup").fill("Blue Mountains");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await page.waitForURL("**/electorates/blue-mountains");
  await page.goto("/simulator");
  await page
    .locator("main select")
    .selectOption({ label: "Regional divergence" });
  await page.getByText("Share scenario").click();
  const shared = await page.locator("main input[readonly]").inputValue();
  await page.goto(shared);
  await page.waitForFunction(
    () => document.querySelector("main select").value === "Regional divergence",
  );
  await page.getByRole("button", { name: "Reset" }).click();
  assert.equal(await page.locator("main select").inputValue(), "Even contest");
  if (demo) {
    await page.goto("/polls");
    await page.locator("main circle").click();
    await page.locator("main article").waitFor();
    // Geometry isolated to this browser test. Never written to an electoral dataset.
    await page.route("**/api/boundaries", (route) =>
      route.fulfill({
        json: {
          type: "FeatureCollection",
          features: data.districts.map(({ name }, i) => {
            const x = 151 + (i % 10) * 0.02,
              y = -34 + Math.floor(i / 10) * 0.02;
            return {
              type: "Feature",
              properties: { name },
              geometry: {
                type: "Polygon",
                coordinates: [
                  [
                    [x, y],
                    [x + 0.02, y],
                    [x + 0.02, y + 0.02],
                    [x, y + 0.02],
                    [x, y],
                  ],
                ],
              },
            };
          }),
        },
      }),
    );
    await page.goto("/map");
    await page.locator("#atlas canvas").nth(2).waitFor();
    await page.getByRole("button", { name: "Locate Albury" }).click();
    await page.getByLabel("Map layer").selectOption("4");
    await page.getByText("1.0 pp", { exact: true }).first().waitFor();
    for (let i = 0; i < 10; i++)
      await page.getByLabel("Map layer").selectOption(String(i));
    await page.getByText("Show NSW").click();
    assert.equal(await page.locator("#atlas canvas:visible").count(), 3);
    await page.goto("/pendulum");
    await page.getByRole("button", { name: "Election-day forecast" }).click();
    await page.getByText(/93 districts ranked/).waitFor();
    assert.equal(await page.getByText("1.0 pp", { exact: true }).count(), 93);
    await page.getByRole("button", { name: "Flip probability" }).click();
    assert.equal(await page.getByText("50.0%", { exact: true }).count(), 93);
    await page.goto("/road");
    await page.getByText(/50,000 matching simulations/).waitFor();
    await page.getByRole("button", { name: "Won · Albury" }).click();
    await page.getByText(/100.0% chance of a majority across 25,000/).waitFor();
    await page.getByRole("button", { name: "Lost · Auburn" }).click();
    await page.getByText(/No simulations match/).waitFor();
    await page.locator("#lookup").fill("0000");
    assert.equal(await page.locator(".matches a").count(), 2);
    await page.goto("/database");
    const file = page.waitForEvent("download");
    await page.getByText("Download CSV").click();
    assert.match((await file).suggestedFilename(), /\.csv$/);
  }
  {
    for (const { name } of data.districts) {
      const response = await page.request.get(
        "/electorates/" + name.toLowerCase().replaceAll(" ", "-"),
      );
      assert.equal(response.status(), 200, name);
      const html = await response.text();
      assert.ok(html.includes("<h1>" + name + "</h1>"), name);
      assert.equal(html.includes("<h3>Win probabilities</h3>"), demo, name);
      if (demo) assert.ok(html.includes("<dd>50.0%</dd>"), name);
      await response.dispose();
    }
  }
  assert.deepEqual(issues, []);
} finally {
  await browser?.close();
  server.kill();
}
