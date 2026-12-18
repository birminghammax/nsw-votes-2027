import type { ForecastSummary } from "./choices.ts";
import { publicVersion, type Source } from "./contract.ts";

type Forecast = {
  version: string;
  updated: string;
  summary: ForecastSummary;
};
export type SurveySource = {
  pollster: string;
  published: string;
  reported: string;
  url: string | null;
  credit: string | null;
};
export type Release = Forecast & {
  id: string;
  hash: string;
  cutoff: string;
  checked: string | null;
  previous: Forecast | null;
  sources: SurveySource[];
  average: number[];
  partial: boolean;
  archived?: boolean;
};

// The Worker verifies the publication before installing it in request storage.
// Project a minimal descriptor for the interactive explorer. In particular,
// never expose the storage object itself or read a release from a query string.
export function descriptor(release: Release): Source {
  if (
    !publicVersion(release.version, release.cutoff) ||
    !/^[a-f0-9]{64}$/.test(release.hash)
  ) throw Error("Invalid forecast release");
  return { mode: "public", version: release.version, hash: release.hash };
}

export function latestPublished(sources: SurveySource[]) {
  return sources.reduce(
    (last, source) => source.published > last ? source.published : last,
    "",
  );
}

// A YYYY-MM-DD field has day precision. Never display a fabricated midnight
// or use the server's local zone for an actual observation timestamp.
const dateStyle = new Intl.DateTimeFormat("en-AU", {
  timeZone: "Australia/Sydney", dateStyle: "long",
});
const timeStyle = new Intl.DateTimeFormat("en-AU", {
  timeZone: "Australia/Sydney", dateStyle: "medium", timeStyle: "short",
});
export function sydney(iso: string) {
  return (iso.length === 10 ? dateStyle : timeStyle).format(new Date(iso));
}

export function citation(href: string | null) {
  if (!href) return null;
  try {
    const u = new URL(href);
    return u.protocol === "https:" && !u.username && !u.password
      ? u.href
      : null;
  } catch {
    return null;
  }
}
