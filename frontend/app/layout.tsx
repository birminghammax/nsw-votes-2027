import "./globals.css";
import type { ReactNode } from "react";
import { getData, historicalOnly } from "./data";
import Navigation from "./navigation";
import { explorer } from "./scenarios/source";
export const dynamic = "force-dynamic";
export const metadata = {
  title: "NSW Votes 2027 — The Road to 47",
  description: "Explore NSW state polling, Assembly electorates and the path to a 47-seat majority at the 2027 New South Wales election.",
};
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
        {study && study.mode !== "fixture" && <div className="study-notice" role="note">{study.mode==="private"?"Private preview · ":""}Pre-draw scenarios · 18 December 2026 · No forecast</div>}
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
            Election results and boundaries © State of New South Wales through NSW Electoral Commission, 2018.{" "}
            <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
            {" "}Results reformatted and boundaries simplified for display.
            {" "}<a href="/sources">Sources and changes</a>
          </small>
        </footer>
      </body>
    </html>
  );
}
