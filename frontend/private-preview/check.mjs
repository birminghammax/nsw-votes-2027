import { start, snapshot } from "./server.mjs";
import { chromium } from "@playwright/test";
import { existsSync } from "node:fs";
import assert from "node:assert/strict";
const { server, url } = await start();
let browser;
try {
  assert.equal(server.address().address, "127.0.0.1");
  for (const path of [
    "/",
    "/admin",
    "/api/forecast",
    "freeze.json",
    "../summary",
  ])
    assert.equal((await fetch(new URL(path, url))).status, 404);
  assert.equal((await fetch(url + "summary", { method: "POST" })).status, 405);
  assert.equal(
    (
      await fetch(url + "summary", {
        headers: { Origin: "https://example.org" },
      })
    ).status,
    404,
  );
  assert.equal(
    (await fetch(url)).headers.get("cache-control"),
    "private, no-store",
  );
  const expected = await snapshot();
  browser = await chromium.launch({
    channel: existsSync("C:/Program Files/Google/Chrome/Application/chrome.exe")
      ? "chrome"
      : undefined,
  });
  const page = await browser.newPage();
  page.setDefaultTimeout(5000);
  const issues = [];
  page.on("pageerror", (err) => issues.push(err.message));
  await page.route("**/*", (r) => {
    if (r.request().url().startsWith(url)) return r.continue();
    issues.push("external request");
    return r.abort();
  });
  await page.goto(url);
  await page.locator("h1").waitFor();
  assert.match(await page.locator(".demo").innerText(), /NOT FOR PUBLICATION/);
  for (const width of [1280, 360, 320]) {
    await page.setViewportSize({ width, height: 850 });
    for (const [key, s] of Object.entries(expected.scenarios)) {
      await page.getByLabel("Candidate field").selectOption(key);
      const audit = await page
        .locator('[data-audit="' + key + '"]')
        .innerText();
      assert.ok(audit.includes("24.40%"));
      assert.ok(
        audit.includes(
          {
            historical: "4.82%",
            announced: "5.99%",
            expanded: "17.84%",
            full: "29.68%",
          }[key],
        ),
      );
      assert.ok(
        audit.includes(
          {
            historical: "94.66%",
            announced: "81.44%",
            expanded: "0.00%",
            full: "0.00%",
          }[key],
        ),
      );
      for (const [group, n] of Object.entries(s.counts))
        assert.equal(
          await page.locator('[data-outcome="' + group + '"]').innerText(),
          Number((n / 500).toFixed(3)) + "%",
        );
      assert.equal(await page.locator("path[data-seat]").count(), 93);
      assert.equal(await page.locator("#districts option").count(), 93);
      assert.equal(await page.locator("#distribution details").count(), 6);
      assert.equal(
        await page.evaluate(() => document.documentElement.scrollWidth),
        width,
      );
    }
  }
  await page.locator("#districts select").selectOption("Sydney");
  assert.equal(await page.locator("h3").innerText(), "Sydney");
  await page.locator('path[data-seat="Barwon"]').dispatchEvent("click");
  assert.equal(await page.locator("h3").innerText(), "Barwon");
  await page.locator("#road select").selectOption("One Nation");
  assert.match(await page.locator("#road p").innerText(), /34 of 50,000/);
  await page.getByRole("slider").press("ArrowRight");
  assert.match(
    await page.locator("#distribution section").first().innerText(),
    /48 seats/,
  );
  assert.deepEqual(issues, []);
  console.log(
    "Passed all four scenarios, 93 districts, map, tipping, seat target, privacy and responsive checks.",
  );
} finally {
  await browser?.close();
  server.close();
}
