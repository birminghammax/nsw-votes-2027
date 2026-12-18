"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { slug, type District } from "./types";
const links = [
  ["", "Overview"],
  ["road", "The Road to 47"],
  ["polls", "Latest Polls"],
  ["distribution", "Seat Forecast"],
  ["map", "Electoral Map"],
  ["pendulum", "Electoral Pendulum"],
  ["watch", "Seats to Watch"],
  ["electorates", "Electorates"],
  ["simulator", "Election Simulator"],
  ["history", "Forecast History"],
  ["scorecard", "Pollster Scorecard"],
  ["weekly", "Weekly Analysis"],
  ["methodology", "Methodology"],
  ["about", "About & Corrections"],
  ["database", "Polling Database"],
  ["preferences", "The Preference Factor"],
  ["tipping", "Tipping Point Seat"],
  ["validation", "Historical Validation"],
  ["sources", "Data Sources & Licensing"],
];
export default function Navigation({
  districts,
  historicalOnly = false,
  scenarios = false,
  publicStudy = false,
}: {
  districts: Pick<District, "name" | "places">[];
  historicalOnly?: boolean;
  scenarios?: boolean;
  publicStudy?: boolean;
}) {
  const current = usePathname().split("/")[1];
  const sectionsMenu = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    // A touch can blur the summary before the link receives its click.
    function closeOutside(event: Event) {
      const menu = sectionsMenu.current;
      if (menu?.open && !event.composedPath().includes(menu)) {
        menu.open = false;
      }
    }
    document.addEventListener("pointerdown", closeOutside, true);
    document.addEventListener("focusin", closeOutside, true);
    return () => {
      document.removeEventListener("pointerdown", closeOutside, true);
      document.removeEventListener("focusin", closeOutside, true);
    };
  }, []);
  const [term, set] = useState("");
  const query = term.trim().toLowerCase();
  const matches = districts.filter(
    (d) =>
      d.name.toLowerCase().includes(query) ||
      d.places.some(
        (p) =>
          p.suburb.toLowerCase().includes(query) ||
          p.postcode.startsWith(query),
      ),
  );
  const sections = scenarios
    ? [
        ["", "Overview"],
        ["scenarios", "Scenarios"],
        ["electorates", "Electorates"],
        ["map", "2023 map"],
        ...(publicStudy ? [["polls", "Polling average"], ["history", "Forecast history"]] : []),
        ["validation", "Historical validation"],
        ["methodology", "Methodology"],
        ["pendulum", "2023 margins"],
        ["simulator", "Final-pair simulator"],
        ["sources", "Sources & licensing"],
        ["about", "About & corrections"],
      ]
    : historicalOnly
    ? links.filter(([path]) =>
        [
          "",
          "map",
          "pendulum",
          "electorates",
          "validation",
          "sources",
          "about",
          "methodology",
        ].includes(path),
      )
    : links;
  const menu = sections.map(([path, label]) => (
    <a
      key={path}
      aria-current={path === current ? "page" : undefined}
      href={"/" + path}
    >
      {label}
    </a>
  ));
  return (
    <header className={scenarios?"with-study":undefined}>
      <div className="wrap mast">
        <a className="brand" href="/">
          <span aria-hidden="true">✓</span> NSW Votes <em>2027</em>
        </a>
        <div
          role="search"
          className="search"
          onBlur={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget)) set("");
          }}
        >
          <label htmlFor="lookup">Find your electorate</label>
          <input
            type="search"
            id="lookup"
            placeholder="Electorate, suburb or postcode"
            value={term}
            onChange={(e) => set(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") set("");
            }}
          />
          <span role="status" className="sr-only">
            {query &&
              (matches.length === 1
                ? "One match. " + matches[0].name
                : matches.length + " matches.")}
          </span>
          {query && (
            <div className="matches">
              <p>
                {matches.length} matches.{" "}
                {matches.length > 1 &&
                  "A locality may cross district boundaries. Check your address."}
              </p>
              {!districts.some((d) => d.places.length > 0) && (
                <p>
                  Only district names available until locality data is verified.
                </p>
              )}
              {matches.map((d) => (
                <a key={d.name} href={"/electorates/" + slug(d.name)}>
                  {d.name}
                </a>
              ))}
              <button onClick={() => set("")}>Clear search</button>
            </div>
          )}
        </div>
      </div>
      <nav className="wrap" aria-label="Primary">
        {menu.slice(0, 5)}
        <details
          ref={sectionsMenu}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              e.currentTarget.open = false;
              e.currentTarget.querySelector("summary")?.focus();
            }
          }}
        >
          <summary>All sections</summary>
          <div>{menu}</div>
        </details>
      </nav>
    </header>
  );
}
