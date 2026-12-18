import worker from "./.open-next/worker.js";
import snapshot from "./.open-next/history.json";
import map from "./app/map/generated.json";

// The old district index redirects to the general archive landing page.
const results = "https://elections.nsw.gov.au/elections/past-results/state-election-results/2023-nsw-state-election-results";
for (const district of snapshot.data.districts)
  for (const result of district.results)
    if (result.year === "2023") result.url = results;
globalThis.nswHistory = snapshot;
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const response = url.pathname === "/api/boundaries"
      ? await env.ASSETS.fetch(new URL(map.url, url.origin).href)
      : await worker.fetch(request, env, ctx);
    if (!response.ok || !["/api/overview", "/api/districts", "/api/boundaries"].includes(url.pathname))
      return response;
    const attributed = new Response(response.body, response);
    attributed.headers.set("X-Attribution", "© State of New South Wales through the NSW Electoral Commission, 2018. Results reformatted and boundaries simplified.");
    attributed.headers.append("Link", '<https://creativecommons.org/licenses/by/4.0/>; rel="license"');
    attributed.headers.append("Link", '</sources>; rel="describedby"');
    return attributed;
  },
};
