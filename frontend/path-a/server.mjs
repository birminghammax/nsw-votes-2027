import { createServer } from "node:http";
import { randomBytes } from "node:crypto";
import { readFile } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import assert from "node:assert/strict";
import {
  Miniflare,
  convertV4MiniflareOptions,
  kCurrentWorker,
} from "miniflare";
import { current, candidate, enable, root } from "./release.mjs";

// Inject only into loopback HTML. Neither the client chunks nor the hosted
// Worker should know the private endpoints or how a review tab authenticates.
async function privateReview(kind, signal) {
  const response = await fetch(
    kind === "study" ? "/review-data" : "/review-wording",
    {
      headers: { "X-Review-Key": sessionStorage.getItem("study-key") ?? "" },
      cache: "no-store",
      signal,
    },
  );
  if (kind === "study") return response;
  if (!response.ok) throw Error();
  const n = await response.json();
  if (!Number.isFinite(n) || n < 0 || n > 100) throw Error();
  return " (" + n.toFixed(1) + "% of the model weight)";
}

export async function emulate({ script, assets, config }) {
  const worker = new Miniflare(
    convertV4MiniflareOptions({
      host: "127.0.0.1",
      port: 0,
      modules: true,
      script,
      scriptPath: "worker.js",
      compatibilityDate: config.compatibility_date,
      compatibilityFlags: config.compatibility_flags,
      bindings: config.vars,
      assets: {
        routerConfig: { has_user_worker: true },
        directory: assets,
        binding: "ASSETS",
      },
      serviceBindings: { WORKER_SELF_REFERENCE: kCurrentWorker },
    }),
  );
  const url = await worker.ready;
  assert.equal(url.hostname, "127.0.0.1");
  return { worker, origin: url.origin, close: () => worker.dispose() };
}

export async function localRelease() {
  const built = await candidate(await current());
  return { ...(await emulate(built)), path: built.path };
}

export async function start() {
  const shell = await current();
  const result = execFileSync(
    ".venv/Scripts/python.exe",
    ["-B", "engine/path_a_review.py"],
    { cwd: "..", windowsHide: true, encoding: "utf8" },
  );
  const weight = Number(result.trim().split("\n").at(-1));
  assert.ok(weight >= 0 && weight <= 100);
  const bytes = await readFile(root + "/aggregate.json");
  const { script, data } = enable(shell, "private", bytes);
  const app = await emulate({ ...shell, script });
  const key = randomBytes(24).toString("hex");
  const server = createServer(async (req, res) => {
    const host = "127.0.0.1:" + server.address().port;
    const url = req.url,
      route = url.split("?")[0];
    const open = route === "/" + key && url === route;
    const privateAPI = route === "/review-data" || route === "/review-wording";
    res.setHeader("Cache-Control", "private, no-store");
    res.setHeader("X-Content-Type-Options", "nosniff");
    res.setHeader("Referrer-Policy", "no-referrer");
    res.setHeader("Cross-Origin-Resource-Policy", "same-origin");
    res.setHeader("X-Frame-Options", "DENY");
    res.setHeader("X-Robots-Tag", "noindex, nofollow");
    res.setHeader(
      "Content-Security-Policy",
      "default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    );
    if (
      req.headers.host !== host ||
      !/^\/(?![/\\])/.test(url) ||
      (req.headers.origin && req.headers.origin !== "http://" + host) ||
      (!(open && req.headers["sec-fetch-mode"] === "navigate") &&
        ![undefined, "none", "same-origin"].includes(
          req.headers["sec-fetch-site"],
        )) ||
      (privateAPI && (req.headers["x-review-key"] !== key || url !== route))
    )
      return res.writeHead(404).end();
    if (req.method !== "GET") return res.writeHead(405).end();
    if (open) {
      const nonce = randomBytes(18).toString("base64");
      res.setHeader(
        "Content-Security-Policy",
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; script-src 'nonce-" +
          nonce +
          "'",
      );
      return res
        .writeHead(200, { "Content-Type": "text/html; charset=utf-8" })
        .end(
          '<!doctype html><html lang="en-AU"><title>Private preview</title><body><script nonce="' +
            nonce +
            '">sessionStorage.setItem("study-key",location.pathname.slice(1));location.replace("/scenarios")</script></body></html>',
        );
    }
    if (privateAPI)
      return res
        .writeHead(200, { "Content-Type": "application/json" })
        .end(route === "/review-data" ? bytes : JSON.stringify(weight));
    // Only the history shell and UI travel through the Worker. No request headers,
    // URL token, authorisation, cookies or research data are forwarded.
    if (url.includes(key)) return res.writeHead(404).end();
    try {
      const response = await app.worker.dispatchFetch("http://" + host + url, {
        redirect: "manual",
      });
      for (const name of [
        "content-type",
        "content-security-policy",
        "www-authenticate",
        "location",
        "link",
        "x-attribution",
      ]) {
        const v = response.headers.get(name);
        if (v) res.setHeader(name, v);
      }
      const html = response.headers
        .get("content-type")
        ?.startsWith("text/html");
      const body = html
        ? (await response.text()).replace(
            "<head>",
            () =>
              "<head><script>window.nswPrivateReview=" +
              privateReview.toString() +
              "</script>",
          )
        : Buffer.from(await response.arrayBuffer());
      res.writeHead(response.status).end(body);
    } catch {
      if (!res.headersSent) res.writeHead(503);
      res.end();
    }
  });
  await new Promise((ok, fail) =>
    server.once("error", fail).listen(0, "127.0.0.1", ok),
  );
  const origin = "http://127.0.0.1:" + server.address().port;
  return {
    url: origin + "/" + key,
    origin,
    data,
    close: async () => {
      server.close();
      server.closeAllConnections();
      await app.close();
    },
  };
}
if (import.meta.main) {
  const fixture = process.argv.includes("--fixture");
  const app = fixture ? await localRelease() : await start();
  console.log(
    fixture
      ? "Synthetic rehearsal"
      : "Private preview (open locally, Ctrl+C to stop)",
    app.url ?? app.origin,
  );
  process.once("SIGINT", async () => {
    await app.close();
    process.exit();
  });
}
