import { chromium } from "@playwright/test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { existsSync } from "node:fs";
import { randomBytes } from "node:crypto";
import { setTimeout as delay } from "node:timers/promises";

const require = createRequire(import.meta.url);
const baseURL = "http://127.0.0.1:3171";
const password = randomBytes(32).toString("hex");
const env = {
  ...process.env,
  ADMIN_TEST_MEMORY: "1",
  ADMIN_ORIGIN: baseURL,
  ADMIN_USER: "fixture",
  ADMIN_PASSWORD: password,
};
for (const name of [
  "DATABASE_URL",
  "ADMIN_DATABASE_URL",
  "PGLITE_SNAPSHOT",
  "REQUIRE_DATABASE",
])
  delete env[name];
const server = spawn(
  process.execPath,
  [
    require.resolve("next/dist/bin/next"),
    "start",
    "-H",
    "127.0.0.1",
    "-p",
    "3171",
  ],
  { env, stdio: "inherit", windowsHide: true },
);
let browser;
try {
  for (let i = 0; i < 80; i++) {
    if (server.exitCode !== null) throw Error("Next exited");
    try {
      if ((await fetch(baseURL + "/admin")).status === 401) break;
    } catch {}
    await delay(200);
  }
  for (const path of ["/admin", "/api/admin", "/api/admin/backup"]) {
    const response = await fetch(baseURL + path);
    assert.equal(response.status, 401);
    assert.match(response.headers.get("cache-control"), /no-store/);
  }
  browser = await chromium.launch({
    channel:
      process.env.CHROME_CHANNEL ??
      (existsSync("C:/Program Files/Google/Chrome/Application/chrome.exe")
        ? "chrome"
        : undefined),
  });
  const page = await browser.newPage({
    baseURL,
    httpCredentials: { username: "fixture", password },
  });
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const response = await page.goto("/admin");
  assert.equal(response.status(), 200);
  assert.match(
    response.headers()["content-security-policy"],
    /frame-ancestors 'none'/,
  );
  await page.locator(".admin-console section").waitFor();
  await page.addScriptTag({ path: require.resolve("axe-core/axe.min.js") });
  for (const name of [
    "Activity",
    "Sources",
    "Intake",
    "Review",
    "Forecasts",
    "Settings",
  ]) {
    await page.getByRole("button", { name, exact: true }).click();
    await page.getByRole("heading", { name, exact: true, level: 2 }).waitFor();
    for (const width of [320, 360, 768, 1280]) {
      await page.setViewportSize({ width, height: 900 });
      assert.ok(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth + 1,
        ),
        name + " " + width,
      );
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
          ).violations.map((v) => [v.id, v.nodes[0].target]),
        );
        if (violations.length) errors.push([name, width, violations]);
      }
    }
  }
  await page.getByRole("button", { name: "Forecasts", exact: true }).click();
  await page.getByRole("button", { name: "Queue forecast preview" }).click();
  await page.getByText(/Job #1 queued/).waitFor();
  await page.getByRole("button", { name: "Activity", exact: true }).click();
  await page.getByText(/preview .* queued/).waitFor();
  assert.deepEqual(errors, []);
  console.log(
    "All six admin sections, access controls and preview submission passed.",
  );
} finally {
  await browser?.close();
  server.kill();
}
