import "./globals.css";
import type { ReactNode } from "react";
import { getData } from "./data";
import Navigation from "./navigation";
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
  return (
    <html lang="en-AU">
      <body>
        <a href="#content" className="skip">
          Skip to content
        </a>
        {data.demo && (
          <div role="note" aria-label="Demonstration notice" className="demo">
            DEMONSTRATION DATA — NOT A REAL ELECTION FORECAST.
          </div>
        )}
        <Navigation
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
        </footer>
      </body>
    </html>
  );
}
