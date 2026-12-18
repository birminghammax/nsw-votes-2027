"use client";
import { useState } from "react";
import type { Data } from "../types";
import {
  historical,
  classification,
  leading,
  href,
  percent,
} from "../electorates/seat";
export default function Ranking({
  districts,
  forecast,
  nowcast,
  resultsOnly = false,
}: Pick<Data, "districts" | "forecast" | "nowcast"> & { resultsOnly?: boolean }) {
  const [mode, setMode] = useState("2023 results");
  const [region, setRegion] = useState("");
  const flip = mode === "Flip probability";
  const regions = Array.from(
    new Set(districts.flatMap((d) => (d.region ? [d.region] : []))),
  ).sort();
  const ranked = districts
    .filter((d) => !region || d.region === region)
    .map((d) => {
      const model = (mode === "Nowcast" ? nowcast : forecast)?.seats[d.name];
      const base = historical(d);
      const pair =
        mode === "2023 results"
          ? base.pair
          : (leading(model?.pairs)?.party ?? null);
      const value =
        mode === "2023 results"
          ? base.margin
          : flip
            ? model?.flip
            : model?.margin;
      return { name: d.name, pair, group: classification(pair), value };
    })
    .filter((r): r is typeof r & { value: number } => r.value != null)
    .sort((a, b) => (flip ? b.value - a.value : a.value - b.value));
  return (
    <>
      <div className="flex flex-wrap gap-2">
        {!resultsOnly && [
          "2023 results",
          "Nowcast",
          "Election-day forecast",
          "Flip probability",
        ].map((label) => (
          <button
            key={label}
            aria-pressed={mode === label}
            onClick={() => setMode(label)}
          >
            {label}
          </button>
        ))}
        <label>
          Region{" "}
          <select
            disabled={!regions.length}
            value={region}
            onChange={(e) => setRegion(e.target.value)}
          >
            <option value="">All regions</option>
            {regions.map((r) => (
              <option key={r}>{r}</option>
            ))}
          </select>
        </label>
      </div>
      <p role="status" className="bg-wash my-6 p-4">
        {ranked.length} districts ranked for {region || "NSW"}.{" "}
        {!ranked.length
          ? "No verified values are available for this view. "
          : ""}
        {!regions.length && "Regional classifications are pending."}
      </p>
      {mode !== "2023 results" && (
        <p>
          Modelled contests are grouped by the most likely final pair. Flip
          probabilities use the election-day forecast.
        </p>
      )}
      {Array.from(new Set(ranked.map((r) => r.group))).map((group) => (
        <section key={group}>
          <h2>{group}</h2>
          {ranked
            .filter((r) => r.group === group)
            .map((r) => (
              <div
                key={r.name}
                className="grid grid-cols-[1fr_auto] md:grid-cols-[1fr_1fr_2fr_6rem] items-center gap-2 border-b border-rule py-3"
              >
                <a href={href(r.name)}>{r.name}</a>
                <span>{r.pair ?? "Unknown pair"}</span>
                <div className="bg-wash">
                  <div
                    className="bg-accent h-3"
                    style={{ width: percent(r.value) }}
                  />
                </div>
                <strong className="text-right">
                  {percent(r.value, flip ? "%" : " pp")}
                </strong>
              </div>
            ))}
        </section>
      ))}
    </>
  );
}
