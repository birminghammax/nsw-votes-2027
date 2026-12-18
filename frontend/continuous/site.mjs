import { AsyncLocalStorage } from "node:async_hooks";
import shell from "../staging.mjs";
import fallback from "../.open-next/benchmark.json";

// No shared mutable head between simultaneous renders or archived links.
const context = new AsyncLocalStorage();
globalThis.nswRelease = context;
globalThis.nswScenarios = { mode:"public", hash:fallback.hash };
globalThis.nswForecast = fallback.summary;
const publicData = /^\/(forecast\.json|snapshots\/[a-f0-9]{64}\.json)$/;

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const read = path => env.RELEASES.fetch("https://releases.internal" + path);
    if (publicData.test(url.pathname)) {
      if (!["GET","HEAD"].includes(request.method)) return new Response(null, {status:405});
      const result = await read(url.pathname);
      return request.method === "HEAD" ? new Response(null, result) : result;
    }
    if (url.pathname.startsWith("/api/") || url.pathname.startsWith("/_next/") ||
        url.pathname.startsWith("/admin")) return shell.fetch(request,env,ctx);
    const pin = url.pathname === "/scenarios" && url.searchParams.get("v");
    let release;
    try {
      let response = pin && /^\d{8}-(v1|[a-f0-9]{16})$/.test(pin)
        ? await read("/archive/" + pin) : null;
      if (!response || response.status === 404) response = await read("/forecast.json");
      if (response.ok) release = await response.json();
    } catch { /* The static December release remains available during an outage. */ }
    const result = await context.run(release, () => shell.fetch(request,env,ctx));
    if (release || !result.headers.get("content-type")?.includes("text/html")) return result;
    return new HTMLRewriter().on("main", {
      element(el) {
        el.prepend('<p role="alert">The latest forecast is unavailable. Showing the archived 18 December 2026 study.</p>', {html:true});
      }
    }).transform(result);
  }
};
