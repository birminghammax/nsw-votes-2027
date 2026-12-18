import { historicalOnly } from "../data";
import { publicOrigin, type Source } from "./contract";
import type { ForecastSummary } from "./choices";
import { descriptor, sydney, type Release } from "./publication";

const runtime = globalThis as typeof globalThis & {
  nswRelease?: { getStore(): Release | undefined };
  nswScenarios?: Source;
  nswForecast?: ForecastSummary;
};

// Never cache a per-request value on the shared Worker isolate.
export function publication() {
  if (!historicalOnly() || (runtime.nswScenarios && runtime.nswScenarios.mode !== "public"))
    return undefined;
  const data = runtime.nswRelease?.getStore();
  if (data) descriptor(data);
  return data;
}

export function studyMetadata(path: "/" | "/scenarios") {
  const source = explorer();
  if (!source) return {};
  const title =
    path === "/" && source.mode === "public"
      ? "2027 NSW election forecast · Beta | NSW Votes"
      : "Scenario Explorer · Beta | NSW Votes 2027";
  const release = publication();
  const description = release
    ? `Compare experimental 2027 forecasts for 93 NSW Assembly districts. Polling cutoff ${sydney(release.cutoff)}. Candidate assumptions as at 18 December 2026. Work in progress.`
    : "Compare experimental 2027 forecasts for 93 NSW Assembly districts under different candidate and voting assumptions. Evidence to 18 December 2026. Work in progress.";
  if (source.mode !== "public")
    return { title, description, robots: { index: false, follow: false } };
  const url = publicOrigin + path;
  return {
    title,
    description,
    alternates: { canonical: url },
    openGraph: { title, description, url, locale: "en_AU" },
    twitter: { card: "summary" as const, title, description },
  };
}

export function publicForecast(): ForecastSummary {
  const summary = publication()?.summary ?? runtime.nswForecast;
  if (!summary || explorer()?.mode !== "public") throw Error("Missing forecast summary");
  return summary;
}

export function explorer(): Source | null {
  const release = publication();
  if (release) return descriptor(release);
  const src = runtime.nswScenarios;
  return historicalOnly() &&
    src &&
    ["fixture", "private", "public"].includes(src.mode) &&
    /^[0-9a-f]{64}$/.test(src.hash)
    ? src
    : null;
}
