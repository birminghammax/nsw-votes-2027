import "./globals.css";
import type { ReactNode } from "react";
import { getData, historicalOnly } from "./data";
import Navigation from "./navigation";
import { explorer } from "./scenarios/source";
export const dynamic = "force-dynamic";
export function generateMetadata() {
  const study = explorer();
  return {
    title: "NSW Votes 2027 — The Road to 47",
    // Chrome rechecks the tab icon on pushState even when the page stays put.
    icons: { icon: study ? "data:image/svg+xml," + encodeURIComponent(
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="3" fill="#00635f"/><path d="m6 16 7 8L26 7" stroke="white" stroke-width="4" fill="none"/></svg>'
    ) : "/icon.svg" },
    description: historicalOnly()
      ? "Explore the 2023 NSW Legislative Assembly election results, district maps and winning margins."
      : "Explore NSW state polling, Assembly electorates and the path to a 47-seat majority at the 2027 New South Wales election.",
    ...(study && study.mode !== "public"
      ? { robots: { index: false, follow: false } }
      : {}),
  };
}
export default async function RootLayout({
  children,
}: {
  children: ReactNode;
}) {
  const data = await getData();
  const study = explorer();
  return (
    <html lang="en-AU">
      <body data-study={study?.mode}>
        <a href="#content" className="skip">
          Skip to content
        </a>
        {study?.mode === "public" && (
          <div className="study-notice" role="note">
            <strong>Work in progress.</strong>{" "}
            This experimental 2027 forecast may change as we refine the model and confirm candidates.{" "}
            Candidate assumptions are fixed at 18 December 2026.{" "}
            Further attribution will be completed in the near future.{" "}
            <a href="/sources">Sources</a>
          </div>
        )}
        {study?.mode === "private" && (
          <div className="study-notice" role="note">
            Private preview · Scenario Explorer · Beta · 18 December 2026
          </div>
        )}
        {historicalOnly() && !study && (
          <div role="note" className="bg-slate-100 py-2 px-4 text-center">
            Historical results only. Live polling and the 2027 forecast are unavailable.
          </div>
        )}
        {(data.demo || study?.mode === "fixture") && (
          <div role="note" aria-label="Demonstration notice" className="demo">
            DEMONSTRATION DATA — NOT A REAL ELECTION FORECAST.
          </div>
        )}
        <Navigation
          scenarios={!!study}
          publicStudy={study?.mode === "public"}
          historicalOnly={historicalOnly()}
          districts={data.districts.map(({ name, places }) => ({
            name,
            places,
          }))}
        />
        <main id="content" tabIndex={-1} className="wrap">
          {children}
        </main>
        <footer className="wrap">
          <strong>NSW Votes 2027</strong>
          <a href="/methodology">Methodology</a>
          <a href="/sources">Data sources & licensing</a>
          <a href="/about">About & corrections</a>
          <small className="basis-full">
            Election results and boundaries © State of New South Wales through the NSW Electoral Commission, 2018.{" "}
            <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
            {" "}Results reformatted and boundaries simplified for display.
            {" "}<a href="/sources">Sources and changes</a>
          </small>
        </footer>
      </body>
    </html>
  );
}
